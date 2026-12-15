import json
import random
import unittest
from dataclasses import replace
from fractions import Fraction as F
from unittest.mock import patch

from src import r02_joint_checkpoint as joint
from src import r02_worker_session as ws
from src.e018_subcycle import exact_receipt
from src.m0 import canonical, digest
from src.r02_regional_workers import assemble_faces, route
from tools.experiment_r02_joint_checkpoint import scenarios


class ReceiptTests(unittest.TestCase):
    def test_direct_sided_formula(self):
        rng = random.Random(12018)
        x = ((F(3), F(0), F(0), F(7)), (F(5), F(0), F(0), F(2)))
        for i in range(512):
            dt = F(i+1, 1000000)
            length = rng.choice([.5, .2, .25, 2**.5/4])
            left = (rng.choice([0., rng.uniform(-2, 2)]), rng.random(), -rng.random())
            right = left if i%2 else (left[0], left[1], left[2]+.025)
            a,b,donor = exact_receipt(x, 0, 1, length, left, right, dt)
            direct = tuple(dt*F(length)*F(v) for v in left)
            who = 0 if direct[0]>0 else 1 if direct[0]<0 else None
            tracer = direct[0]*x[who][3]/x[who][0] if who is not None else F(0)
            self.assertEqual(a, direct+(tracer,))
            self.assertEqual(b, tuple(dt*F(length)*F(v) for v in right)+(tracer,))
            self.assertEqual(who,donor)

    def test_water_mismatch(self):
        with self.assertRaises(ArithmeticError):
            exact_receipt([],0,1,.5,(0.,1.,1.),(1.,1.,1.),F(1,4000))


class WorkerTests(unittest.TestCase):
    def setUp(self):
        *_, self.c, self.x = next(scenarios())
        self.j = joint.Journal(':memory:', self.c, self.x)
        self.addCleanup(self.j.close)
        self.head = self.j.head()[0]
        self.session = ws.RegionalSession(self.c)
        self.r = next(r for r in self.session.regions if r.imports)
        self.ticket, self.stock = ws.opening(self.r, self.head, self.x, 0, 250000)
        self.header = ('evaluate', self.r.owner, self.ticket)
        self.apply = ('apply', self.r.owner, self.ticket)

    def test_opening_control(self):
        for payload in (self.stock[:-1], self.stock[::-1], self.stock+self.stock[:1],
                        ((self.stock[0][0], (F(0),)*4),)+self.stock[1:]):
            with self.assertRaises(ValueError):
                ws.Scratch(self.r).request(self.header, payload)

    def test_context_and_stale_reply(self):
        for key in (('apply', self.r.owner, self.ticket), ('evaluate', 'X', self.ticket),
                    ('evaluate',self.r.owner, (self.head,0,250001,self.ticket[-1])),
                    ('evaluate',self.r.owner, (self.head,0,250000,'changed'))):
            with self.assertRaises(ValueError):
                ws.reply((key, 90, None, ()), self.header, 90)
        with self.assertRaises(ValueError):
            ws.reply((self.header, 91, None, ()), self.header, 90)
        with self.assertRaises(ValueError):
            ws.Scratch(self.r).request(('evaluate','other',self.ticket), self.stock)

    def test_cached_phase_and_bad_seam(self):
        for bad in ((), ((888,None),), ((888,None),(888,None))):
            owner = ws.Scratch(self.r)
            with self.assertRaises(ValueError):
                owner.request(self.apply, ())
            owner.request(self.header, self.stock)
            with self.assertRaises(ValueError):
                owner.request(self.header, self.stock)
            with self.assertRaises(ValueError):
                owner.request(self.apply, bad)
            self.assertIsNone(owner.pending)

    def test_consumes_each_opening_once(self):
        regions = self.session.regions
        local = [ws.Scratch(r) for r in regions]
        args = [ws.opening(r,self.head,self.x,0,250000) for r in regions]
        rows = [a.request(('evaluate',r.owner,t),s)
                for a,r,(t,s) in zip(local,regions,args)]
        receipts,_ = assemble_faces(self.c.mesh, self.session.groups, rows, F(1,4000))
        for a,r,(t,_) in zip(local,regions,args):
            message = (('apply',r.owner,t),route(receipts,r.imports))
            a.request(*message)
            self.assertIsNone(a.pending)
            with self.assertRaises(ValueError):
                a.request(*message)
        for bad in (rows[0][:-1], rows[0]+rows[0][:1], rows[0][::-1]):
            with self.assertRaises(ValueError):
                assemble_faces(self.c.mesh, self.session.groups, [bad,rows[1]], F(1,4000))
        with self.assertRaises(ValueError):
            assemble_faces(self.c.mesh, self.session.groups, rows, F(1))

    def test_no_false_equivalence_for_rehashed_types(self):
        self.j.commit(self.head,250000,1)
        raw, = self.j.db.execute('SELECT body FROM joint WHERE seq=1').fetchone()
        forged = json.loads(raw)
        first = forged['receipts'][0][2][0]
        first[0] = float(first[0])  # numerically equal to the integer face endpoint
        self.assertEqual(forged, json.loads(raw))
        self.assertNotEqual(canonical(forged), raw)
        self.j.db.execute('UPDATE joint SET body=?,pin=? WHERE seq=1',
                          (canonical(forged), digest(forged)))
        with self.assertRaisesRegex(ValueError, 'replay mismatch'):
            self.j.verify()

    def test_window_and_token(self):
        for dt,n in [(0,1),(1,True),(True,1),(250000,129),(2**63,1)]:
            with self.assertRaises(ValueError):
                self.j.commit(self.head,dt,n)
        with self.assertRaises(ValueError):
            self.j.commit(self.head[:2]+(False,)+self.head[3:],250000,1)
        with self.assertRaises(ValueError):
            self.j.commit(self.head,250000,1,workers=ws.RegionalSession(replace(self.c,epoch=8)))
        self.assertEqual(self.j.verify(), (1,self.head,self.x))

    def test_inconsistent_region_rolls_back(self):
        with self.session as workers:
            original = workers._exchange
            def inject(phase, jobs):
                groups = original(phase,jobs)
                if phase == 'apply':
                    k,row = groups[0][0]
                    edit = ((k,(row[0]+F(1,10**9),)+row[1:]),)+groups[0][1:]
                    return (edit,)+groups[1:]
                return groups
            with patch.object(workers, '_exchange', inject):
                with self.assertRaisesRegex(ValueError,'closure'):
                    self.j.commit(self.head,250000,1,workers=workers)
            self.assertFalse(workers.channels)
            self.assertEqual(self.j.verify(), (1,self.head,self.x))

    def test_two_windows_in_one_session(self):
        with self.session as workers:
            ids = tuple(p.pid for _,p in workers.channels.values())
            token = self.head
            for _ in range(2):
                token,stock = self.j.commit(token,250000,2,workers=workers)
                self.assertEqual(ids,tuple(p.pid for _,p in workers.channels.values()))
            self.assertEqual(self.j.verify(), (3,token,stock))

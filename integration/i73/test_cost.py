"""Public probe checks and optional private engine regressions."""
from contextlib import closing
import copy
from fractions import Fraction as F
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

import growth_probe as gp

ROOT = Path(os.environ['M1_ROOT']).resolve() if os.environ.get('M1_ROOT') else None


class Measurement(unittest.TestCase):
    def test_bits_and_slope(self):
        self.assertEqual(list(gp.bits({'q':[['-0x3','0x4']]})),[(2,3)])
        for d in ('-0x1','0x0','0x01'):
            with self.assertRaises(ValueError):
                list(gp.bits(['0x1',d]))
        self.assertAlmostEqual(gp.slope([dict(seq=i,x=2*i+9) for i in (0,8,11)],'x'),2,places=14)
        self.assertIsNone(gp.slope([dict(seq=0,x=1)],'x'))

    def test_sampling_closed_snapshot(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'fixture.sqlite'
            db = sqlite3.connect(p)
            db.execute('CREATE TABLE epoch_events(seq INTEGER PRIMARY KEY, hash TEXT, body TEXT)')
            for n in range(11):
                g = [[0,['0x1','0x2']]]*2
                raw = gp.canonical(dict(seq=n,tick=n,state=dict(tick=n,layers=[[g,g,0]]),
                                        receipt=None))
                db.execute('INSERT INTO epoch_events VALUES(?,?,?)',
                           (n,hashlib.sha256(raw).hexdigest(),raw.decode()))
            db.commit()
            db.close()
            pin = gp.digest(p)
            rows,meta = gp.probe(p,8)
            self.assertEqual([r['seq'] for r in rows],[0,8,10])
            self.assertEqual((rows[1]['strata'],rows[1]['runs']),(4,2))
            self.assertEqual(meta['db_sha256'],pin)
            Path(str(p)+'-journal').touch()
            with self.assertRaises(ValueError):
                gp.probe(p,1)

    def test_bridge_refuses_unpinned_command(self):
        from worker import Bridge
        b = Bridge(Path('/unused'))
        with self.assertRaises(ValueError):
            b.run(['node','foreign','script'],input='',text=True,
                  capture_output=True,check=True,timeout=15)
        self.assertIsNone(b.process)


@unittest.skipUnless(ROOT,'requires pinned engine inputs')
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from resume import environment
        from compact import Compact
        environment()
        cls.model = Compact(ROOT,1)

    def test_runs(self):
        from compact import runs
        row = ((0,F(1,3)),(0,F(2,3)),(2,F(5)),(0,F(1,4)))
        self.assertEqual(runs(row),((0,F(1)),*row[2:]))
        self.assertEqual(runs(runs(row)),runs(row))
        for bad in ((1,0),(0,F(0)),(True,F(1)),(3,F(2)),(1,F(2),'age')):
            with self.assertRaises(ValueError):
                runs((bad,))

    def test_foreign_and_split(self):
        m = self.model
        with self.assertRaises(ValueError):
            m.validate(m.core.initial)
        with self.assertRaises(ValueError):
            m(m.initial,'advance',dict(opening='wrong',dt_ns=1))
        s = copy.deepcopy(m.initial)
        group = next(g for a,b,_ in s['layers'] for g in (a,b) if g)
        group.append(group[-1])
        with self.assertRaises(ValueError):
            m.validate(s)

    def test_failed_balance_and_bad_coverage(self):
        from screen import check_summary
        m = self.model
        record = dict(factor=1,model=m.initial['model'],context=m.context,origin=list(m.origin),
                      head=[1000,0,10**9,'head'],dt_counts={'1000000':1000})
        audit = dict(water_residual_m3=0,solid_residual_kg=0,carbon_residual_ng=0)
        check_summary(1,m,record,audit)
        for field in audit:
            with self.assertRaises(ValueError):
                check_summary(1,m,record,dict(audit,**{field:1}))
        with self.assertRaises(ValueError):
            check_summary(1,m,dict(record,dt_counts={'1000000':999}),audit)
        with self.assertRaises(ValueError):
            check_summary(1,m,dict(record,context='foreign'),audit)

    def test_original_rows(self):
        from cases import CASES,case,verify_inputs,db_for
        from worker import Bridge
        from exact_writer import accelerated
        from fast_step import transition
        if not all(db_for(ROOT,f).is_file() for f in CASES):
            self.skipTest('historical benchmark DBs unavailable')
        verify_inputs(ROOT,CASES)
        with Bridge(ROOT,check=True).installed() as b:
            for f,seqs in CASES.items():
                for seq in seqs:
                    l,old,prev,want = case(ROOT,f,seq)
                    with accelerated(l.model):
                        self.assertEqual(transition(l,prev),want)
                        with self.assertRaises(ValueError):
                            transition(l,(prev[0],prev[1],prev[2]+' '))
            self.assertEqual(b.checked,21)
        verify_inputs(ROOT,CASES)

    def test_batch_restart_both_sides(self):
        from adaptive_coast import ledger_class
        from src.r02_epoch_ledger import token, pin
        from produce import batch
        m = self.model
        cls = ledger_class()
        for phase in ('before','after'):
            with self.subTest(phase=phase), TemporaryDirectory() as d:
                p = Path(d)/'crash.sqlite'
                l = cls(p,m.initial,m)
                initial = l.genesis()
                opening = token(initial)
                target = l.next(initial,'advance',dict(opening=pin(m.initial),dt_ns=10**6))
                l.close()
                pid = os.fork()
                if pid==0:
                    try:
                        child = cls(p,m.initial,m)
                        db = child.db
                        class Crash:
                            def __getattr__(self,k):
                                return getattr(db,k)
                            def commit(self):
                                if phase=='before':
                                    os._exit(81)
                                db.commit()
                                os._exit(82)
                        child.db = Crash()
                        batch(child,opening,1)
                    finally:
                        os._exit(83)
                self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid,0)[1]),
                                 81 if phase=='before' else 82)
                l = cls(p,m.initial,m)
                try:
                    if phase=='before':
                        self.assertEqual(l.verify(opening),initial)
                        self.assertEqual(batch(l,opening,1),token(target))
                    self.assertEqual(l.verify(token(target)),target)
                    with self.assertRaises(ValueError):
                        batch(l,opening,1)
                    self.assertEqual(l.verify(token(target)),target)
                finally:
                    l.close()

    def test_verified_restart_and_old_row_tampering(self):
        from adaptive_coast import ledger_class
        from restart import certify,reopen,QUERY
        from produce import batch
        from src.r02_epoch_ledger import token
        m = self.model
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            a,b,c = (d/name for name in ('a','b','c'))
            for p in (a,b,c):
                p.mkdir()
            with closing(ledger_class()(a/'f1.sqlite',m.initial,m)) as l:
                start = token(l.genesis())
                h = batch(l,start,3)
            original = gp.digest(a/'f1.sqlite')
            tag = certify(ROOT,a,1,d/'proof')
            with self.assertRaises(ValueError):
                reopen(ROOT,a,1,d/'proof','0'*64,b)
            l,head = reopen(ROOT,a,1,d/'proof',tag,b)
            with closing(l):
                self.assertEqual(head,h)
                end = batch(l,head,2)
                self.assertEqual(token(l.verify(end)),end)
                records = list(l.db.execute(QUERY))
            self.assertEqual(gp.digest(a/'f1.sqlite'),original)
            tag2 = certify(ROOT,b,1,d/'proof2',(d/'proof',tag))
            proof = json.loads((d/'proof2').read_text())
            self.assertEqual((proof['rebound'],proof['replayed']),(3,2))
            with closing(ledger_class()(c/'f1.sqlite',m.initial,m)) as fresh:
                self.assertEqual(batch(fresh,start,5),end)
                self.assertEqual(records,list(fresh.db.execute(QUERY)))
            with closing(sqlite3.connect(b/'f1.sqlite')) as db:
                db.execute("UPDATE epoch_events SET body=body||' ' WHERE seq=1")
                db.commit()
            with self.assertRaises(ValueError):
                certify(ROOT,b,1,d/'tampered',(d/'proof',tag))
            with self.assertRaises(ValueError):
                reopen(ROOT,b,1,d/'proof2',tag2,d)
            self.assertFalse((d/'tampered').exists())

    def test_restore_refuses_corruption_and_collision(self):
        from checkpoint import pack,restore
        from src.r02_epoch_ledger import Ledger,token
        m = self.model
        with TemporaryDirectory() as d:
            p,z,dest = (Path(d)/s for s in ('world','frames','copy'))
            l = Ledger(p,m.initial,m)
            head = list(token(l.genesis()))
            l.close()
            w = dict(factor=1,model=m.initial['model'],context=m.context,head=head,
                     db_bytes=p.stat().st_size,db_sha256=gp.digest(p))
            meta = pack(p,w,z)
            with self.assertRaises(ValueError):
                restore(z,dict(meta,frames=[[1,'incorrect']]),dest)
            self.assertFalse(dest.exists())
            self.assertEqual(restore(z,meta,dest),w['db_sha256'])
            with self.assertRaises(ValueError):
                restore(z,meta,dest)
            self.assertEqual(p.read_bytes(),dest.read_bytes())


if __name__=='__main__':
    unittest.main(verbosity=2)

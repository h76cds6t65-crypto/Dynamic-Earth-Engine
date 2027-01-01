# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Synthetic E002/E003 checks and fault tests for both native basin paths."""
from contextlib import closing,redirect_stdout
from fractions import Fraction as F
import io
import os
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest

from free_basin import LocalBasin,FreeBasin,connected,reachable,balance,mix,partition,LOCAL
from run_basin import DB,MS,produce,bound,replay,extend
from worker import Bridge

ROOT = Path(os.environ['M1_ROOT']).resolve()


def graph(edges,seeds):
    adj = {}
    for i,j in edges:
        adj.setdefault(i,[]).append(j)
        adj.setdefault(j,[]).append(i)
    return sorted(adj),set(seeds),None,adj,None,None


class Topology(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from parallel_replay import model_args
        from run_common import preflight
        preflight(model_args(ROOT,1))

    def test_barrier_opens_and_recloses(self):
        g = graph([('sea','sill'),('sill','pond')],['sea'])
        bed = dict(sea=F(-1),sill=F(1),pond=F(-2))
        pond = dict(sea=(F(-1),F(1)),sill=(F(1),F(4)),pond=(F(-2),F(5)))
        self.assertEqual(reachable(g,pond),{'sea'})
        self.assertEqual(connected(g,bed,F(1)),{'sea'})
        pond['sill'] = F(0),F(4)
        self.assertEqual(reachable(g,pond),set(bed))
        pond['sill'] = F(1),F(4)
        self.assertEqual(reachable(g,pond),{'sea'})
        self.assertEqual(reachable(g,dict(pond,sea=(F(-1),F(-1)))),set())

    def test_monotone_under_rise(self):
        g = graph([('sea','sill'),('sill','pond'),('pond','ridge')],['sea'])
        bed = dict(sea=F(-1),sill=F(1),pond=F(-2),ridge=F(3))
        old = set()
        for k in range(17):
            level = F(k,4)
            now = reachable(g,{i:(z,max(z,level)) for i,z in bed.items()})
            self.assertEqual(now,connected(g,bed,level))
            self.assertTrue(old<=now)
            old = now
        self.assertEqual(old,set(bed))

    def test_non_dominated_paths_against_slice_flood(self):
        rng = Random(73)
        g = graph([('a','b'),('a','c'),('b','d'),('c','d'),('d','e'),('e','f')],['a','f'])
        for _ in range(160):
            columns = {i:tuple(sorted(rng.choices(range(-4,6),k=2))) for i in g[0]}
            via_slices = set()
            for lo in range(-4,5):
                wet = {k for k,(z,h) in columns.items() if z<=lo<h}
                seen = wet & g[1]
                while True:
                    new = seen|({j for k in seen for j in g[3][k]} & wet)
                    if new==seen:
                        break
                    seen = new
                via_slices.update(seen)
            self.assertEqual(via_slices,reachable(g,columns))

    def test_equilibrium_and_rejection(self):
        g = graph([('a','b')],['a'])
        z = dict(a=F(0),b=F(1))
        area = dict(a=F(2),b=F(1))
        h,v,_ = balance(g,z,area,dict(a=F(3),b=F(2)),frozenset('a'))
        self.assertEqual((h,v),(F(2),dict(a=F(4),b=F(1))))
        # No retained water from an exposed cell is added to the seed.
        h,v,_ = balance(g,z,area,dict(a=F(1),b=F(1,4)),frozenset('ab'))
        self.assertEqual((h,v),(F(1,2),dict(a=F(1))))
        with self.assertRaisesRegex(ValueError,'unresolved spill'):
            balance(g,z,area,dict(a=F(3),b=F(-2)),frozenset('a'))
        with self.assertRaisesRegex(ValueError,'no wet'):
            balance(g,z,area,dict(a=F(0),b=F(8)),frozenset('a'))

    def test_signed_rounding(self):
        for n in (-3,-1,0,1,11):
            amounts = partition(n,{'c':F(2),'b':F(1),'a':F(1)})
            self.assertEqual(sum(amounts.values()),n)
            self.assertTrue(all(abs(amounts[k]-F(n*weight,4))<1 for k,weight in
                                [('a',1),('b',1),('c',2)]))


class Common(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = LocalBasin(ROOT,1,cached=True)

    def test_carrier_and_momentum(self):
        from bounded import NG,MOM
        a = (F(1),F(2,MOM),F(-2,MOM),F(3,NG),F(0))
        b = (F(2),F(-1,MOM),F(-3,MOM),F(6,NG),F(0))
        volumes = dict(a=F(2),b=F(1))
        new,tags,_ = mix(dict(a=a,b=b),dict(a=2,b=4),volumes)
        self.assertEqual(tags,dict(a=4,b=2))
        self.assertEqual([sum(row[j] for row in new.values()) for j in range(4)],
                         [a[j]+b[j] for j in range(4)])
        with self.assertRaisesRegex(ValueError,'opening tag'):
            mix(dict(a=a,b=b),dict(a=4,b=0),volumes)

    def test_no_sea_reset_and_wrong_state(self):
        from src.r02_epoch_ledger import pin,canonical
        m = self.model
        control = FreeBasin(ROOT,1)
        self.assertEqual(m.initial['core'],control.initial['core'])
        self.assertNotEqual(m.context,control.context)
        with self.assertRaises(ValueError):
            m.validate(control.initial)
        old = canonical(m.initial)
        with Bridge(ROOT).installed():
            new,row = m(m.initial,'advance',dict(opening=pin(m.initial),dt_ns=MS))
        self.assertEqual(old,canonical(m.initial))
        self.assertFalse(row['transport']['reset'])
        self.assertFalse('shifts' in row['basin'])
        self.assertNotEqual(row['basin']['range_m'][0],row['basin']['range_m'][1])
        for k,v in (('wet',[]),('head_m',['0x0','0x1'])):
            with self.assertRaises(ValueError):
                m.validate(dict(new,**{k:v}))
        with self.assertRaises(ValueError):
            m(new,'advance',dict(opening=pin(m.initial),dt_ns=MS))

    def test_batch_rollback_and_replay(self):
        from session_ledger import SessionLedger
        from src.r02_epoch_ledger import token
        m = self.model
        def fail(state,kind,q):
            if state['tick']:
                raise ValueError('injected after first')
            return m(state,kind,q)
        with Bridge(ROOT).installed(),closing(SessionLedger(':memory:',m.initial,fail)) as l:
            head = token(l.genesis())
            with self.assertRaisesRegex(ValueError,'injected'):
                l.advance_many(head,2,MS)
            self.assertEqual(l.verify(head),l.genesis())
            h = l.advance_many(head,1,MS)
            l.db.execute("UPDATE epoch_events SET body=body||' ' WHERE seq=1")
            with self.assertRaises(ValueError):
                l.verify(h)
            with self.assertRaises(ValueError):
                l.advance_many(h,1,MS)

    def test_sealed_copy_continuation_and_digests(self):
        with TemporaryDirectory() as tmp,redirect_stdout(io.StringIO()):
            a,b = Path(tmp)/'old',Path(tmp)/'new'
            trust = produce(ROOT,a,1,1,model=LOCAL)
            snapshot = (a/DB).read_bytes()
            with self.assertRaisesRegex(ValueError,'digest'):
                bound(a,'0'*64)
            with self.assertRaises(ValueError):
                produce(ROOT,a,1,2,model=LOCAL,resume=bound(a,trust)[1]['head'])
            next_trust = extend(ROOT,a,trust,b,2)
            self.assertEqual(replay(ROOT,b,next_trust)['full_chain'],'PASS')
            self.assertEqual(snapshot,(a/DB).read_bytes())
            with (b/DB).open('ab') as f:
                f.write(b'X')
            with self.assertRaises(ValueError):
                bound(b,next_trust)


if __name__=='__main__':
    unittest.main(verbosity=2)

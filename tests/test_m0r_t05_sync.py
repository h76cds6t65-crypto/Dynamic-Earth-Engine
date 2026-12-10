import unittest
from fractions import Fraction as F
from dataclasses import replace
from src.mixed_sync_candidate import Bridge,to_payload,to_float
from src.mixed_exchange_candidate import geometry,rates,advance
from tools.experiment_m0r93_sync import experiment,initial

class T05Sync(unittest.TestCase):
    def test_trace(self):
        e=experiment();self.assertEqual(e['screen'],'PASS_BOUNDED_SYNCHRONOUS_FLAT_REMAP')
        self.assertEqual(len(e['cases']),8);self.assertEqual(sum(c['steps'] for c in e['cases']),96)
        self.assertEqual(sum(c['denials'] for c in e['cases']),4)
        self.assertTrue(all(x['cached']<x['rebuild'] for x in e['geometry_builds']))
    def test_exact_float_payload(self):
        b=Bridge(4,4,501);s=b.start(frozenset(),initial('pulse',501));s,_=b.step(s)
        m,aa,groups=b.validate(s)
        for idx in groups.values():
            p=to_payload(s,m,aa,idx)
            self.assertEqual(tuple(to_float(x) for x in p),tuple(s.u[i] for i in idx))
            self.assertEqual(sum(x.water.exact for x in p),sum(F.from_float(s.u[i][0])*aa[i]*10**15 for i in idx))
    def test_noop_and_held_cells(self):
        b=Bridge(4,4,500);s=b.start(frozenset(),initial('pulse',500));s,_=b.step(s)
        t,r=b.transition(s,s.mask,F(0),expected_tick=s.tick,expected_history=s.history)
        self.assertEqual(t,s);self.assertEqual(r['receipts'],());self.assertEqual(r['float_residual'],(0,0,0))
        t,r=b.transition(s,frozenset({(1,1)}),F(0),expected_tick=s.tick,expected_history=s.history)
        old,_,_=b.validate(s);new,_,_=b.validate(t)
        for k,v in zip(old.keys,s.u):
            if k!='r1c1':self.assertEqual(v,t.u[new.keys.index(k)])
        self.assertNotIn('r1c1',new.keys);self.assertEqual(len(new.keys),len(old.keys)+3)
        self.assertEqual(t.tick,s.tick);self.assertEqual(t.time,s.time)
    def test_recomputed_solver(self):
        b=Bridge(4,4,500);s=b.start(frozenset(),initial('dam',500));s,_=b.step(s)
        s,_=b.transition(s,frozenset({(1,1),(1,2)}),F(0),expected_tick=s.tick,expected_history=s.history)
        m=geometry(4,4,500,s.mask);rate,flux=rates(m,s.u,9.81);dt=min(.01,.35/rate)
        expected,_=advance(m,s.u,dt,rate,flux);t,r=b.step(s)
        self.assertEqual(t.u,expected);self.assertEqual(r['dt'],dt);self.assertEqual(t.tick,s.tick+1)
    def test_stale_and_invalid(self):
        b=Bridge(4,4,500);s=b.start(frozenset(),initial('pulse',500));t,_=b.step(s)
        for tick,hist in ((s.tick,t.history),(t.tick,s.history)):
            with self.assertRaisesRegex(ValueError,'stale'):b.transition(t,frozenset(),F(0),expected_tick=tick,expected_history=hist)
        with self.assertRaises(ValueError):b.transition(t,frozenset({(4,0)}),F(0),expected_tick=t.tick,expected_history=t.history)
        with self.assertRaises(ValueError):b.step(replace(t,u=t.u[:-1]))
    def test_late_rejection_no_partial_publication(self):
        b=Bridge(4,4,501);s=b.start(frozenset(),initial('pulse',501));s,_=b.step(s)
        s,_=b.transition(s,frozenset({(3,3)}),F(0),expected_tick=s.tick,expected_history=s.history)
        for _ in range(2):s,_=b.step(s)
        old=s;before=repr(s)
        # first owner r0c0 would split successfully; last owner r3c3 merge fails.
        with self.assertRaisesRegex(ValueError,'energy budget'):b.transition(s,frozenset({(0,0)}),F(0),expected_tick=s.tick,expected_history=s.history)
        self.assertEqual(s,old);self.assertEqual(repr(s),before)
        t,r=b.transition(s,frozenset({(0,0)}),F(1000),expected_tick=s.tick,expected_history=s.history)
        self.assertEqual([x['owner'] for x in r['receipts']],['r0c0','r3c3']);self.assertEqual(t.mask,frozenset({(0,0)}))
    def test_odd_geometry_and_group_debt(self):
        b=Bridge(4,4,501);s=b.start(frozenset(),initial('dam',501));s,_=b.step(s)
        s,_=b.transition(s,frozenset({(1,2)}),F(0),expected_tick=s.tick,expected_history=s.history)
        for _ in range(3):s,_=b.step(s)
        m,aa,g=b.validate(s);p=to_payload(s,m,aa,g['r1c2'])
        self.assertEqual(sum(x.area for x in p),F(501**2,10**6));self.assertLessEqual(abs(sum(x.water.debt for x in p)),F(1,2))
        self.assertTrue(all(abs(x.water.debt)<1 for x in p))
        self.assertEqual(tuple(to_float(x) for x in p),tuple(s.u[i] for i in g['r1c2']))

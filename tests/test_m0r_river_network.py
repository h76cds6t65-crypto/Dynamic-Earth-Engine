import unittest
from dataclasses import FrozenInstanceError
from src.m0 import Rejected,MAX
from src.river_network_candidate import RiverPlan,step
from tools.experiment_m0r108_river import analytic,oracle,NS,KG
class RiverNetwork(unittest.TestCase):
    def test_chain_no_early_spend(self):
        r=[('a','b',NS),('b','out',NS),('out',None,None)];s={'a':10,'b':0,'out':0};p=RiverPlan(r)
        q=p.step(s,0,NS);self.assertEqual(q['after_ng'],{'a':0,'b':10,'out':0});self.assertEqual(p.step(q['after_ng'],NS,2*NS)['after_ng'],{'a':0,'b':0,'out':10});self.assertEqual(s['a'],10)
    def test_junction_closed(self):
        r=[('a','lake',NS),('b','lake',2*NS),('lake',None,None)];s={'a':20,'b':20,'lake':1};q=step(r,s,0,NS);self.assertEqual(q['after_ng'],{'a':0,'b':10,'lake':31});self.assertEqual(q,step(r[::-1],s,0,NS));self.assertEqual(q['after_ng'],oracle(r,s,NS)[0])
    def test_bad_graph(self):
        for r in [[],[('a','b',NS)],[('a','a',NS)],[('a','b',NS),('b','a',NS)],[('a',None,1)],[('a',None,None),('a',None,None)],[('a','b',True),('b',None,None)]]:
            with self.assertRaises(Rejected):RiverPlan(r)
    def test_bad_state(self):
        p=RiverPlan([('a','b',NS),('b',None,None)])
        for s,a,b in [({'a':1},0,1),({'a':True,'b':1},0,1),({'a':1,'b':MAX},0,NS),({'a':1,'b':0},0,NS+1),({'a':1,'b':0},0,0),({'a':1,'b':0},True,2)]:
            with self.assertRaises(Rejected):p.step(s,a,b)
    def test_plan_immutable_and_stall(self):
        r=[['a','b',4*NS],['b',None,None]];p=RiverPlan(r);r[0][1]='unknown'
        with self.assertRaises(FrozenInstanceError):p.nodes=()
        self.assertEqual(p.step({'a':1,'b':0},0,NS)['after_ng'],{'a':1,'b':0})
    def test_analytic_convergence(self):
        for n in (1,2):
            e=[analytic(n,NS//2**i)['max_normalized_error'] for i in range(4)];self.assertLess(e[-1],.025);self.assertTrue(all(a/b>1.6 for a,b in zip(e,e[1:])))

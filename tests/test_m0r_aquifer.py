import unittest,copy
from src.aquifer_candidate import step
from src.natural import NS
from src.m0 import Rejected
from tools.experiment_m0r117_aquifer import science
class Aquifer(unittest.TestCase):
    def setUp(self):
        self.s=dict(A=1000,B=500,surface=100,pumped=0)
        self.args=(self.s,(100,100),(0,0),(1,10,1),0,0,0,NS)
    def test_science(self):self.assertEqual(len(science()['seeded']),200)
    def test_equal_head_and_reverse(self):
        s=dict(self.s,A=500,B=500);r=step(s,*self.args[1:]);self.assertEqual(r['accepted_darcy_ng'],0)
        s=dict(self.s,A=500,B=1000);r=step(s,*self.args[1:]);self.assertEqual(r['exchange']['after_ng']['A'],550)
    def test_stability(self):
        a=list(self.args);a[3]=(10,10,1)
        with self.assertRaises(Rejected):step(*a)
    def test_overdraw_and_no_same_step_spend(self):
        a=list(self.args);a[4]=100;a[5]=1000
        with self.assertRaises(Rejected):step(*a)
        a=list(self.args);a[4]=101
        with self.assertRaises(Rejected):step(*a)
    def test_domain_and_order(self):
        for idx,v in [(1,(0,100)),(2,(True,0)),(3,(1,10,0)),(5,-1),(7,0)]:
            a=list(self.args);a[idx]=v
            with self.assertRaises(Rejected):step(*a)
        before=copy.deepcopy(self.args);r=step(*self.args)
        self.assertEqual(before,self.args)
        self.assertEqual(r,step(dict(reversed(list(self.s.items()))),*self.args[1:],integer=True))
    def test_offset_and_quantum(self):
        r=step(dict(self.s,A=0,B=0), (100,100),(1,0),(0,1,1),0,0,0,NS)
        self.assertEqual(r['accepted_darcy_ng'],0)
        r=step(dict(self.s,A=1,B=0),(100,100),(0,0),(1,1,1),0,0,0,NS)
        self.assertEqual(r['accepted_darcy_ng'],0);self.assertEqual(r['signed_exact_ng'],[1,100])

import unittest,copy
from src.m0 import Rejected
from src.natural import NS
from src.infiltration_candidate import step
from tools.experiment_m0r118_infiltration import science
class Infiltration(unittest.TestCase):
    def test_science(self):self.assertEqual(len(science()['seeded']),200)
    def test_zero_suction(self):
        r=step(dict(surface=10000,soil=0),100,1000,1000000,0,10,0,NS);self.assertEqual(r['accepted_ng'],1000)
    def test_finite_supply_and_capacity(self):
        self.assertEqual(step(dict(surface=3,soil=0),100,100,500000,100,100,0,NS)['accepted_ng'],3)
        self.assertEqual(step(dict(surface=1000,soil=4999),100,100,500000,100,100,0,NS)['accepted_ng'],1)
    def test_dry_and_inactive(self):
        for s,df,k in [(dict(surface=0,soil=0),1000000,100),(dict(surface=100,soil=0),0,100),(dict(surface=100,soil=0),1000000,0)]:
            self.assertEqual(step(s,10,100,df,100,k,0,NS)['accepted_ng'],0)
    def test_invalid(self):
        args=[dict(surface=100,soil=0),100,100,500000,100,100,0,NS]
        for i,v in [(0,dict(surface=0,soil=5001)),(1,True),(2,0),(3,1000001),(4,-1),(5,-1),(7,0)]:
            a=args[:];a[i]=v
            with self.assertRaises(Rejected):step(*a)
    def test_order_and_immutable(self):
        s=dict(surface=1000000,soil=1000);a=(s,1000,10000,500000,1000,100,0,NS);old=copy.deepcopy(a);r=step(*a);self.assertEqual(a,old);self.assertEqual(r,step(dict(reversed(list(s.items()))),*a[1:],bracket=True))

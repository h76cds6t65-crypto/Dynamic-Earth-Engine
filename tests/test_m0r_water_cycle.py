import unittest,copy
from src.water_cycle_candidate import step,STORES,LINKS
from src.natural import NS
from src.m0 import Rejected
from tools.experiment_m0r115_water_cycle import science
class WaterCycle(unittest.TestCase):
    def setUp(self):self.s=dict.fromkeys(STORES,0);self.r={k:0 for k,_,_ in LINKS}
    def test_science(self):self.assertEqual(len(science()['seeded']),200)
    def test_dry_and_delay(self):
        self.s['cloud']=100;r=step(self.s,dict(self.r,rain=100,infiltration=100,evaporation=100),100,250000,0,NS);self.assertEqual(r['exchange']['after_ng']['surface'],100);self.assertEqual(r['accepted_ng']['evaporation'],0);self.assertEqual(r['accepted_ng']['infiltration'],0)
    def test_energy_capacity_and_floor(self):
        self.s['surface']=100;self.s['soil']=8;r=step(self.s,dict(self.r,infiltration=100,evaporation=100),10,7499,0,NS);self.assertEqual(r['accepted_ng']['infiltration'],2);self.assertEqual(r['accepted_ng']['evaporation'],2);self.assertEqual(r['energy']['unused_nj'],2499)
        r=step(self.s,dict(self.r,evaporation=3),10,100000,0,NS//2);self.assertEqual(r['accepted_ng']['evaporation'],1)
    def test_competition(self):
        self.s['surface']=10
        with self.assertRaises(Rejected):step(self.s,dict(self.r,infiltration=10,evaporation=10),100,25000,0,NS)
    def test_invalid(self):
        for args in [(self.s,self.r,0,-1,0,NS),(self.s,self.r,0,0,NS,NS),(dict(self.s,soil=1),self.r,0,0,0,NS),(self.s,dict(self.r,unknown=1),0,0,0,NS),(dict(self.s,vapor=True),self.r,0,0,0,NS)]:
            with self.assertRaises(Rejected):step(*args)
    def test_order_and_immutable(self):
        self.s['surface']=100;self.r['infiltration']=50;before=copy.deepcopy((self.s,self.r));r=step(self.s,self.r,100,0,0,NS);self.assertEqual(before,(self.s,self.r));self.assertEqual(r,step(dict(reversed(list(self.s.items()))),dict(reversed(list(self.r.items()))),100,0,0,NS,fraction=True))

import unittest,copy
from src.solute_candidate import step,LAND
from src.water_cycle_candidate import STORES,LINKS
from src.natural import NS
from src.m0 import Rejected
from tools.experiment_m0r116_solute import science

class Solute(unittest.TestCase):
    def setUp(self):
        self.s=dict.fromkeys(STORES,0);self.r={k:0 for k,_,_ in LINKS}
        self.t=dict.fromkeys(LAND,(0,0));self.cap=dict.fromkeys(LAND,1)
    def test_science(self):
        a=science();self.assertEqual(len(a['seeded']),200);self.assertEqual(len(a['masks']),7)
    def test_evaporation_and_residue(self):
        self.s['surface']=10;self.t['surface']=(8,0)
        a=step(self.s,dict(self.r,evaporation=5),10,12500,0,NS,self.t,self.cap)
        self.assertEqual(a['after_pmol']['surface'],[5,3])
        self.assertEqual(a['water']['exchange']['after_ng']['vapor'],5)
    def test_dry_no_early_transport(self):
        self.s['cloud']=10;self.t['surface']=(0,8)
        a=step(self.s,dict(self.r,rain=10,runoff=10),10,0,0,NS,self.t,self.cap)
        self.assertEqual(a['after_pmol']['surface'],[8,0]);self.assertEqual(a['after_pmol']['lake'],[0,0])
    def test_start_partition_and_invalid(self):
        for tracer,cap in [(dict(self.t,surface=(1,0)),self.cap),(dict(self.t,surface=(0,-1)),self.cap),(self.t,dict(self.cap,surface=True)),(dict(self.t,vapor=(0,0)),self.cap),(self.t,dict(self.cap,sea=1))]:
            with self.assertRaises(Rejected):step(self.s,self.r,0,0,0,NS,tracer,cap)
    def test_competing_water(self):
        self.s['surface']=10;self.t['surface']=(8,0)
        with self.assertRaises(Rejected):step(self.s,dict(self.r,infiltration=10,evaporation=10),10,25000,0,NS,self.t,self.cap)
    def test_order_immutable_and_fraction(self):
        self.s['surface']=10;self.t['surface']=(7,0);self.r['runoff']=3
        args=(self.s,self.r,10,0,0,NS,self.t,self.cap);before=copy.deepcopy(args)
        a=step(*args);self.assertEqual(args,before)
        self.assertEqual(a,step(*(dict(reversed(list(x.items()))) if isinstance(x,dict) else x for x in args),fraction=True))

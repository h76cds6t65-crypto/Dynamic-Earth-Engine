import unittest,copy
from src.cryosphere_candidate import step,STORES,PAIRS
from src.natural import NS
from src.m0 import Rejected
from tools.experiment_m0r121_cryosphere import science

class Cryosphere(unittest.TestCase):
    def setUp(self):self.s=dict.fromkeys(STORES,0);self.h={k:0 for k,_,_ in PAIRS}
    def test_science(self):self.assertEqual(len(science()['seeded']),200)
    def test_four_pairs_and_reversal(self):
        for k,i,l in PAIRS:
            s=dict(self.s,**{i:9});r=step(s,dict(self.h,**{k:9*334}),0,1,0,NS)
            self.assertEqual(r['exchange']['after_ng'][l],9)
            a=step(r['exchange']['after_ng'],dict(self.h,**{k:-9*334}),0,1,NS,2*NS)
            self.assertEqual(a['exchange']['after_ng'],s);self.assertEqual(a['latent_change_nj'],-9*334)
    def test_finite_and_signed_unused(self):
        r=step(dict(self.s,snow=2,soil_liquid=1),dict(self.h,snow=1000,permafrost=-999),0,1,0,NS)
        self.assertEqual(r['heat']['snow']['unused_nj'],332);self.assertEqual(r['heat']['permafrost']['unused_nj'],-665)
        self.assertEqual(r['heat_residual_nj'],0)
    def test_no_same_window_spend_or_competing(self):
        with self.assertRaises(Rejected):step(dict(self.s,land_ice=10),dict(self.h,land=3340),10,1,0,NS)
        with self.assertRaises(Rejected):step(dict(self.s,land_liquid=10),dict(self.h,land=-3340),1,1,0,NS)
    def test_invalid(self):
        for s,h,d,a,e in [(dict(self.s,snow=True),self.h,0,1,NS),(self.s,dict(self.h,land=True),0,1,NS),(self.s,self.h,-1,1,NS),(self.s,self.h,0,0,NS),(self.s,self.h,0,1,0),(dict(self.s,unknown=0),self.h,0,1,NS)]:
            with self.assertRaises(Rejected):step(s,h,d,a,0,e)
    def test_immutable_rational(self):
        s=dict(self.s,land_liquid=17);h=dict(self.h);before=copy.deepcopy((s,h));r=step(s,h,17,6,0,NS)
        self.assertEqual(r['ideal_depth_change_nm'],[17,6]);self.assertEqual((s,h),before)
        self.assertEqual(r,step(dict(reversed(list(s.items()))),dict(reversed(list(h.items()))),17,6,0,NS,gcd_depth=True))

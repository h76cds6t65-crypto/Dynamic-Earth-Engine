import copy,unittest
from fractions import Fraction
from src.m0 import Rejected,MAX
from src.ocean_dissolved_candidate import step,FIELDS,mass_ng
from tools.experiment_m0r140_dissolved import explicit,science

class Dissolved(unittest.TestCase):
    def test_science(self): self.assertEqual(science()['cases'],201)
    def test_explicit(self):
        args=explicit(); r=step(*args); self.assertEqual(r['after']['upper'],dict.fromkeys(FIELDS,40)); self.assertEqual(r['after']['river'],dict.fromkeys(FIELDS,0))
    def test_units(self):
        self.assertEqual(mass_ng('o2_pmol',1000),32);self.assertEqual(mass_ng('dic_pmol_c',1),Fraction(12,1000))
        with self.assertRaises(Rejected): mass_ng('alkalinity_peq',1)
    def test_immutable_and_zero(self):
        a=list(explicit()); a[2]=a[3]=0; b=copy.deepcopy(a); self.assertEqual(step(*a)['after'],a[5]); self.assertEqual(a,b)
    def test_dry_and_invalid(self):
        for v in (-1,True,MAX+1):
            a=list(explicit()); a[5]['upper']['o2_pmol']=v
            with self.assertRaises(Rejected):step(*a)
        a=list(explicit());a[0]['river']['water_ng']=0;a[3]=0
        with self.assertRaises(Rejected):step(*a)
    def test_overflow_and_no_overdraw(self):
        a=list(explicit());a[5]['upper']['dic_pmol_c']=MAX;a[5]['river']['dic_pmol_c']=MAX;a[2]=0
        for fused in (False,True):
            with self.assertRaises(Rejected):step(*a,fused=fused)
        a=list(explicit());a[2]=1001
        with self.assertRaises(Rejected):step(*a)

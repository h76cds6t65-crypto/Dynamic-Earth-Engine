import copy,unittest
from src.m0 import Rejected,MAX
from src.soil_nutrient_candidate import step
from tools.experiment_m0r142_soil_nutrient import explicit,science

class Nutrient(unittest.TestCase):
    def test_science(self): self.assertEqual(science()['cases'],203)
    def test_competing_and_no_reuse(self):
        r=step(*explicit())['elements']['N'];self.assertEqual(r['after']['plant'],20);self.assertEqual(r['after']['soil'],[120,0]);self.assertEqual(r['after']['amendment'],0)
    def test_immutable(self):
        a=explicit();b=copy.deepcopy(a);self.assertEqual(step(*a,shared=True),step(*a,shared=False));self.assertEqual(a,b)
    def test_invalid(self):
        for v in (-1,True,MAX+1):
            a=explicit();a[-1]['N']['uptake']=v
            with self.assertRaises(Rejected):step(*a)
        a=explicit();a[6]['P']['soil']=[100,1]
        with self.assertRaises(Rejected):step(*a)
    def test_dry(self):
        a=list(explicit());a[0]['soil']=0;a[1]['recharge']=0;a[6]['N']['soil']=[0,100];a[6]['P']['soil']=[0,100]
        r=step(*a);self.assertEqual(r['elements']['N']['after']['plant'],0)
    def test_overflow(self):
        a=explicit();a[6]['N']['plant']=MAX
        with self.assertRaises(Rejected):step(*a)

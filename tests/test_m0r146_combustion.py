import unittest,copy
from src.m0 import Rejected,MAX
from src.combustion_budget_candidate import step
from tools.experiment_m0r146_combustion import explicit,science

class Combustion(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],202)
    def test_wet_and_empty(self):
        a=explicit();b=copy.deepcopy(a);r=step(*a);self.assertEqual(r['receipts']['a']['oxidized_pmol'],0);self.assertEqual(r['after']['empty'],a[0]['empty']);self.assertEqual(a,b)
    def test_limited(self):
        for key in ('fuel','oxygen','chemical'):
            a=explicit();a[0]['a']['liquid']=0;a[0]['a'][key]=0;self.assertEqual(step(*a)['receipts']['a']['oxidized_pmol'],0)
        a=explicit();a[0]['a']['heat']=2;self.assertEqual(step(*a)['receipts']['a']['dried_pmol'],0)
    def test_invalid(self):
        for n in (-1,True,MAX+1):
            a=explicit();a[1]['a']['dry']=n
            with self.assertRaises(Rejected):step(*a)
        a=explicit();a[0]['a']['vapor']=MAX
        with self.assertRaises(Rejected):step(*a)

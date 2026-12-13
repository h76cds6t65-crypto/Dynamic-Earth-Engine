import unittest,tempfile,pathlib
from tools.experiment_m0r247_e088 import STOCK,DEMAND,oracle,fast_two,run_world,fixtures,science
from src.road_villages import allocate

class E088Local(unittest.TestCase):
    def test_original_case(self):
        self.assertEqual(sum(DEMAND.values()),130_000_000)
        self.assertEqual(allocate(DEMAND,STOCK),{'internal':53846154,'external':46153846})
    def test_native_execution(self):
        with tempfile.TemporaryDirectory() as d:
            a=run_world(pathlib.Path(d)/'a.db');b=run_world(pathlib.Path(d)/'b.db',True)
        self.assertEqual(a,b);self.assertEqual(a['after_g']['A'],0);self.assertEqual(a['residual_g'],0)
        self.assertIn('exceeds unreserved inventory',a['rejection'])
        self.assertTrue(a['retry_equal'] and a['reopen_equal'])
    def test_no_overspend(self):
        for d,cap in fixtures():
            a=allocate(d,cap)
            self.assertEqual(a,oracle(d,cap));self.assertLessEqual(sum(a.values()),cap)
            self.assertTrue(all(0<=a[k]<=d[k] for k in a))
    def test_optional_two_claims(self):
        for d,cap in fixtures():self.assertEqual(fast_two(d,cap),oracle(d,cap))
    def test_formal_distinction(self):
        a=science();self.assertEqual(a['id'],'E088');self.assertEqual(a['local_result'],'PASS');self.assertEqual(a['formal'],'NOT_RUN')

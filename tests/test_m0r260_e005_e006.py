import unittest
from tools.experiment_m0r260_e005_e006 import trace,EXPECTED,closed_slope
class TestOriginalCoast(unittest.TestCase):
    def test_original_failure(self):
        a,b=[trace(f)['result']['sediment_out_kg'] for f in (2,4)]
        self.assertEqual((a,b),EXPECTED[1:]);self.assertGreater(abs(b-a)/b,.1)
    def test_exact_trace(self):
        a=trace(2,retain=True);b=trace(2,indexed=True);self.assertEqual(a,b)
    def test_half_step(self):
        r=trace(2,8,indexed=True);self.assertEqual(r['result']['solid_residual_ng'],0);self.assertEqual(r['budget']['steps'],32)
    def test_closed_slope(self):
        r=closed_slope();self.assertEqual((r["water_residual_ng"],r["solid_residual_ng"]),(0,0));self.assertEqual(len(r["rows"]),4)

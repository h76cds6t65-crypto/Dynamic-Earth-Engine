import unittest
from src.moisture_condensation_candidate import adjust,saturation,NG
from src.m0 import Rejected,MAX
from tools.experiment_m0r112_moisture import science

class Moisture(unittest.TestCase):
    def test_dry(self):
        a=adjust(0,123,NG,280,100000,2000,0);self.assertEqual((a['condensed_ng'],a['cloud_after_ng'],a['end_k']),(0,123,280))
    def test_anchor(self):
        self.assertAlmostEqual(saturation(273.15,100000,NG),NG*.622*611.2/(100000-611.2),places=5)
    def test_feedback(self):
        a=adjust(NG//50,0,NG,280,100000,2000,0);self.assertGreater(a['condensed_ng'],0);self.assertLess(a['condensed_ng'],NG//50-saturation(280,100000,NG));self.assertEqual(a['water_residual_ng'],0)
    def test_invalid(self):
        a=[NG//50,0,NG,280,100000,2000,0]
        for i,v in [(0,-1),(1,-1),(2,0),(3,250),(4,0),(5,0),(6,True)]:
            b=a.copy();b[i]=v
            with self.assertRaises((ValueError,Rejected)):adjust(*b)
        with self.assertRaises(Rejected):adjust(NG//50,MAX,NG,280,100000,2000,0)
        self.assertEqual(adjust(NG//25,0,NG,320,60000,1000,0)['condensed_ng'],0)
    def test_science(self):
        r=science();self.assertEqual(len(r['cases']),204);self.assertLessEqual(r['max_reference_ng_error'],1)

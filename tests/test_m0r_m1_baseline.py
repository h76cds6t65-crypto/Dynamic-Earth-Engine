import unittest
from src.abrupt_boundary_reference import Reference
from tools.experiment_m0r23 import strip, baseline

class BaselineAudit(unittest.TestCase):
    def test_historical_coarse_pair(self):
        a,b=baseline((2,4))
        self.assertTrue(a['archived_exact'] and b['archived_exact'])
        self.assertGreater(abs(a['sediment_out_kg']-b['sediment_out_kg'])/b['sediment_out_kg'], .1)
    def test_reference_integral_partition(self):
        r=Reference(1); vals=r.averages(40)
        self.assertAlmostEqual(sum((v-1000)*.125 for v in vals),5000-r.export_kg_per_m(),places=9)
    def test_reference_modes(self):
        r=Reference(1);q=Reference(1,256)
        self.assertLessEqual(max(abs(a-b) for a,b in zip(r.averages(40),q.averages(40))),1e-9)
        self.assertLessEqual(abs(r.export_kg_per_m()-q.export_kg_per_m()),1e-9)
    def test_reference_equivalence(self):
        r=Reference(1);self.assertEqual(r.averages(40,indexed=False),r.averages(40))
    def test_invalid_inputs(self):
        for t in (0, float('nan'), 11, True):
            with self.assertRaises(ValueError):Reference(t)
        with self.assertRaises(ValueError):Reference(1).integral(-1,1)
        with self.assertRaises(ValueError):strip(3)
    def test_spatial_reference(self):
        rows=[strip(f) for f in (1,2,4,8)]
        self.assertTrue(all(r['water_residual_ng']==0 for r in rows))
        self.assertTrue(all(a['rmse_mm']>b['rmse_mm'] and a['export_abs_error']>b['export_abs_error'] for a,b in zip(rows,rows[1:])))
        self.assertLessEqual(rows[-1]['export_relative'], .1)
    def test_time_probe(self):
        for d in (4,8,16):self.assertEqual(strip(4,d)['water_residual_ng'],0)

import unittest
from math import fsum
from src import wetdry_reference as w
from src.m0 import Rejected
from tools.experiment_wetdry import abrupt_bed
from tools.experiment_coastal_refinement import abrupt

class WetDry(unittest.TestCase):
    def test_exact_initial_and_final_mass(self):
        for n in (16,32,64,128):
            for t in (0,1,4):self.assertEqual(fsum(w.exact_volumes(n,t)),w.exact_mass(t))
    def test_exact_support_moves(self):
        for t,num in ((0,4),(4,8)):
            self.assertEqual(sum(x>0 for x in w.exact_volumes(16,t)),num)
    def test_inflow_matches_mass_change(self):
        self.assertAlmostEqual(w.inflow(1,.5),w.exact_mass(1.5)-w.exact_mass(1))
    def test_nonnegative_and_conservation(self):
        r=w.run(32);self.assertGreaterEqual(r['min_volume_m3'],0);self.assertLessEqual(r['max_residual_m3'],1e-11)
    def test_mesh_convergence(self):
        e=[w.run(n)['l1_m3'] for n in (16,32,64,128)];self.assertTrue(all(a>b for a,b in zip(e,e[1:])))
    def test_front_threshold(self):
        r=w.run(128);self.assertLessEqual(r['front_error_m'],2*r['dx_m'])
    def test_cache_equivalence(self):self.assertEqual(w.run(32,reuse=False),w.run(32,reuse=True))
    def test_invalid_inputs(self):
        for v,t,dt in (([-1],0,.01),([1],0,5),([1]*16,0,1),([float('nan')],0,.1)):
            with self.assertRaises(Rejected):w.step(v,t,dt)
    def test_floor_preserves_original(self):
        a,b=abrupt_bed(2),abrupt(2)
        for k in ('state_hash','receipt_hash','sediment_out_kg','water_out_kg'):self.assertEqual(a[k],b[k])
    def test_rounding_bound_and_balance(self):
        a,b=abrupt_bed(2),abrupt_bed(2,nearest=True)
        self.assertLess(a['max_bed_error_mm'],1);self.assertLessEqual(b['max_bed_error_mm'],.5)
        for r in (a,b):self.assertEqual((r['water_residual_ng'],r['solid_residual_ng']),(0,0))

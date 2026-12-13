import unittest
from tools.experiment_m0r221_vacuum import H,T,point,integral,averages,checks,run

class Vacuum(unittest.TestCase):
    def test_reference_independent(self):
        self.assertLess(checks()['pde'],1e-7)
    def test_dry_and_far_state(self):
        self.assertEqual(point(0,T),(0.,0.))
        self.assertEqual(integral(-T,T,T),(0.,0.))
        self.assertEqual(point(-4*T,T),(H,-3*H))
        self.assertEqual(integral(-.5,.5,0),(H,0.))
    def test_reference_mirror(self):
        for n in (32,64,128,256):
            for t in (0,T/4,T):
                self.assertEqual(averages(n,t),averages(n,t,mirror=True))
        with self.assertRaises(ValueError):averages(31,T,mirror=True)
    def test_coarse_ledger_and_dry_diagnostic(self):
        r=run(32)
        self.assertLessEqual(r['ledger'],1e-11)
        self.assertGreaterEqual(r['min_h'],0.)
        self.assertLessEqual(r['max_cfl'],.5)
        self.assertGreater(r['steps'],0)
        self.assertEqual(r['threshold_dry_width'],0.) # retained diagnostic, not a physical pass

import unittest
from math import fsum,pi
from tools.experiment_m0r220_simple_wave import averages,reference_checks,inverse,c,integrate,errors,T,G
class SimpleWave(unittest.TestCase):
    def test_reference(self):
        for a in (.1,-.1):
            self.assertLess(reference_checks(a)['quadrature_max'],2e-10)
    def test_initial_exact_moments(self):
        for a in (.1,-.1):
            u=averages(24,0,a);self.assertAlmostEqual(fsum(v[0] for v in u)/24,(1+a*a/2)/G,places=14)
            self.assertAlmostEqual(fsum(v[1] for v in u)/24,2*a*a/G,places=14)
    def test_shared_exact(self):
        for a in (.1,-.1):
            for t in (0,T/2,T):self.assertEqual(averages(96,t,a),averages(96,t,a,True))
    def test_domain_and_cfl(self):
        with self.assertRaises(ValueError):averages(24,1/(3*.1*2*pi),.1)
        with self.assertRaises(ValueError):averages(24,0,1)
        with self.assertRaises(ArithmeticError):integrate(48,12,.1)
    def test_small_trajectory(self):
        r=integrate(24,48,.1);self.assertLess(r['max_ledger'],1e-11);self.assertGreater(r['min_h'],0)
        self.assertLess(errors(r['final'],averages(24,T,.1))[1],.05)

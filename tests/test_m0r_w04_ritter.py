import unittest
from math import fsum,sqrt
from tools.experiment_m0r57_ritter import reference,errors,experiment,H,L

class Ritter2D(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.result=experiment()
    def test_initial_and_reference_mass(self):
        for n in (16,32,64):
            for k in (0,1):
                for t in (0,1):
                    u=reference(n,k,t=t)
                    self.assertAlmostEqual(fsum(v[0] for v in u)*(L/n)**2,H*L*L/2,places=12)
                    self.assertLessEqual(max(abs(v[2]-k*v[1]) for v in u),1e-14)
                    self.assertGreaterEqual(min(v[0] for v in u),-1e-14)
                self.assertLessEqual(max(errors(reference(n,k,8),reference(n,k))),.002)
    def test_axial_gate(self): self.assertTrue(self.result['pass_by_direction']['0'])
    def test_oblique_gate(self): self.assertTrue(self.result['pass_by_direction']['1'])
    def test_overlap_rejected(self):
        with self.assertRaises(ValueError): reference(16,1,t=2)

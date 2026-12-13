import unittest
from fractions import Fraction as F
from src.saturated_bed_candidate import exchange,batch
from tools.experiment_m0r245_saturated import oracle,rejects

class Saturated(unittest.TestCase):
    def test_exact_energy_and_closed_water(self):
        g=(2,-3,3,1,2000,1,2); s=(2*10**8,6*10**8); W=10**10; d=2*10**8
        a,b,gap=exchange(g,s,W,d)
        self.assertEqual(a[4],oracle(g,s,a[3])); self.assertEqual(b[4],oracle(g,(0,8*10**8),b[3]));self.assertEqual(sum(a[1]),sum(b[1]));self.assertEqual(a[2],b[2]);self.assertGreaterEqual(gap,0)
    def test_tie_low(self):
        a,b,gap=exchange((1,0,1,0,2000,1,2),(0,0),3,0);self.assertEqual(a[3],(1,2));self.assertEqual(gap,0)
    def test_bed_displacement_requires_water_redistribution(self):
        a,b,gap=exchange((1,0,1,0,2000,1,2),(4,0),20,4);self.assertNotEqual(a[3],b[3]);self.assertGreater(gap,0)
    def test_rejections(self):self.assertEqual(rejects(),8)
    def test_cache_equal(self):
        cases=[((1,0,1,0,2000,1,2),(4,0),20,d) for d in (0,2,4)]
        self.assertEqual(batch(cases),batch(cases,cached=True))
    def test_submergence_boundary(self):
        a,b,gap=exchange((1,0,1,0,2000,1,2),(2,0),2,2)
        self.assertEqual(a[3],(0,2)); self.assertEqual(b[3],(2,0));self.assertEqual(a[2],b[2]);self.assertGreater(gap,0)

import unittest
from fractions import Fraction as F
from src.nitrogen_branch_candidate import simulate
from tools.experiment_m0r235_nitrogen import science,continuum,discrete

class NitrogenBranchTests(unittest.TestCase):
    def test_science(self):
        r=science(); self.assertEqual(r['passed'],15)
    def test_zero_and_equal_rates(self):
        self.assertEqual(simulate((0,0,2,3),(F(1),F(1),F(0)),4)[0],(0,0,2,3))
        self.assertEqual(sum(discrete((100,0,0,0),(F(1),F(1),F(0)),4)),100)
        self.assertAlmostEqual(float(sum(continuum((100,0,0,0),(F(1),F(1),F(0))))),100)
    def test_no_reuse_and_quantization(self):
        self.assertEqual(simulate((100,0,0,0),(F(1),F(1),F(0)),1)[0],(0,100,0,0))
        self.assertEqual(simulate((1,0,0,0),(F(1),F(1),F(0)),2)[0],(1,0,0,0))
    def test_invalid(self):
        for initial,rates,n in (((-1,0,0,0),(F(1),F(0),F(0)),1),((1,0,0,0),(F(1),F(1),F(1)),1),((1,0,0,0),(F(-1),F(0),F(0)),1),((1,0,0,0),(F(1),F(0),F(0)),0)):
            with self.assertRaises(ValueError): simulate(initial,rates,n)

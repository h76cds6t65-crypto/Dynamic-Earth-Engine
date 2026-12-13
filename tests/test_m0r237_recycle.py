import unittest
from fractions import Fraction as F
from src.nutrient_recycle_candidate import simulate
from tools.experiment_m0r237_recycle import exact,independent_step

class RecycleTest(unittest.TestCase):
    def test_equilibrium_opposing(self):
        out,rows=simulate((8,8),F(1),F(1,2),1,indexed=True)
        self.assertEqual(out,(8,8));self.assertEqual(rows[0][4],(4,4))
    def test_reference_limits(self):
        self.assertAlmostEqual(float(exact((50,50),F(1),F(1),F(1))),1/3,places=15)
        self.assertEqual(exact((100,0),F(1),F(1,2),F(1)),0)
    def test_ledger_clocks(self):
        initial=(12345,6789);g,r,n=F(1),F(1,2),16
        a=simulate(initial,g,r,n);b=simulate(initial,g,r,n,indexed=True);self.assertEqual(a,b)
        for i,row in enumerate(a[1]):
            self.assertEqual(row[:3],(i,i+1,n));self.assertEqual(row[-1],independent_step(*row[3],g,r,n)[0]);self.assertEqual(sum(row[-1]),sum(initial))
    def test_reject(self):
        for args in [((0,0),F(1),F(1),1),((-1,2),F(1),F(1),1),((1,2),F(2),F(1),1),((1,2),F(1),F(-1),1),((1,2),F(1),F(1),0),((1,2),1,F(1),1)]:
            with self.subTest(args=args),self.assertRaises(ValueError):simulate(*args)
    def test_tiny_stall(self):
        self.assertEqual(simulate((1,1),F(1),F(1,4),8)[0],(1,1))

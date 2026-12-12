import unittest
from fractions import Fraction as F
from tools.experiment_m0r184_slope import case, fixture, metrics, core

class Slope(unittest.TestCase):
    def test_exact_continuum_residual(self):
        g,h,sx,sy,t=map(F,('9.81','.2','.04','.03','.02'))
        qx,qy=-g*h*sx*t,-g*h*sy*t
        # Spatially constant h,q => all flux derivatives zero.
        self.assertEqual((qx/t+g*h*sx,qy/t+g*h*sy),(0,0))
    def test_core_and_boundary(self):
        for k in ('square','full','mixed'):
            c=case(8,k,(.04,.03))
            self.assertEqual(c['metrics']['area'],4)
            self.assertLessEqual(max(map(abs,c['ledger']['residual'])),1e-12)
    def test_index_reference(self):
        p,m,e,q,*_=fixture(8,'mixed',(.04,0.))
        self.assertEqual(metrics(p,m,e,q),metrics(p,m,e,q,indexed=False))
    def test_core_excludes_outside(self):
        self.assertTrue(core(((2000,-2000),(2000,-3000),(3000,-3000))))
        self.assertFalse(core(((1999,-2000),(2000,-3000),(3000,-3000))))

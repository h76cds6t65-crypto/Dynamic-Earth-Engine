from fractions import Fraction as F
import unittest, math
from src.manning_plane_vector import plane_mass
from src.manning_sheet_candidate import sheet_mass, step
from src.dynamic_manning import RHO_NG
from tools.experiment_m0r35_rotation import direction, averages, N
from tools.experiment_m0r35_plane_vector import evaluate

class TestRotation(unittest.TestCase):
    def test_old_direction_failure(self):
        self.assertAlmostEqual(direction(1,1)['mag_error_percent'],100*(2**.25-1),places=6)
        self.assertFalse(direction(1,1)['passed'])
        self.assertTrue(direction(1,0)['passed'])
    def test_plane_axial(self):
        w,h,s,t=F(1,2),F(4,25),F(1,1000),F(1,2048)
        self.assertEqual(plane_mass(w,h,s,0,N,t),(sheet_mass(w,h,s,N,t),0))
        self.assertEqual(plane_mass(w,h,0,0,N,t),(0,0))
    def test_exact_floor(self):
        w,h,sx,sy,t=F(1,2),F(4,25),F(4,1000),F(-3,1000),F(1,2048)
        m=plane_mass(w,h,sx,sy,N,t);common=(w*t*RHO_NG/N)**12*h**20/(sx*sx+sy*sy)**3
        for v,s in zip(m,(sx,sy)):
            p=common*s**12;self.assertLessEqual(abs(v)**12,p);self.assertGreater((abs(v)+1)**12,p)
        self.assertEqual(plane_mass(w,h,sy,sx,N,t),m[::-1]);self.assertEqual(plane_mass(w,h,-sx,-sy,N,t),tuple(-x for x in m))
    def test_plane_reference(self):
        for a,b in [(1,0),(4,3),(1,1),(3,4),(0,1),(-4,-3)]:self.assertTrue(evaluate(a,b)['passed'])
    def test_reference_support_mass(self):
        a=averages(F(1,2),1,64);b=averages(F(1,2),1.125,64)
        self.assertEqual(a[0],0);self.assertEqual(b[0],0)
        self.assertLess(abs(sum(a)-sum(b))/sum(a),.001)
        self.assertAlmostEqual(a[3*8+3],a[4*8+4])
    def test_reference_step_ledger_and_rejection(self):
        dx=F(1,2);m=tuple(round(h*float(dx*dx*RHO_NG)) for h in averages(dx,1))
        a,r=step(8,8,(0,)*64,m,dx,N,F(1,2048));self.assertEqual(sum(a),sum(m));self.assertEqual(r['residual_ng'],0)
        with self.assertRaises(ArithmeticError):step(8,8,(0,)*64,m,dx,N,1)
    def test_invalid(self):
        with self.assertRaises(ValueError):plane_mass(1,1,0.1,0,N,1)
        with self.assertRaises(ValueError):plane_mass(1,0,1,1,N,1)

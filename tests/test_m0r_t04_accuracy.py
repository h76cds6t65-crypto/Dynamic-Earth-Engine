import unittest, math
from tools.experiment_m0r90_accuracy import area,clip,integral,reference,fixture,case,H,C
class TestAccuracy(unittest.TestCase):
    def test_polynomial(self):
        p=[(0.,0.),(1.,0.),(0.,1.)]
        for i in range(4):
            for j in range(4-i):
                self.assertAlmostEqual(integral(p,lambda z:z[0]**i*z[1]**j),math.factorial(i)*math.factorial(j)/math.factorial(i+j+2),places=14)
    def test_clip(self):
        p=[(1.,-3.),(3.,-3.),(3.,-1.),(1.,-1.)]
        for n in ((1.,0.),(math.sqrt(.5),)*2):
            self.assertAlmostEqual(area(clip(p,n,0,False)),2.)
            self.assertAlmostEqual(area(clip(p,n,0,True)),2.)
    def test_initial(self):
        for angle in (0,45):
            for mode in ('coarse','full','strip'):
                n,m,p,u=fixture(8,mode,angle)
                self.assertAlmostEqual(math.fsum(area(a)*v[0] for a,v in zip(p,u)),.8,places=14)
    def test_constant_regions(self):
        n=(1.,0.); wet=[(0.,-1.),(1.,-1.),(1.,0.),(0.,0.)]; dry=[(3.,-1.),(4.,-1.),(4.,0.),(3.,0.)]
        self.assertEqual(reference(wet,n,.25),(H,0.,0.)); self.assertEqual(reference(dry,n,.25),(0.,0.,0.))
    def test_bounded_case(self):
        r=case(8,'strip',45); self.assertLessEqual(r['cfl'],.4); self.assertGreaterEqual(r['min_depth'],0); self.assertLessEqual(max(map(abs,r['residual'])),1e-12)
    def test_common_core(self):
        for mode in ('coarse','full','strip'):
            self.assertEqual(case(8,mode,45,True)['core_area_m2'],4.)

import unittest
from math import fsum
from src.translating_shear_reference import reference
from tools.experiment_m0r230_shear import quadrature, metrics

class TranslatingShear(unittest.TestCase):
    def test_cell_average(self):
        for k in ((1,2),(2,-1)):
            for s in (-1,1):
                u=reference(16,k,s,.3)
                for i,j in ((0,0),(7,4),(15,15)):
                    self.assertLessEqual(max(abs(a-b) for a,b in zip(u[j*16+i],quadrature(16,k,s,.3,i,j))),2e-5)
    def test_integral_and_cache(self):
        for n in (16,32,64):
            for k in ((1,2),(2,-1)):
                for s in (-1,1):
                    for t in (0,.3):
                        u=reference(n,k,s,t)
                        self.assertEqual(u,reference(n,k,s,t,cached=True))
                        self.assertAlmostEqual(fsum(a[1] for a in u)/(n*n),s*.3,places=14)
                        self.assertAlmostEqual(fsum(a[2] for a in u)/(n*n),-s*.1,places=14)
    def test_scope(self):
        for args in ((1,(1,2),1,0),(16,(0,1),1,0),(16,(1,2),0,0),(16,(1,2),1,.4)):
            with self.assertRaises(ValueError):reference(*args)
    def test_small_ledger(self):
        r=metrics(16,(1,2),1,'muscl_rk2')
        self.assertGreater(r['min_h'],0)
        self.assertLessEqual(max(map(abs,r['residual'])),1e-10)

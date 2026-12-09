import unittest, math
from fractions import Fraction as F
from src.uniform_flow_reference import mass_ng, strip, root_floor

class UniformFlow(unittest.TestCase):
    def test_exact_root(self):
        for k in (0,1,2,11,100,10**16):
            for x in (max(0,k**6-1),k**6,k**6+1):
                a=root_floor(x,6); self.assertLessEqual(a**6,x); self.assertGreater((a+1)**6,x)
                self.assertEqual(a,root_floor(math.isqrt(x),3))
    def test_formula(self):
        for h in (F(4,25),F(8,25)):
            for n in (F(3,200),F(3,100)):
                q=mass_ng(1,h,F(1,2000),n,F(1,256)); a=float(h); r=a/(1+2*a)
                ref=a*r**(2/3)*math.sqrt(.0005)/float(n)/256*1e15
                self.assertLessEqual(abs(q-ref),1+abs(ref)*1e-12)
    def test_depth_roughness(self):
        a=mass_ng(1,F(4,25),F(1,2000),F(3,200),F(1,256))
        b=mass_ng(1,F(8,25),F(1,2000),F(3,200),F(1,256))
        c=mass_ng(1,F(4,25),F(1,2000),F(3,100),F(1,256))
        self.assertGreater(b,a); self.assertIn(a-2*c,(0,1))
    def test_strip(self):
        for h in (F(4,25),F(8,25)):
            for n in (F(3,200),F(3,100)):
                results=[strip(dx,h,n) for dx in (F(1),F(1,2),F(1,4))]
                self.assertEqual(len({r['face_mass_ng'] for r in results}),1)
                for r in results:
                    self.assertGreater(r['face_mass_ng'],0); self.assertEqual(r['water_residual_ng'],0); self.assertGreaterEqual(r['min_stock_ng'],0)
    def test_invalid(self):
        for args in [(0,1,1,1,1),(1,-1,1,1,1),(1,1,0,1,1),(1,1,1,0,1),(1,1,1,1,False),(1,0.2,1,1,1)]:
            with self.assertRaises(ValueError): mass_ng(*args)
        with self.assertRaises(ValueError): strip(F(1,8),F(4,25),F(3,200))
    def test_replay(self):
        for dx in (F(1),F(1,2),F(1,4)):
            self.assertEqual(strip(dx,F(4,25),F(3,200)),strip(dx,F(4,25),F(3,200),optimized=False))

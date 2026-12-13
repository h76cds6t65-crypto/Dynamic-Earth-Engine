import unittest, math
from tools.experiment_m0r243_tangent import (G,H,C,L,T,point,band,reference,polygon_reference,projected,trial)

class TangentialBoost(unittest.TestCase):
    def test_reference_polygon(self):
        for k in (0,1):
            for t in (0.,T):
                for i in range(8):
                    for j in range(8):
                        a=band(8,k,(i+k*j)%8,t); b=polygon_reference(8,k,i,j,t)
                        for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=12)
    def test_boost_and_cache(self):
        for k in (0,1):
            for t in (0.,T):
                base=projected(reference(8,k,t,reuse=True),k)
                for b in (C,-C):
                    r=reference(8,k,t,b,True)
                    self.assertEqual(r,reference(8,k,t,b,False))
                    for (h,q,w),(h0,q0,_) in zip(projected(r,k),base):
                        self.assertAlmostEqual(h,h0,places=14);self.assertAlmostEqual(q,q0,places=14);self.assertAlmostEqual(w,b*h,places=14)
    def test_continuum_pde(self):
        # Smooth interiors of both fans; tangential flux is B times normal discharge.
        p=L/math.sqrt(2);d=1e-6
        for sign,center in ((1,p/2),(-1,0.)):
            for z in (-.5*C,0.,C):
                x=center+sign*z*T
                def state(s,t):
                    h,q=point(s,p,t);return (h,q,C*h)
                def flux(s,t):
                    h,q,w=state(s,t);return q,q*q/h+G*h*h/2,C*q
                a,b=state(x,T+d),state(x,T-d);f,g=flux(x+d,T),flux(x-d,T)
                for j in range(3):self.assertLess(abs((a[j]-b[j]+f[j]-g[j])/(2*d)),1e-7)
    def test_dry_support_and_ledger(self):
        for k in (0,1):
            p=L/math.sqrt(1+k*k)
            self.assertEqual(point(.75*p,p,T),(0.,0.))
            r=reference(32,k,T,C,True); d=L/32
            self.assertGreater(sum(v[0]==0 for v in r),0)
            self.assertAlmostEqual(math.fsum(v[0] for v in r)*d*d,H*L*L/2,places=12)
    def test_actual_small_run(self):
        for k in (0,1):
            r=trial(8,k,C);self.assertGreater(r['steps'],0);self.assertLess(max(map(abs,r['ledger'])),1e-10);self.assertGreaterEqual(r['min_h'],0)

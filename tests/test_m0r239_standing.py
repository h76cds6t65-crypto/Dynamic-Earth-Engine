import unittest
from math import fsum, hypot
from src.standing_wave_reference import reference,C,L,G
from src.swe_2d_candidate import step
from tools.experiment_m0r239_standing import error,run

class Standing(unittest.TestCase):
    def test_initial_and_mass(self):
        for k in ((1,0),(1,1)):
            for kind in ('continuum','semi','discrete'):
                a=reference(8,k,0,.001,kind,8); b=reference(8,k,.2,.001,kind,8)
                self.assertTrue(all(x[1:]==(0.,0.) for x in a)); self.assertAlmostEqual(fsum(x[0] for x in b),64.,places=12)
                self.assertAlmostEqual(fsum(x[1] for x in b),0.,places=12)
                self.assertAlmostEqual(fsum(x[2] for x in b),0.,places=12)
    def test_independent_linear_rhs(self):
        # Direct flux matrix from linearized SWE plus Rusanov diffusion,
        # applied on the grid; no Fourier formulas in oracle.
        n=8; dx=L/n; eps=.001; dt=1e-5
        def rhs(u):
            def flux(a,axis):
                h,x,y=a;return (x,G*(h-1),0.) if axis==0 else (y,0.,G*(h-1))
            def face(a,b,axis):return tuple(.5*(x+y-C*(v-w)) for x,y,w,v in zip(flux(a,axis),flux(b,axis),a,b))
            out=[]
            for j in range(n):
                for i in range(n):
                    c=u[j*n+i]; e=u[j*n+(i+1)%n]; w=u[j*n+(i-1)%n]; s=u[((j-1)%n)*n+i]; t=u[((j+1)%n)*n+i]
                    out.append(tuple((a-b+d-f)/dx for a,b,d,f in zip(face(w,c,0),face(c,e,0),face(s,c,1),face(c,t,1))))
            return out
        for k in ((1,0),(1,1)):
            t=.1; a=reference(n,k,t,eps,'semi'); lo=reference(n,k,t-dt,eps,'semi'); hi=reference(n,k,t+dt,eps,'semi')
            actual=rhs(a); expected=[tuple((x-y)/(2*dt) for x,y in zip(b,c)) for b,c in zip(hi,lo)]
            self.assertLess(max(abs(x-y) for a,b in zip(actual,expected) for x,y in zip(a,b)),1e-9)
    def test_fully_discrete_one_step(self):
        # Small perturbation nonlinear step vs independent linear prediction.
        for k in ((1,0),(1,1)):
            n=8; e=1e-6; dt=.02; a=reference(n,k,0,e); b,_=step(n,n,(0.,)*(n*n),a,L/n,L/n,dt,G,strict=True)
            self.assertLess(error(b,reference(n,k,dt,e,'discrete',1,'first'),e),1e-6)
    def test_cache(self):
        for k in ((1,0),(1,1)):
            self.assertEqual(reference(8,k,.2,.001),reference(8,k,.2,.001,cached=True))
    def test_guard(self):
        with self.assertRaises(ValueError): reference(8,(0,0),.2,.001)
        with self.assertRaises(ValueError): reference(8,(1,0),.2,-1)

import unittest
from math import hypot
from src.swe_2d_candidate import axis_face,step,run
from src.swe_topography_candidate import face
from tools.experiment_m0r53_w03 import experiment

class TwoD(unittest.TestCase):
    def test_oblique_flux(self):
        for x,y in ((.4,.3),(-.3,.4),(.3,-.4),(0.,.5)):
            u=(1.,x,y)
            for axis,expected in ((0,(x,x*x+4.905,x*y)),(1,(y,x*y,y*y+4.905))):
                a,b=axis_face(u,u,0.,0.,9.81,axis)
                self.assertEqual(a,b)
                for p,q in zip(a,expected): self.assertAlmostEqual(p,q,places=14)
    def test_reduction(self):
        z=(0.,.1,.3,.2); h=(1.,.8,.7,.9); q=(.2,.3,.1,.4)
        u=tuple(zip(h,q)); a=tuple((x,y,0.) for x,y in u); dt=.01
        f=tuple(face(u[i],u[(i+1)%4],z[i],z[(i+1)%4],9.81) for i in range(4))
        expected=tuple((h[i]+dt*(f[i-1][0]-f[i][0]),q[i]+dt*(f[i-1][2]-f[i][1]),0.) for i in range(4))
        r,_=step(4,3,z*3,a*3,1.,1.,dt,9.81)
        self.assertEqual(r,expected*3)
    def test_rotation(self):
        n=5; z=tuple(.02*((i*7)%9) for i in range(n*n)); u=tuple((1.-v,.2+.01*i,.1-.005*i) for i,v in enumerate(z))
        rotate=lambda a:tuple(a[(n-1-i)*n+j] for j in range(n) for i in range(n))
        vec=lambda a:tuple((h,-y,x) for h,x,y in rotate(a))
        a=run(n,n,z,u,1.,1.,.2); b=run(n,n,rotate(z),vec(u),1.,1.,.2)
        self.assertLessEqual(max(abs(x-y) for v,w in zip(vec(a.states),b.states) for x,y in zip(v,w)),1e-12)
        for r in (a,b): self.assertLessEqual(max(map(abs,r.residual)),1e-10)
        self.assertAlmostEqual(b.bed_impulse[0],-a.bed_impulse[1],places=12)
        self.assertAlmostEqual(b.bed_impulse[1],a.bed_impulse[0],places=12)
    def test_lake(self):
        z=(0.,.1,.25,.5,.125,0.)*2; u=tuple((1-v,0.,0.) for v in z)
        r=run(4,3,z,u,.25,.25,1.)
        self.assertLessEqual(max(abs(x-y) for v,w in zip(u,r.states) for x,y in zip(v,w)),1e-12)
        self.assertLessEqual(max(map(abs,r.residual)),1e-10)
    def test_invalid(self):
        for u in (((0.,0.,1.),)*4,((-1.,0.,0.),)*4,((1.,0.,float('nan')),)*4):
            with self.assertRaises(ValueError): run(2,2,(0.,)*4,u,1.,1.,1.)
        with self.assertRaises(ValueError): run(2,2,(0.,)*4,((1.,0.,0.),)*4,1.,1.,1.,cfl=.5)
    def test_shear(self):
        self.assertEqual(experiment()['screen'],'PASS_BOUNDED')

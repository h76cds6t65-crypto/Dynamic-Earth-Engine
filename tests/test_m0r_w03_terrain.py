import unittest
from src.swe_2d_candidate import run,step
from tools.experiment_m0r55_terrain import experiment

class Terrain(unittest.TestCase):
    def test_screen(self):
        a=experiment()
        self.assertEqual(a['screen'],'PASS_BOUNDED')
    def test_flat_zero_reuse(self):
        u=tuple((1.+.01*(i%4),.2+.01*i,.1-.005*i) for i in range(25))
        args=(5,5,(0.,)*25,u,1.,1.,.2)
        self.assertEqual(run(*args,scheme='terrain_rk2'),run(*args,scheme='muscl_rk2'))
    def test_rotation(self):
        n=5; z=tuple(.02*((i*7)%9) for i in range(n*n)); u=tuple((1.-v,.2+.01*i,.1-.005*i) for i,v in enumerate(z))
        rotate=lambda a:tuple(a[(n-1-i)*n+j] for j in range(n) for i in range(n))
        vec=lambda a:tuple((h,-y,x) for h,x,y in rotate(a))
        a=run(n,n,z,u,1.,1.,.2,scheme='terrain_rk2'); b=run(n,n,rotate(z),vec(u),1.,1.,.2,scheme='terrain_rk2')
        self.assertLessEqual(max(abs(x-y) for v,w in zip(vec(a.states),b.states) for x,y in zip(v,w)),1e-12)
        self.assertLessEqual(max(map(abs,a.residual+b.residual)),1e-10)
        self.assertAlmostEqual(b.bed_impulse[0],-a.bed_impulse[1],places=12)
        self.assertAlmostEqual(b.bed_impulse[1],a.bed_impulse[0],places=12)
    def test_guards(self):
        with self.assertRaises(ValueError): run(2,2,(0.,)*4,((0.,0.,0.),)*4,1.,1.,.1,scheme='terrain_rk2')
        with self.assertRaises(ArithmeticError): step(2,2,(0.,)*4,((1.,0.,0.),)*4,1.,1.,1.,9.81,muscl=True,strict=True,terrain=True)
        z=(0.,1.,2.)*2; h=(2.,.01,1.)*2; u=tuple((v,0.,0.) for v in h)
        with self.assertRaisesRegex(ArithmeticError,'nonpositive reconstructed'): step(3,2,z,u,1.,1.,.001,9.81,muscl=True,strict=True,terrain=True)
        with self.assertRaises(ValueError): step(2,2,(0.,)*4,((1.,0.,0.),)*4,1.,1.,.1,9.81,terrain=True)

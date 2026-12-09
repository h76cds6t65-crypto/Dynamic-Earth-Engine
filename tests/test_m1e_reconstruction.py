import unittest,random
from src import shore_reconstruction as sr, coastal_refinement as c, natural as n
from tools.experiment_shore_reconstruction import coupled
from tools.experiment_coastal_refinement import abrupt
class Reconstruction(unittest.TestCase):
    def test_parent_means(self):
        rng=random.Random(810)
        for _ in range(50):
            p=[[rng.randrange(-5000,5000) for j in range(5)] for i in range(5)]
            f=rng.choice((2,4,8));z=sr.reconstruct(p,f,linear=True)
            for i in range(5):
                for j in range(5):
                    v=[z[f'r{i*f+a}c{j*f+b}'] for a in range(f) for b in range(f)]
                    self.assertEqual(sum(v),p[i][j]*f*f)
                    near=[p[r][s] for r,s in ((i,j),(i-1,j),(i+1,j),(i,j-1),(i,j+1)) if 0<=r<5 and 0<=s<5]
                    self.assertGreaterEqual(min(v),min(near));self.assertLessEqual(max(v),max(near))
    def test_planar(self):
        p=[[2000*j for j in range(5)] for i in range(5)];z=sr.reconstruct(p,4,linear=True)
        self.assertEqual([z[f'r5c{j}'] for j in range(4,8)],[1250,1750,2250,2750])
    def test_constant(self):self.assertEqual(set(sr.reconstruct([[3]*3]*3,8,linear=True).values()),{3})
    def test_weight(self):
        self.assertEqual(sr.weight(3000,-1000,0),(4000,3000));self.assertEqual(sr.weight(1000,-3000,0),(2,1));self.assertEqual(sr.weight(-1,-3,0),(2,1))
    def test_rest(self):
        g=c.cached_geometry(1,2,500);e={'r0c0':-1000,'r0c1':-500};w={k:-v*g[-2] for k,v in e.items()}
        self.assertEqual(sr.relax(e,w,['r0c0'],g[-1],1,2,500),(w,0,0,[],0))
    def test_weighted_flux(self):
        g=c.cached_geometry(1,2,500);e={'r0c0':-1000,'r0c1':3000};w={'r0c0':1000*g[-2],'r0c1':4000*g[-2]}
        a=sr.relax(e,w,['r0c0'],g[-1]//4,1,2,500);b=c.relax(e,w,['r0c0'],g[-1]//4,1,2,500);self.assertEqual(a[2],b[2]*2//3)
    def test_legacy(self):
        a,b=coupled(2),abrupt(2);self.assertEqual((a['state_hash'],a['receipt_hash']),(b['state_hash'],b['receipt_hash']))
    def test_coupled(self):
        for l in (False,True):
            a=coupled(2,linear=l,distance=True);self.assertEqual(a['water_residual_ng'],0);self.assertEqual(a['solid_residual_ng'],0)
    def test_reference(self):
        a,b=[coupled(2,linear=True,distance=True,reference=r,steps=8) for r in (True,False)];self.assertEqual((a['state_hash'],a['receipt_hash']),(b['state_hash'],b['receipt_hash']))

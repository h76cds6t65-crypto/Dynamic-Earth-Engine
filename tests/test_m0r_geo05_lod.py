import unittest
from copy import deepcopy
from src.m0 import digest,Rejected
from src.terrain_mesh_candidate import mesh
from src.terrain_lod_candidate import plan,select,emit,verify

class Lod(unittest.TestCase):
    def test_affine(self):
        m=mesh([[10*r+20*c for c in range(4)] for r in range(4)],100);h=digest(m);p=plan(m)
        s=select(p,(0,0,100000),200,100);l=emit(m,p,s)
        self.assertEqual((len(l['faces']),len(l['vertices'])),(32,25));self.assertTrue(verify(m,l)['exact_surface']);self.assertEqual(digest(m),h)
    def test_jagged(self):
        m=mesh([[1,10],[5,-4]],100);p=plan(m);s=select(p,(0,0,100000),200,100);l=emit(m,p,s);verify(m,l)
        self.assertLess(len(s['coarse']),4)
    def test_hysteresis_protected(self):
        m=mesh([[0]*2 for _ in range(2)],100);p=plan(m);o='r0c0'
        far=select(p,(50,-50,300),200,100);inside=select(p,(50,-50,150),200,100,previous=far);near=select(p,(50,-50,50),200,100,previous=inside)
        self.assertIn(o,inside['coarse']);self.assertNotIn(o,near['coarse']);self.assertNotIn(o,select(p,(50,-50,150),200,100)['coarse']);self.assertNotIn(o,select(p,(50,-50,300),200,100,previous=far,protected=[o])['coarse'])
        verify(m,emit(m,p,inside));verify(m,emit(m,p,near))
    def test_stale(self):
        m=mesh([[0]*2 for _ in range(2)],100);p=plan(m);s=select(p,(0,0,1000),200,100)
        q=plan(mesh([[1]*2 for _ in range(2)],100))
        with self.assertRaises(Rejected):select(q,(0,0,0),200,100,previous=s)
        with self.assertRaises(Rejected):select(p,(0,0,0),100,100)
        with self.assertRaises(Rejected):select(p,(0,0,0),200,100,protected=['bad'])
    def test_tamper(self):
        m=mesh([[0]*2 for _ in range(2)],100);p=plan(m);l=emit(m,p,select(p,(0,0,1000),200,100));q=deepcopy(l);q['faces'].pop();q['owners'].pop()
        with self.assertRaises(Rejected):verify(m,q)
    def test_diagonal_nonplanar(self):
        # xy bilinear corner field plus means adjusted to exact diagonal fan; GEO01 explicit corner path.
        from fractions import Fraction as F
        corners=[F(x) for x in [0,0,0,0,6,0,0,0,0]]
        m=mesh([[2,1],[1,2]],100,corner_heights=corners);p=plan(m);s=select(p,(0,0,1000),200,100);l=emit(m,p,s)
        self.assertEqual(len(s['coarse']),4);verify(m,l)

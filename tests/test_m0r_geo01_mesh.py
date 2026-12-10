import unittest
from fractions import Fraction as F
from src.terrain_mesh_candidate import mesh,snapshot
from src import m0_v19 as rt
from src.m0 import digest,Rejected
from tools.experiment_m0r64_geo01 import verify_export

class Mesh(unittest.TestCase):
    def test_flat(self):
        m=mesh([[10]*4 for _ in range(4)],500)
        self.assertEqual((len(m['vertices']),len(m['faces']),m['edge_count']),(41,64,104))
        self.assertTrue(all(F(*map(int,v[2]))==10 for v in m['vertices']))
    def test_affine(self):
        m=mesh([[300*c-400*r for c in range(4)] for r in range(6)],500)
        for v in m['vertices']:
            x,y,z=map(lambda a:F(*map(int,a)),v)
            self.assertEqual(z,F(3,5)*(x-250)+F(4,5)*(y+250))
    def test_jagged_integral(self):
        z=[[-4,5],[7,-3]]; m=mesh(z,10)
        self.assertEqual(m['cell_integral_mm3'],[[str(v*100),'1'] for row in z for v in row])
        self.assertEqual(m['integral_mm3'],'500'); self.assertGreaterEqual(F(*map(int,m['overshoot_mm'])),0)
        self.assertEqual(m['boundary_edges'],8); verify_export(m)
    def test_snapshot(self):
        s=rt.genesis('natural'); h=digest(s); m=snapshot(s,rt.identity('natural'),h)
        self.assertEqual((len(m['faces']),m['source_hash'],digest(s)),(400,h,h)); verify_export(m)
        with self.assertRaises(Rejected): snapshot(s,rt.identity('natural'),'0'*64)
    def test_bad_input(self):
        for z,side in (([[1,2],[3]],1),([[1,2],[3,4]],0),([[1,2],[3,True]],1)):
            with self.assertRaises(Rejected): mesh(z,side)

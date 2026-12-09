import unittest
from fractions import Fraction as F
from src import terrain_diagnostic as t, m0_v19 as rt
from src.m0 import digest, Rejected

class Terrain(unittest.TestCase):
    def test_flat(self):
        v=t.analyze([[10]*4 for _ in range(4)],500);self.assertEqual(v['bins'],[16,0,0,0,0,0]);self.assertEqual(v['max_lod_abs_error_mm'],['0','1'])
    def test_plane(self):
        z=[[300*c-400*r for c in range(4)] for r in range(6)];v=t.analyze(z,500)
        for cell in v['cells']:
            self.assertEqual(cell['gradient_col'],['3','5']);self.assertEqual(cell['gradient_row'],['-4','5']);self.assertEqual(cell['slope_squared'],['1','1'])
        self.assertEqual(v['bins'],[0,0,0,24,0,0])
    def test_transpose_reflection(self):
        z=[[r*r+c*3 for c in range(4)] for r in range(6)];a=t.analyze(z,5);b=t.analyze([list(x) for x in zip(*z)],5);c=t.analyze([x[::-1] for x in z],5)
        self.assertEqual(a['bins'],b['bins']);self.assertEqual(a['bins'],c['bins']);self.assertEqual(a['max_lod_abs_error_mm'],b['max_lod_abs_error_mm'])
    def test_lod(self):
        v=t.analyze([[0,1],[2,4]],10);self.assertEqual(v['blocks'][0]['mean_mm'],['7','4']);self.assertEqual(v['elevation_area_integral_mm3'],'700');self.assertEqual(v['max_lod_abs_error_mm'],['9','4'])
    def test_invalid(self):
        for z,s in [([[1,2],[3]],1),([[1,2],[3,4]],0),([[1,2],[3,True]],1),([[1]*3]*2,1),([[1]*2]*66,1)]:
            with self.assertRaises(Rejected):t.analyze(z,s)
    def test_genesis_read_only(self):
        s=rt.genesis('natural');h=digest(s);v=t.project(s,rt.identity('natural'),h,s,h);self.assertEqual(v['change']['unchanged'],100);self.assertEqual(v['area_mm2'],25000000);self.assertEqual(digest(s),h);self.assertEqual(len(v['blocks']),25)
    def test_hash_rejection(self):
        s=rt.genesis('natural');h=digest(s)
        with self.assertRaises(Rejected):t.project(s,rt.identity('natural'),'0'*64)
        with self.assertRaises(Rejected):t.project(s,rt.identity('natural'),h,baseline_hash=h)

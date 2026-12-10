import unittest
from fractions import Fraction as F
from src.m0 import digest
from src.terrain_mesh_candidate import mesh
from src.terrain_block_lod_candidate import prepare,select,emit,overlay

def evidence(m):
    return dict(source=digest(m),cells={o:dict(dry=True,protected=False,material='test') for o in m['owners']})
class Block(unittest.TestCase):
    def test_affine(self):
        m=mesh([[r*30+c*50 for c in range(4)] for r in range(4)],1000);p=prepare(m,evidence(m));a=emit(m,p,select(p,1000));self.assertEqual(len(a['faces']),24);self.assertEqual(a['max_error_mm'],['0','1']);self.assertEqual(a['owner_integral_residual_mm3'],{});self.assertTrue(any(len(q)>1 for q in a['face_owner_areas']))
    def test_protection(self):
        m=mesh([[0]*4 for _ in range(4)],1000);e=evidence(m);e['cells']['r0c0']['protected']=True;e['cells']['r0c2']['dry']=False;e['cells']['r2c0']['material']='other';del e['cells']['r2c2'];p=prepare(m,e);self.assertEqual(len(emit(m,p,select(p,1000,approximate=True))['faces']),64)
    def test_approx_and_near(self):
        m=mesh([[10*((r+c)%2) for c in range(4)] for r in range(4)],1000);p=prepare(m,evidence(m));a=emit(m,p,select(p,1000,approximate=True));self.assertLess(len(a['faces']),64);self.assertTrue(a['owner_integral_residual_mm3']);self.assertEqual(len(emit(m,p,select(p,1,approximate=True))['faces']),64)
    def test_stale(self):
        m=mesh([[0]*2 for _ in range(2)],1000);e=evidence(m);e['source']='bad';self.assertRaises(Exception,prepare,m,e)
    def test_overlay(self):
        v=((F(0),F(0),F(0)),(F(2),F(0),F(0)),(F(0),F(2),F(0)),(F(0),F(0),F(3)),(F(2),F(0),F(3)),(F(0),F(2),F(3)));a,d,e,mp=overlay(v,[('a',(0,1,2))],[(3,4,5)]);self.assertEqual((a['a'],d['a'],e),(2,6,3))
    def test_tamper_choice(self):
        m=mesh([[0]*2 for _ in range(2)],1000);p=prepare(m,evidence(m));q=select(p,1000);self.assertRaises(Exception,emit,m,p,[dict(q[0])]);m['side_mm']=999;self.assertRaises(Exception,emit,m,p,q)

import unittest,copy,json
from pathlib import Path
from src.terrain_refine_candidate import refine,vertices,sharp
from src.terrain_mesh_candidate import mesh
from tools.experiment_m0r66_refine import fixture,rms,trial

class LocalRefine(unittest.TestCase):
    def test_unknown_protected_budget(self):
        b=fixture(-240,-120); hits,_=sharp(b); self.assertTrue(hits)
        self.assertIs(refine(b,smooth=True)[0],b)
        self.assertIs(refine(b,hits,hits,smooth=True)[0],b)
        self.assertIs(refine(b,hits,budget=0,smooth=True)[0],b)
        c,sel=refine(b,hits,budget=1,smooth=True)
        self.assertEqual(len(sel),1); self.assertEqual(len(c['faces']),len(b['faces'])+8)
    def test_integrals_and_protected(self):
        b=fixture(360,120); old=copy.deepcopy(b); protected='r2c2'; c,sel=refine(b,('r1c1','r1c2','r2c1',protected),(protected,),smooth=True)
        self.assertEqual(b,old); self.assertEqual(len(sel),3)
        for k in ('cell_area_mm2','cell_integral_mm3','integral_mm3','boundary_edges'): self.assertEqual(c[k],b[k])
        vb,vc=vertices(b),vertices(c); self.assertEqual(vb[:25],vc[:25])
        for f,o in zip(b['faces'],b['owners']):
            if o not in sel: self.assertTrue(all(vb[i]==vc[i] for i in f))
        self.assertEqual(len(c['vertices'])-len(b['vertices']),12)
    def test_negative_control(self):
        b=fixture(-240,-120); c,sel=refine(b,('r1c1','r1c2','r2c1'))
        self.assertEqual(rms(b,sel,-240,-120),rms(c,sel,-240,-120))
        self.assertLessEqual(max(abs(sharp(b)[1][k]-sharp(c)[1][k]) for k in sel),1e-6)
        self.assertIs(refine(mesh([[0]*4 for _ in range(4)],1000),('r1c1',))[0]['display_only'],True)
    def test_rollback(self):
        for a,b in ((-240,-120),(360,120)):
            for fit in (False,True):
                row=trial(a,b,fit); self.assertEqual(row['screen'],'ROLLBACK'); self.assertEqual(row['applied_faces'],64)

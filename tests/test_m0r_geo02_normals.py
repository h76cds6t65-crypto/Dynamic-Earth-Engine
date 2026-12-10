import unittest
from math import sqrt
from src.terrain_mesh_candidate import mesh
from src.terrain_normals_candidate import limit,normals
from tools.experiment_m0r65_geo02 import experiment

class Normals(unittest.TestCase):
    def test_flat_and_affine(self):
        for gx,gy in ((0,0),(300,-400)):
            m=mesh([[gx*c+gy*r for c in range(4)] for r in range(4)],500)
            self.assertEqual(limit(m),(m,'AFFINE_UNCHANGED'))
            n,_=normals(m); ref=(-gx/500,gy/500,1.); d=sqrt(sum(x*x for x in ref))
            self.assertLessEqual(max(abs(x-y/d) for v in n for x,y in zip(v,ref)),1e-12)
    def test_constrained_screen(self):
        r=experiment(True); self.assertEqual(r['screen'],'PASS_BOUNDED')
        for v in r['cases']:
            self.assertTrue(v['geometry_exact'] and v['slope_gate'])
            self.assertLessEqual(v['candidate_overshoot_mm'],v['base_overshoot_mm']/2+.002)
    def test_first_failure_retained(self):
        import json
        from pathlib import Path
        self.assertEqual(json.loads(Path('evidence/M0R65-first.json').read_text())['screen'],'NOT_ADOPTED')

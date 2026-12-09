import unittest
from src.swe_topography_candidate import face, run
from src.swe_reference_candidate import flux

BED=(-.25,0.,.125,.5,.75,.25,-.125,0.)

def lake(eta):
    return run(BED,tuple(max(0.,eta-z) for z in BED),(0.,)*8,.25,10.)

class Topography(unittest.TestCase):
    def ledger(self,r):
        self.assertGreaterEqual(r.min_h,0.)
        self.assertLessEqual(abs(r.volume_residual),1e-12)
        self.assertLessEqual(abs(r.momentum_residual),1e-12)
    def equilibrium(self,r):
        self.ledger(r)
        self.assertLessEqual(r.max_depth_change,1e-12)
        self.assertLessEqual(r.max_abs_q,1e-12)
    def test_wet_lake(self): self.equilibrium(lake(1.))
    def test_dry_barrier(self):
        r=lake(.5); self.equilibrium(r); self.assertEqual(r.h[3:5],(0.,0.))
    def test_all_dry(self): self.equilibrium(lake(-.5))
    def test_dynamic_smoke(self):
        r=run((0.,0.,.125,.125),(1.,1.,0.,0.),(0.,)*4,.25,.2)
        self.ledger(r); self.assertGreater(r.h[2],0.); self.assertNotEqual(r.bed_impulse,0.)
    def test_flat_face_reuse(self):
        for l,r in (((.1,.02),(.2,-.03)),((1.,0.),(0.,0.))):
            m,p=flux(l,r,9.81); self.assertEqual(face(l,r,.125,.125,9.81),(m,p,p))
    def test_invalid(self):
        for b,h,q in (((0.,),(1.,),(0.,)),((0.,0.),(-1.,1.),(0.,0.)),((0.,0.),(0.,1.),(1.,0.)),((0.,float('nan')),(1.,1.),(0.,0.))):
            with self.assertRaises(ValueError): run(b,h,q,.25,1.)
    def test_replay(self): self.assertEqual(lake(.5),lake(.5))

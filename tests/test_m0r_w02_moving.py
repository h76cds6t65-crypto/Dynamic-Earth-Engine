import unittest
from math import fsum
from src.swe_topography_candidate import run
from tools.experiment_m0r52_moving import fixture, experiment, G,L,T

class Moving(unittest.TestCase):
    def test_uniform_periodic(self):
        r=run((0.,)*4,(1.,)*4,(.4,)*4,.25,1.,boundary_kind='periodic')
        self.assertEqual((r.h,r.q),((1.,)*4,(.4,)*4))
        self.assertEqual((r.boundary_impulse,r.bed_impulse,r.volume_residual,r.momentum_residual),(0.,)*4)
    def test_seam_and_ledger(self):
        z,h,q=fixture('subcritical',50)
        a=run(z,h,q,L/50,T,boundary_kind='periodic')
        rotate=lambda v:v[1:]+v[:1]
        b=run(rotate(z),rotate(h),rotate(q),L/50,T,boundary_kind='periodic')
        self.assertEqual(rotate(a.h),b.h)
        self.assertEqual(rotate(a.q),b.q)
        self.assertEqual(a.boundary_impulse,0.)
        self.assertLessEqual(abs(a.momentum_residual),1e-10)
    def test_bad_boundary(self):
        with self.assertRaises(ValueError): run((0.,)*2,(1.,)*2,(0.,)*2,1.,1.,boundary_kind='open')
    def test_preregistered_screen(self):
        r=experiment(); self.assertEqual(r['screen'],'PASS_BOUNDED')
        self.assertEqual(r,experiment())
        self.assertLess(r['cases']['subcritical'][0]['froude_range'][1],1.)
        self.assertGreater(r['cases']['supercritical'][0]['froude_range'][0],1.)

import unittest
from fractions import Fraction as F
from src.dynamic_manning import step,run,common_depth,mean_abs
from src.uniform_flow_reference import mass_ng
from tools.experiment_m0r34 import render

class DynamicManningTests(unittest.TestCase):
    def test_lake_rest(self):
        m=(10**14,5*10**13,2*10**14)
        a,r=step((F(1,10),F(15,100),0),m,1,1,F(3,200),F(1,256))
        self.assertEqual(a,m);self.assertEqual(r['face_mass_ng'],(0,0))
    def test_dry_sill(self):
        m=(10**14,0);a,r=step((0,F(1,5)),m,1,1,F(3,200),F(1,256))
        self.assertEqual(a,m);self.assertEqual(r['face_mass_ng'],(0,))
    def test_reverse_and_exact_balance(self):
        m=[10**14,2*10**14];a,r=step((0,0),m,1,1,F(3,200),F(1,256))
        self.assertLess(r['face_mass_ng'][0],0);self.assertEqual(sum(a),sum(m));self.assertEqual(m,[10**14,2*10**14]);self.assertEqual(r['residual_ng'],0)
    def test_reject_overdraw(self):
        m=[10**14,0,0]
        with self.assertRaises(ArithmeticError):step((0,0,0),m,1,1,F(3,200),100)
        self.assertEqual(m,[10**14,0,0])
    def test_boundary_uniform(self):
        for dx in (F(1),F(1,2),F(1,4)):
            r=run(dx,F(1,512),F(1,64),False)
            q=mass_ng(1,F(4,25),F(1,2000),F(3,200),F(1,512))
            self.assertEqual(r['initial_ng'],r['final_ng']);self.assertEqual(r['in_ng'],q*r['steps']);self.assertEqual(r['in_ng'],r['out_ng'])
    def test_replay_and_render(self):
        r=run(F(1,2),F(1,1024),F(1,64));self.assertEqual(r,run(F(1,2),F(1,1024),F(1,64)))
        self.assertEqual(r['residual_ng'],0);self.assertEqual(mean_abs(common_depth(r),common_depth(r)),0)
        self.assertEqual(render(r),render(r));self.assertIn('Non-authoritative',render(r))
    def test_invalid(self):
        for m in ((-1,0),(True,0),(1.5,0)):
            with self.assertRaises(ValueError):step((0,0),m,1,1,F(3,200),1)
        with self.assertRaises(ValueError):step((0,0),(0,0),1,1,F(3,200),1,((0,-1),(0,0)))

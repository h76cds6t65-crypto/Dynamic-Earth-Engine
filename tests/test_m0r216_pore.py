import unittest
from src.m0 import Rejected
from src.pore_water_candidate import exchange_capacity
from src.weathering_candidate import GEOMETRY
from tools.experiment_m0r216_pore import fixtures, run, check, exhaustive

class Pore(unittest.TestCase):
    def test_independent(self):
        for f in fixtures():
            r=run(f,False); check(f,r); self.assertEqual(r,run(f,True))
    def test_exhaustive(self):
        self.assertEqual(exhaustive(),1372)
    def test_no_same_step_funding(self):
        a=dict.fromkeys(GEOMETRY,5); b=dict(zip(GEOMETRY,(0,5,5))); w=dict(zip(GEOMETRY,(5,0,0))); q=dict(zip(GEOMETRY,(0,5,0)))
        with self.assertRaises(Rejected): exchange_capacity(a,b,w,0,q)
        r=exchange_capacity(a,b,w,0,dict.fromkeys(GEOMETRY,0)); self.assertEqual(r['pool_after_ng'],5)
    def test_rejections(self):
        a=dict.fromkeys(GEOMETRY,1); z=dict.fromkeys(GEOMETRY,0)
        for w,p,q in [(dict.fromkeys(GEOMETRY,2),0,z),(z,-1,z),(z,0,a),(dict.fromkeys(GEOMETRY,True),0,z),({'rock':0},0,z)]:
            with self.assertRaises(Rejected): exchange_capacity(a,a,w,p,q)

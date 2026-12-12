import unittest
from src.mixed_hydrostatic_candidate import run,rates,advance
from src.mixed_exchange_candidate import geometry
from tools.experiment_m0r128_mixed_terrain import rest,dynamic,fixture,science
class MixedTerrain(unittest.TestCase):
    def test_rest_all(self):self.assertEqual(len(science()['rest']),12)
    def test_original(self):
        for mask in (set(),{(0,0),(1,1)}):self.assertLessEqual(rest(2,2,mask,'original',.01)['q_drift'],1e-12)
    def test_flat_equivalence(self):dynamic(4,5,{(0,0),(1,1)},'flat')
    def test_nonflat_ledger(self):dynamic(4,5,{(0,0),(1,1)},'stair')
    def test_bad_bed(self):
        u,z,_=fixture(2,2,set(),'original');m=geometry(2,2,500,set())
        for b in (z[:-1],(float('nan'),)+z[1:]):
            with self.assertRaises(ValueError):rates(m,u,b,9.81)
    def test_unsafe_step(self):
        u,z,_=fixture(2,2,set(),'original');m=geometry(2,2,500,set());r,f=rates(m,u,z,9.81)
        with self.assertRaises(ValueError):advance(m,u,1/r,r,f)
    def test_cache_equality(self):
        mask={(0,0),(1,1)};u,z,_=fixture(2,2,mask,'original');args=(2,2,500,mask,u,z,.1);self.assertEqual(run(*args),run(*args,cached=False))

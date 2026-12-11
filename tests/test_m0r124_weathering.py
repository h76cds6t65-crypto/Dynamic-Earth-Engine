import unittest,random
from tools.experiment_m0r124_weathering import fixture,oracle,explicit,science
from src.weathering_candidate import step
class Weathering(unittest.TestCase):
    def test_seeded(self):self.assertEqual(len(science()['cases']),200)
    def test_explicit(self):self.assertEqual(len(explicit()),5)
    def test_duplicate(self):
        a=list(fixture(random.Random(1)));a[2]+=a[2][:1]
        with self.assertRaises(ValueError):step(*a)
    def test_overdraw(self):
        a=list(fixture(random.Random(2)));a[2]=[('a','fragment','mineral',a[0]['rock','mineral']+1)]
        with self.assertRaises(ValueError):step(*a)
    def test_geometry(self):
        a=list(fixture(random.Random(3)));a[1]['rock']=(1,1,10**6)
        with self.assertRaises(ValueError):step(*a)
    def test_no_same_window_and_invalid_route(self):
        a=list(fixture(random.Random(4)));a[0]['soil','mineral']=0;a[2]=[('a','fragment','mineral',1),('b','erode','mineral',1)]
        with self.assertRaises(ValueError):step(*a)
        a[2]=[('a','fragment','carbon',0)]
        with self.assertRaises(ValueError):step(*a)

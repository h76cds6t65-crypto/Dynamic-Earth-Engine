import random,unittest
from copy import deepcopy
from src.ecology_resource_candidate import step
from tools.experiment_m0r126_ecology import fixture,science,explicit
class EcologyResources(unittest.TestCase):
    def test_science(self):self.assertEqual(len(science()['cases']),200)
    def test_explicit(self):self.assertEqual(len(explicit()),4)
    def test_no_mutation_and_order(self):
        a=fixture(random.Random(1));b=deepcopy(a);v=step(*a);self.assertEqual(a,b);self.assertEqual(v,step(dict(reversed(list(a[0].items()))),dict(reversed(list(a[1].items()))),list(reversed(a[2])),*a[3:]))
    def test_bad_migrations(self):
        a=list(fixture(random.Random(2)));a[2]=[('x','h0','h1',0),('x','h1','h0',0)]
        with self.assertRaises(ValueError):step(*a)
        a[2]=[('x','h0','h0',0)]
        with self.assertRaises(ValueError):step(*a)
    def test_combined_overdraw(self):
        a=list(fixture(random.Random(3)));a[1]['h0']['death_packets']=a[0]['h0']['live_packets'];a[2]=[('x','h0','h1',1)]
        with self.assertRaises(ValueError):step(*a)
    def test_no_same_window_detritus(self):
        a=list(fixture(random.Random(4)));a[0]['h0']['detritus_packets']=0;a[1]['h0']['release_packets']=1
        with self.assertRaises(ValueError):step(*a)
    def test_bad_schema_and_time(self):
        a=list(fixture(random.Random(5)));a[4]=True
        with self.assertRaises(ValueError):step(*a)
        a[4]=0;a[6]=a[5]
        with self.assertRaises(ValueError):step(*a)
        a[6]=10;a[0]['h0']['carbon_ng']=-1
        with self.assertRaises(ValueError):step(*a)
    def test_capacity_not_migration_gate(self):
        a=list(fixture(random.Random(6)));a[1]['h0']['capacity_packets']=0;v=step(*a);self.assertEqual(v['local']['h0']['growth_packets'],0)

import unittest,random
from copy import deepcopy
from src.m0 import digest
from src.facility_lifecycle_candidate import project
from tools.experiment_m0r127_lifecycle import fixture,science,explicit,event
class Lifecycle(unittest.TestCase):
    def test_science(self):
        v=science();self.assertEqual((len(v['cases']),len(v['historical'])),(200,11))
    def test_explicit(self):self.assertEqual(len(explicit()),4)
    def test_no_mutation(self):
        d=fixture(random.Random(1));p=digest(d);v=project(d,p);self.assertEqual(digest(d),p);v['assets']['a0']['registry']['owner']='changed';self.assertEqual(digest(d),p)
    def test_duplicates(self):
        d=fixture(random.Random(2));d['observations'].append(deepcopy(d['observations'][0]));
        with self.assertRaises(ValueError):project(d,digest(d))
    def test_foreign(self):
        d=fixture(random.Random(3));d['observations'][0]['world']='foreign'
        with self.assertRaises(ValueError):project(d,digest(d))
    def test_retired_cannot_reopen(self):
        d=fixture(random.Random(4));d['observations']=[event(0,'a0',1,0,d['world'],'RETIRED'),event(1,'a0',2,0,d['world'],'OPERATIONAL')]
        with self.assertRaises(ValueError):project(d,digest(d))
    def test_duplicate_position(self):
        d=fixture(random.Random(5));e=d['observations'][0].copy();e['id']='new';d['observations'].append(e)
        with self.assertRaises(ValueError):project(d,digest(d))
    def test_bad_pin(self):
        d=fixture(random.Random(6));p=digest(d);d['asof'][0]+=1
        with self.assertRaises(ValueError):project(d,p)
    def test_exposure_binding(self):
        d=fixture(random.Random(7));d['exposure']['rows']=[['c0',0,1,0,0,'foreign']]
        with self.assertRaises(ValueError):project(d,digest(d))
    def test_no_physical_removal(self):
        d=fixture(random.Random(8));d['observations'][0]['presence']='REMOVED'
        with self.assertRaises(ValueError):project(d,digest(d))

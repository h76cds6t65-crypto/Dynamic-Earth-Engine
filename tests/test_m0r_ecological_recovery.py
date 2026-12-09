import unittest
from dataclasses import replace
from src.land_cover_candidate import Cell, World, totals
from src.ecological_recovery_candidate import Cohort, Recovery, Parameters, initialize, advance, land_change, dry_total
from tools.experiment_m0r42_recovery import run

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.s=initialize(World((Cell('a',100,20,40,40,200000),Cell('b',100,0,100,0,0)),work_left=40))
    def step(self,s=None,budget=20000,seed=True,p=Parameters()):
        return advance(self.s if s is None else s,{'a':budget,'b':0},frozenset({'a'} if seed else ()),p)
    def test_exact_fixture(self):
        r=run();self.assertEqual(r,run());self.assertEqual(r['actual_milestones'],[(3,'A'),(6,'A'),(8,'B')]);self.assertEqual(r['original_milestone_screen'],'FAIL');self.assertEqual(r['external_total_g'],6000000)
        for row in r['steps']:
            for k in ('area_residual_m2','dry_residual_g','work_residual'):self.assertEqual(row['receipt'][k],0)
    def test_no_seed_then_establishment(self):
        s,r=self.step(seed=False);self.assertEqual(s.cohorts[0].dry_g,0);self.assertEqual(r['unused_budget_g']['a'],20000)
        s,r=self.step(s);self.assertEqual(s.cohorts[0].established_periods,1);self.assertEqual(s.cohorts[0].dry_g,20000)
        s,r=self.step(s,seed=False);self.assertEqual(s.cohorts[0].dry_g,40000)
    def test_age_gate_independent_of_density(self):
        p=Parameters(10000,100,3)
        s,r=self.step(p=p);self.assertEqual(s.cohorts[0].dry_g,4000);self.assertEqual(r['graduated'],{})
        s,r=self.step(s,p=p,budget=0);self.assertEqual(r['graduated'],{})
        s,r=self.step(s,p=p,budget=0);self.assertEqual(r['graduated'],{'a':[40,4000]});self.assertEqual(dry_total(s),204000)
    def test_density_gate_independent_of_age(self):
        s=self.s
        for _ in range(5):s,r=self.step(s,budget=1)
        self.assertEqual(s.cohorts[0].established_periods,5);self.assertEqual(s.cohorts[0].dry_g,5);self.assertEqual(r['graduated'],{})
    def test_abandonment_new_cohort_and_budget_priority(self):
        s,_=self.step();s,r=land_change(s,'a','abandon',10);self.assertEqual(len(s.cohorts),2);self.assertEqual(s.cohorts[1].established_periods,0);self.assertEqual(s.land.work_left,30)
        s,r=self.step(s);self.assertEqual(s.cohorts[1].dry_g,0);self.assertEqual(r['external_realized_g']['a'],20000)
        self.assertEqual(self.s.land.cells[0].crop_m2,40)
    def test_clear_existing_forest_conserves_young_stock(self):
        s,_=self.step();t,r=land_change(s,'a','clear',10);self.assertEqual(dry_total(t),dry_total(s));self.assertEqual(t.cohorts,s.cohorts);self.assertEqual(t.land.wood_g,60000);self.assertEqual(t.land.slash_g,40000)
    def test_reject_invalid_source_seed_registry(self):
        for b,se in [({'a':1},frozenset()),({'a':-1,'b':0},frozenset()),({'a':True,'b':0},frozenset()),({'a':1,'b':0},frozenset({'c'}))]:
            with self.assertRaises(ValueError):advance(self.s,b,se)
        self.assertEqual(dry_total(self.s),200000)
    def test_reject_invalid_cohorts(self):
        for c in [(Cohort('a',0,39),),(Cohort('a',0,20),Cohort('a',0,20)),(Cohort('a',1,40),),(Cohort('a',0,40,1,1),),(Cohort('b',0,40),)]:
            with self.assertRaises(ValueError):Recovery(self.s.land,c)
        with self.assertRaises(ValueError):Cohort('a',0,40,1,0)
    def test_zero_budget_reuse(self):
        s,r=self.step(budget=0);self.assertEqual(s.cohorts,self.s.cohorts);self.assertIs(s.land.cells[0],self.s.land.cells[0]);self.assertEqual(r['external_realized_g'],{'a':0,'b':0})
    def test_invalid_parameters(self):
        for args in [(0,1,1),(1,0,1),(1,1,0),(True,1,1)]:
            with self.assertRaises(ValueError):Parameters(*args)

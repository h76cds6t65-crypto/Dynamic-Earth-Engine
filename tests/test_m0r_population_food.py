import unittest
from dataclasses import replace
from src.population_food_candidate import Event, allocate, season
from tools.experiment_m0r41_food import fixture

EVENTS = (Event('birth','A',2), Event('mature','A',1), Event('migrate','A',2,'adult','B'), Event('death','B',1))
CEILINGS = {'A':1000000,'B':500000}

class PopulationFood(unittest.TestCase):
    def test_fixture(self):
        old=fixture(); new,r=season(old,EVENTS,CEILINGS)
        self.assertEqual([(v.population,v.adults) for v in new],[(10,3),(13,7)])
        self.assertEqual([x['external_harvest_g'] for x in r],[1000000,500000])
        self.assertEqual([x['grain_consumed_g'] for x in r],[1000000,600000])
        self.assertEqual([x['shortage_g'] for x in r],[0,700000])
        self.assertEqual([x['work_supply'] for x in r],[6000,14000])
        self.assertEqual(old,fixture())
        for x in r:
            for k in ('population_residual','adult_residual','allocation_residual_g','grain_residual_g','work_residual','area_residual_m2','forest_dry_residual_g','demand_residual_g'):
                self.assertEqual(x[k],0)
            self.assertEqual(x['adult_shortage_g']+x['dependent_shortage_g'],x['shortage_g'])
    def test_enumerated_reference(self):
        for n in range(13):
            for a in range(n+1):
                for g in range(3*n+1):
                    portions=[0]*n
                    for i in range(g): portions[i%n]+=1
                    self.assertEqual(allocate(a,n-a,g),(sum(portions[:a]),sum(portions[a:])))
    def test_invalid_atomic(self):
        old=fixture()
        for e in (Event('death','A',11),Event('migrate','A',1,'adult','A'),Event('migrate','A',1,'adult','C'),Event('birth','C',1)):
            with self.assertRaises(ValueError): season(old,EVENTS+(e,),CEILINGS)
            self.assertEqual(old,fixture())
        with self.assertRaises(ValueError): season(old,EVENTS,{'A':1,'B':-1})
        with self.assertRaises(ValueError): season(old,EVENTS*33,CEILINGS)
    def test_zero_and_replay(self):
        old=fixture(); a=replace(old[0],population=0,adults=0,grain_g=0)
        new,r=season((a,old[1]),(),CEILINGS)
        self.assertEqual((r[0]['grain_consumed_g'],r[0]['work_supply']), (0,0))
        self.assertEqual(season(old,EVENTS,CEILINGS),season(old,EVENTS,CEILINGS))
        self.assertEqual(season(old,(),CEILINGS)[0][0].population,old[0].population)
    def test_adult_death_dependent_migration(self):
        old=fixture(); new,r=season(old,(Event('death','A',1,'adult'),Event('migrate','B',2,'dependent','A')),CEILINGS)
        self.assertEqual([(v.population,v.adults) for v in new],[(11,3),(10,5)])
        self.assertEqual(sum(v.population for v in new),sum(v.population for v in old)-1)
    def test_input_validation(self):
        for args in [('birth','A',True),('birth','A',1,'adult'),('migrate','A',1),('death','A',0)]:
            with self.assertRaises(ValueError): Event(*args)
        for args in [(0,0,1),(1,0,-1),(True,1,1)]:
            with self.assertRaises(ValueError): allocate(*args)

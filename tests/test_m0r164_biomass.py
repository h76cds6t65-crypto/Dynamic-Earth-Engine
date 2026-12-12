import copy,unittest
from src.m0 import Rejected,digest
from src.natural import NS
from src.staged_biomass_candidate import step
from src.aquifer_river_interface import step as water_step
from tools.experiment_m0r163_aquifer_river import OPEN,forcing as water_forcing
from tools.experiment_m0r164_biomass import fixture,forcing,science
class StagedBiomass(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],206)
    def test_growth_and_event(self):
        s,df=fixture();f=forcing(OPEN,s,df);a=step(OPEN,s,f);l=a['state']['state']['land'];self.assertTrue(a['ponding_event_terminated']);self.assertIsNone(l['column']['event']);self.assertEqual(l['column']['cumulative'],a['water_receipt']['state']['state']['land']['column']['cumulative']);self.assertEqual(l['version'],8)
    def test_no_same_stage_credit(self):
        s,df=fixture();a=step(OPEN,s,forcing(OPEN,s,df));self.assertFalse(any(a['biomass_stages'][0]['receipt']['allocation'].values()));self.assertTrue(any(a['biomass_stages'][1]['receipt']['allocation'].values()))
    def test_guard_reentry(self):
        s,df=fixture();f=forcing(OPEN,s,df);f['growth']={k:dict(request=0,capacity=10) for k in f['growth']};a=step(OPEN,s,f);self.assertTrue(a['m160_land_np_reentry_blocked']);out=a['state'];g=water_forcing(OPEN,out,df)
        with self.assertRaisesRegex(Rejected,'unsupported nutrient transport'):water_step(OPEN,out,g)
    def test_stale_time_basis(self):
        s,df=fixture();f=forcing(OPEN,s,df)
        for k,v in [('pin','stale'),('basis','unknown'),('release_end',f['water']['end']),('end',f['release_end']),('end',f['release_end']+10**12+1)]:
            with self.subTest(k=k),self.assertRaises(Rejected):step(OPEN,s,dict(f,**{k:v}))
    def test_unsupported_heat_nutrients_duplicate(self):
        for kind in ('heat','np','duplicate'):
            s,df=fixture();l=s['state']['land']
            if kind=='heat':l['land']['heat']=1.
            elif kind=='np':l['biomass']['nutrient']['N']['soil']=[1,0]
            else:l['biomass']['plant_water']=100
            with self.subTest(kind=kind),self.assertRaises(Rejected):step(OPEN,s,forcing(OPEN,s,df))
    def test_isolation(self):
        s,df=fixture();f=forcing(OPEN,s,df);p=digest(s);a=step(OPEN,s,f);self.assertEqual(a,step(OPEN,s,f,indexed=True));a['state']['state']['land']['biomass']['cohorts']['a']=999;self.assertNotEqual(a['biomass_stages'][1]['receipt']['state']['cohorts']['a'],999);self.assertEqual(digest(s),p)

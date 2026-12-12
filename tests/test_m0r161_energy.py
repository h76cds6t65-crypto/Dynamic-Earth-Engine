import copy,unittest
from src.m0 import Rejected,digest
from src.natural import NS
from src.local_domain_candidate import packet
from src.radiation_candidate import Column
from src.staged_energy_candidate import step
from src.staged_water_candidate import step as water_step
from tools.experiment_m0r161_energy import C,fixture,forcing,science
from tools.experiment_m0r160_water import C as WC,fixture as wf,forcing as wforcing

class StagedEnergy(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],205)
    def test_binding(self):
        s=fixture();f=forcing(s);o=Column((),0)
        for patch in ({'domain':s['domain'][:-1]+[100]},{'version':True},{'start':1},{'radiation_end':NS//2},{'end':NS},{'pin':'bad'},{'capacity':0},{'incident':float('nan')},{'latent_limit_nj':-1}):
            with self.subTest(patch=patch),self.assertRaises((Rejected,ValueError)):step(C,s,dict(f,**patch),o)
        a=step(C,s,f,o)
        with self.assertRaises(Rejected):step(C,a['state'],f,o)
        other,_=wf()
        with self.assertRaises(Rejected):step(WC,other,forcing(other),o)
    def test_unsupported(self):
        for k in ('tracer','nutrient','heat','negative after dark'):
            s=fixture();o=Column((),0)
            if k=='tracer':s['land']['tracer']=[1,0]
            if k=='nutrient':s['biomass']['nutrient']['N']['surface']=[1,0]
            if k=='heat':s['land']['heat']=1e12
            if k=='negative after dark':s['land']['heat']=0.
            old=copy.deepcopy(s)
            with self.subTest(k=k),self.assertRaises((Rejected,ValueError)):step(C,s,forcing(s,incident=0),o)
            self.assertEqual(s,old)
    def test_one_debit_and_pins(self):
        s=fixture();f=forcing(s,incident=0,limit=1234567);a=step(C,s,f,Column((),0))
        self.assertEqual(a['latent_debit_nj'],1232500);self.assertEqual(a['moisture']['evap_ng'],493)
        self.assertAlmostEqual(a['intermediate']['land']['heat']-a['state']['land']['heat'],.0012325,places=8)
        self.assertEqual(a['end_pin'],digest(a['state']));self.assertEqual(a['mid_pin'],digest(a['intermediate']))
        a['state']['column']['config'][0]=5;self.assertEqual(a['intermediate']['column']['config'][0],10**6);self.assertEqual(s['column']['config'][0],10**6)
    def test_native_water_guard(self):
        s,df=wf();s['water']['surface']=10**9;s['land']['heat']=1.
        with self.assertRaises(Rejected):water_step(WC,s,wforcing(s,df))
    def test_no_new_rain_reuse(self):
        s=fixture();s['water'].update(surface=0,cloud=10**9);a=step(C,s,forcing(s),Column((),0));self.assertGreater(a['moisture']['rain_ng'],0);self.assertEqual(a['latent_debit_nj'],0)

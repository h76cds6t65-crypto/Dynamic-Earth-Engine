import unittest,copy
from src.m0 import Rejected,digest
from src.natural import NS
from src.local_domain_candidate import packet,query
from src.staged_water_candidate import step
from tools.experiment_m0r160_water import C,fixture,forcing,science

class StagedWater(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],211)
    def test_pulse_and_two_versions(self):
        s,df=fixture();f=forcing(s,df,rate=10**9,budget=10**13);old=copy.deepcopy((s,f));a=step(C,s,f);self.assertEqual((s,f),old)
        self.assertEqual(a['stages'][0]['receipt']['evap_ng'],0);self.assertGreater(a['stages'][1]['receipt']['ponded']['accepted_ng'],0)
        self.assertEqual(a['intermediate']['tick'],NS);self.assertEqual(a['state']['tick'],2*NS);self.assertEqual(a['state']['version'],2)
        n=a['state'];p=packet(C,n);q=query(C,n,p,('M151/surface/0','M153/stocks/surface','M156/water/surface','water/surface'))
        self.assertEqual([r[3] for r in q['rows']],[n['water']['surface']]*4);self.assertEqual(q['water_total_ng'],sum(s['water'].values()))
        with self.assertRaises(Rejected):step(C,n,f)
    def test_identity_and_clock(self):
        s,df=fixture();f=forcing(s,df)
        for patch in ({'domain':['wrong']},{'version':True},{'start':1},{'air_end':0},{'end':NS},{'air_end':NS-1},{'pin':'bad'},{'deficit':df+1},{'deficit':None}):
            with self.subTest(patch=patch),self.assertRaises(Rejected):step(C,s,dict(f,**patch))
        bad=copy.deepcopy(s);bad['water']['surface_duplicate']=0
        with self.assertRaises(Rejected):step(C,bad,forcing(bad,df))
    def test_unsupported_budgets(self):
        s,df=fixture();s['water']['surface']=10**9
        for kind in ('tracer','heat','nutrient','darcy','positive rain heat'):
            bad=copy.deepcopy(s)
            if kind=='tracer':bad['land']['tracer']=[1,0]
            if kind=='heat':bad['land']['heat']=1.
            if kind=='nutrient':bad['biomass']['nutrient']['P']['surface']=[1,0]
            if kind=='darcy':bad['column']['config'][7][0]=1
            if kind=='positive rain heat':bad['air'][1]=280.
            old=copy.deepcopy(bad)
            with self.subTest(kind=kind),self.assertRaises(Rejected):step(C,bad,forcing(bad,df))
            self.assertEqual(bad,old)
    def test_positive_heat_no_infiltration_is_separate(self):
        s,df=fixture();s['land']['heat']=10.;s['column']['config'][4]=0;a=step(C,s,forcing(s,df));self.assertEqual(a['state']['land']['heat'],10.);self.assertEqual(a['stages'][1]['receipt']['ponded']['accepted_ng'],0)
    def test_exact_projection_and_pin(self):
        s,df=fixture();f=forcing(s,df);a=step(C,s,f);self.assertEqual(a,step(C,s,f,minimal=True))
        for k,state in zip(('start','mid','end'),(s,a['intermediate'],a['state'])):self.assertEqual(a[k+'_pin'],digest(state))
        a['state']['water']['surface']=0;self.assertEqual(s['water']['surface'],0);self.assertEqual(a['intermediate']['water']['surface'],10**6)
        a['state']['column']['event'][1]=0;self.assertEqual(a['stages'][1]['receipt']['state']['event'][1],10**6)
        a['intermediate']['land']['tracer'][0]=99;self.assertEqual(a['stages'][0]['receipt']['state']['tracer'],[0,0])

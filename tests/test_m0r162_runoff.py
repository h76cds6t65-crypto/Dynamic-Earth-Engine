import copy,unittest
from src.m0 import digest,Rejected
from src.natural import NS
from src.staged_runoff_candidate import Binding,step
from tools.experiment_m0r162_runoff import B,CLOSED,fixture,forcing,science
class StagedRunoff(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],207)
    def test_pulse(self):
        s,df=fixture();f=forcing(B,s,df,100,50);a=step(B,s,f);self.assertEqual(a['state']['river'],{'inlet':50,'mouth':0});self.assertEqual(a['state']['land']['water']['surface'],0);self.assertEqual(a['state']['ocean']['upper']['water_ng'],1050);self.assertEqual(a['state']['land']['version'],5)
        self.assertEqual(a['land_receipt']['state']['water']['surface'],100);self.assertEqual(s['land']['water']['surface'],100)
    def test_donor_and_closed(self):
        s,df=fixture()
        for q,x in [(101,0),(100,51),(0,1)]:
            with self.assertRaises(Rejected):step(B,s,forcing(B,s,df,q,x))
        s,df=fixture(b=CLOSED)
        with self.assertRaises(Rejected):step(CLOSED,s,forcing(CLOSED,s,df,100,1))
        self.assertIsNone(step(CLOSED,s,forcing(CLOSED,s,df,100,0))['terminal_receipt'])
    def test_binding_and_time(self):
        s,df=fixture();f=forcing(B,s,df,100,50)
        for k,v in [('pin','stale'),('binding',{}),('runoff_end',2*NS),('route_end',6*NS),('end',4*NS),('runoff_ng',True)]:
            with self.subTest(k=k),self.assertRaises(Rejected):step(B,s,dict(f,**{k:v}))
        with self.assertRaises(Rejected):step(B,step(B,s,f)['state'],f)
        with self.assertRaises(Rejected):step(Binding(B.land,3*NS,B.boundary),s,f)
    def test_unsupported(self):
        s,df=fixture()
        for kind in ('heat','trace','nutrient','river','unknown','duplicate'):
            z=copy.deepcopy(s)
            if kind=='heat':z['land']['land']['heat']=1.
            if kind=='trace':z['land']['land']['tracer'][0]=1
            if kind=='nutrient':z['land']['biomass']['nutrient']['N']['surface']=[1,0]
            if kind=='river':z['river_known']['heat_nj']=1
            if kind=='unknown':del z['river_known']['nitrate_pmol']
            if kind=='duplicate':z['river']['surface']=0
            with self.subTest(kind=kind),self.assertRaises(Rejected):step(B,z,forcing(B,z,df,100,0))
    def test_replay_and_isolation(self):
        s,df=fixture();f=forcing(B,s,df,100,50);a=step(B,s,f);self.assertEqual(a,step(B,s,f,prepared=True));a['state']['river']['inlet']=0;self.assertEqual(a['terminal_receipt']['network_water_ng']['inlet'],50);self.assertEqual(step(B,s,f)['state']['river']['inlet'],50)

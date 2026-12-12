import copy,unittest
from src.m0 import Rejected
from src.natural import NS
from src.aquifer_river_interface import Contact,step
from tools.experiment_m0r163_aquifer_river import OPEN,SEALED,CLOSED_RIVER,fixture,forcing,science
class AquiferRiver(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],207)
    def test_bidirectional(self):
        s,df=fixture();r=step(OPEN,s,forcing(OPEN,s,df,q=100,x=50,a=100,b=-50));o=r['state']['state'];self.assertEqual([o['land']['water'][k] for k in ('A','B')],[0,250]);self.assertEqual(o['river'],dict(inlet=100,mouth=0));self.assertEqual(o['land']['version'],6)
    def test_finite_and_no_same_stage_reuse(self):
        s,df=fixture()
        for a,b in [(101,0),(100,-1),(-30,-21)]:
            with self.subTest(a=a,b=b),self.assertRaises(Rejected):step(OPEN,s,forcing(OPEN,s,df,q=100 if a<0 else 0,x=50 if a<0 else 0,a=a,b=b))
    def test_capacity_and_closed(self):
        s,df=fixture();s['state']['land']['column']['config'][8]=[110,200]
        with self.assertRaises(Rejected):step(OPEN,s,forcing(OPEN,s,df,q=100,x=50,a=-11))
        s,df=fixture(SEALED)
        with self.assertRaises(Rejected):step(SEALED,s,forcing(SEALED,s,df,a=1))
        s,df=fixture(CLOSED_RIVER);r=step(CLOSED_RIVER,s,forcing(CLOSED_RIVER,s,df,a=1));self.assertIsNone(r['runoff_receipt']['terminal_receipt'])
    def test_binding_time_and_schema(self):
        s,df=fixture();f=forcing(OPEN,s,df,a=1)
        for k,v in [('pin','stale'),('contact',{}),('end',5*NS),('requests',{'A':True,'B':0}),('requests',{'A':0,'groundwater':0})]:
            with self.subTest(k=k),self.assertRaises(Rejected):step(OPEN,s,dict(f,**{k:v}))
        with self.assertRaises(Rejected):step(OPEN,step(OPEN,s,f)['state'],f)
    def test_unsupported_and_isolation(self):
        s,df=fixture();s['state']['land']['land']['heat']=1.
        with self.assertRaises(Rejected):step(OPEN,s,forcing(OPEN,s,df,a=1))
        s,df=fixture();f=forcing(OPEN,s,df,a=1);r=step(OPEN,s,f);self.assertEqual(r,step(OPEN,s,f,indexed=False));r['state']['state']['land']['water']['A']=0;self.assertEqual(r['runoff_receipt']['state']['land']['water']['A'],100);self.assertEqual(s['state']['land']['water']['A'],100)

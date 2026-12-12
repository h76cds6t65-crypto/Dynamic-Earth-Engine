import unittest
from copy import deepcopy
from src.m0 import Rejected,digest
from src.natural import NS
from tools.experiment_m0r183_rain_window import case,verify_credit,fixture,C,packet,genesis,command,carry_step

class RainWindow(unittest.TestCase):
    def test_clock_gap_and_small_stall(self):
        r=case(1,NS,[NS//2]*2)
        self.assertEqual((r['native_rain'],r['carry_rain'],r['native_tick'],r['carry_tick']),(0,1,2*NS,NS))
        self.assertGreater(r['rejected'],0)
    def test_large_discrete_failure(self):
        a=case(1000000,NS,[NS]);b=case(1000000,NS,[NS//2]*2)
        self.assertEqual((a['native_rain'],b['native_rain'],a['carry_rain'],b['carry_rain']),(1000000,750000,1000000,750000))
    def test_credit_and_copy_equivalence(self):
        s,_=fixture();s['land']['cap']=0;s['water']['cloud']=1
        cs=genesis(packet(C,s)['views']['M151']);a=carry_step(cs,command(cs,NS//2));cs=a['state'];b=carry_step(cs,command(cs,NS//2));o=b['state'];old=deepcopy((cs,b,o))
        self.assertEqual(verify_credit(cs,b,o,shallow=True),verify_credit(cs,b,o,shallow=False));self.assertEqual((cs,b,o),old)
        self.assertEqual(b['extra_ng'],1)
        forged=deepcopy(o);forged['native']['parcel'][1]-=1;forged['native']['surface'][0]+=1
        with self.assertRaises(Rejected):verify_credit(cs,dict(b,state=forged,end_pin=digest(forged)),forged)
    def test_dry_and_mixed_duration(self):
        self.assertEqual(case(0,NS,[NS//2]*2,100)['carry_rain'],0)
        r=case(7,4*NS,[NS//8,NS//4,NS//2,NS],soil_dt=NS//4)
        self.assertEqual(r['native_tick']-r['carry_tick'],NS)

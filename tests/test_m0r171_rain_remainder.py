import unittest,json
from copy import deepcopy
from src.m0 import digest,Rejected,MAX,canonical
from src.natural import NS
from src.rain_remainder_candidate import *
from tools.experiment_m0r171_rain_remainder import fixture,run

class RainCarry(unittest.TestCase):
    def test_stall_and_split(self):
        for n in (1,2,4,8,16,32,64):self.assertEqual(run(1,NS,[NS//n]*n)['rain_ng'],1)
    def test_finite_and_dry(self):
        self.assertEqual(run(1,NS,[NS//2,NS])['cancelled_num'],NS//2)
        self.assertEqual(run(0,NS,[NS]*5)['rain_ng'],0)
    def test_checkpoint_and_stale(self):
        s=fixture(1);f=command(s,NS//2);a=step(s,f);o=a['state'];blob=checkpoint(o);self.assertEqual(restore(blob,digest(o)),o)
        with self.assertRaises(Rejected):step(o,f)
        for b,p in ((blob,digest(s)),(blob+' ',digest(o)),(blob.replace('500000000','500000001'),digest(o))):
            with self.assertRaises(Rejected):restore(b,p)
    def test_reject_unsupported(self):
        s=fixture(1);f=command(s,NS//2);old=deepcopy(s)
        for patch in (dict(tau_ns=2*NS),dict(owner='foreign'),dict(support=['foreign','local','column','ns',100]),dict(end=3),dict(version=True),dict(start=1)):
            with self.assertRaises(Rejected):step(s,dict(f,**patch))
        for k,v in [('tracer',[1,0]),('surface',[0,1.]),('cap',1)]:
            n=deepcopy(s);n['native'][k]=v
            with self.assertRaises(Rejected):command(n,NS)
        self.assertEqual(s,old)
    def test_bound(self):
        for args in ((0,1,NS,1),(1,NS+1,NS,0),(1,NS,NS,NS),(True,1,NS,0)):
            with self.assertRaises(Rejected):proposal(*args)
        s=fixture(1,surface=MAX)
        with self.assertRaises(Rejected):step(s,command(s,NS))
    def test_variable_forcing_and_restart(self):
        a=run(7,NS,[NS//8,NS//4,NS//2,NS]*8);self.assertTrue(a['segmented_equal']);self.assertEqual(a['rain_ng'],7)

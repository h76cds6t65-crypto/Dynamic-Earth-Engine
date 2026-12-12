import unittest,random,copy
from src.m0 import Rejected
from src.soil_aquifer_interface import step
from tools.experiment_m0r153_soil_aquifer import fixture,forcing,science

class SoilAquifer(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],207)
    def test_binding_and_event(self):
        s,f=fixture(random.Random(153),True);old=copy.deepcopy((s,f));a=step(s,f);self.assertEqual((s,f),old);n=a['state']
        for bad in (f,forcing(n,(f['deficit']+1)%400001),forcing(n,f['deficit'],1)):
            with self.assertRaises(Rejected):step(n,bad)
        with self.assertRaises(Rejected):step(s,dict(f,pin='bad'))
    def test_capacity_and_start_donor(self):
        s,f=fixture(random.Random(154),False)
        with self.assertRaises(Rejected):step(s,forcing(s,recharge=s['stocks']['soil']+1))
        s['config'][-1][0]=s['stocks']['A'];s['config'][7][0]=0
        with self.assertRaises(Rejected):step(s,forcing(s,recharge=1))
        s['stocks']['A']=0;s['config'][-1][0]=10**15
        with self.assertRaises(Rejected):step(s,forcing(s,recharge=100,pump=1))

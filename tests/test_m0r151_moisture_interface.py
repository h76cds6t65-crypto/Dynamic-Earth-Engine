import copy,unittest
from src.m0 import Rejected
from src.moisture_water_interface import step
from tools.experiment_m0r151_moisture_interface import explicit,science,forcing,N

class MoistureInterface(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['cases'],207)
    def test_pulse(self):
        s,f=explicit();a=step(s,f);self.assertEqual(a['rain_ng'],10*N);self.assertEqual(a['evap_ng'],3*N);self.assertEqual(sum(a['state']['tracer']),sum(s['tracer']))
    def test_binding(self):
        s,f=explicit();old=copy.deepcopy((s,f));a=step(s,f);self.assertEqual((s,f),old)
        for bad in (dict(f,version=1),dict(f,support=['other']),dict(f,support=[*f['support'][:4],100.0]),dict(f,end=123),dict(f,state_pin='bad')):
            with self.assertRaises(Rejected):step(s,bad)
        with self.assertRaises(Rejected):step(a['state'],f)
    def test_sensible_donor(self):
        s,f=explicit();s['surface'][1]=0;f=forcing(s,rate=3*N,budget=3*N*2500)
        with self.assertRaises(Rejected):step(s,f)

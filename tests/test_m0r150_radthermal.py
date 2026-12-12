import unittest
from dataclasses import replace
from src.radiation_candidate import Column
from src.radiation_thermal_candidate import Support,State,Forcing,step
from tools.experiment_m0r150_radthermal import science

class RadThermal(unittest.TestCase):
    def setUp(self):
        self.s=State(Support('w','f','c','seconds',2),0,0,288,1e7);self.f=Forcing(self.s.support,0,0,3600,240)
    def test_science(self):self.assertEqual(science()['windows'],803)
    def test_boundaries(self):
        n,r=step(self.s,self.f,Column((),0));self.assertEqual(n.temperature_k,288);self.assertEqual(r['thermal']['incoming_j_m2'],864000)
        n,r=step(self.s,self.f,Column((),1));self.assertEqual(r['thermal']['incoming_j_m2'],0);self.assertEqual(r['escaped_j_m2'],864000)
        n,r=step(self.s,replace(self.f,incident_w_m2=0),Column((1,),.3));self.assertLess(n.temperature_k,288);self.assertEqual(r['atmosphere_j_m2'],0)
    def test_binding_and_retry(self):
        for k,v in [('world','other'),('frame','other'),('cell','other'),('clock','other'),('area_m2',3)]:
            with self.assertRaises(ValueError):step(self.s,replace(self.f,support=replace(self.s.support,**{k:v})),Column((),0))
        for f in (replace(self.f,version=1),replace(self.f,start_s=1)):
            with self.assertRaises(ValueError):step(self.s,f,Column((),0))
        n,r=step(self.s,self.f,Column((1,),.3))
        with self.assertRaises(ValueError):step(n,self.f,Column((1,),.3))
        self.assertEqual(self.s.tick_s,0)
    def test_partition(self):
        _,r=step(self.s,self.f,Column((1,),.3));self.assertGreater(r['atmosphere_j_m2'],0);self.assertAlmostEqual(r['thermal']['incoming_j_m2'],r['surface_j_m2'],places=8)
        self.assertAlmostEqual(r['open_residual_j'],2*r['open_residual_j_m2'])

import copy,random,unittest
from src.m0 import Rejected,MAX
from src.ocean_layers_candidate import step
from tools.experiment_m0r130_ocean import fixture,science

class OceanLayers(unittest.TestCase):
    def setUp(self):
        self.s={'upper':dict(water_ng=980,salt_ng=20,heat_nj=1000),'lower':dict(water_ng=960,salt_ng=40,heat_nj=3000),'river':dict(water_ng=100,salt_ng=0,heat_nj=200)}
    def test_science(self):self.assertEqual(len(science()),200)
    def test_mixing_and_dilution(self):
        x=step(self.s,0,500,100,0,0,1);self.assertEqual(x['stocks'],{'upper':dict(water_ng=1070,salt_ng=30,heat_nj=2200),'lower':dict(water_ng=970,salt_ng=30,heat_nj=2000),'river':dict(water_ng=0,salt_ng=0,heat_nj=0)})
        self.assertEqual(sum(v['solution_ng'] for v in x['parcels'] if v['source']=='river'),100)
    def test_signed_heat(self):
        x=step(self.s,10,0,0,-100,0,1);self.assertEqual(x['air_nj'],110);self.assertEqual(x['stocks']['upper']['heat_nj'],900)
    def test_reject_competing_donors(self):
        for a in [(1001,0,0),(0,101,0),(1000,0,-1),(0,0,11)]:
            with self.assertRaises(Rejected):step(self.s,10,*a,0,1)
    def test_invalid(self):
        for k,v in [('salt_ng',1),('water_ng',True),('heat_nj',MAX+1)]:
            s=copy.deepcopy(self.s);s['river'][k]=v
            with self.assertRaises(Rejected):step(s,0,0,0,0,0,1)
        with self.assertRaises(Rejected):step(self.s,0,0,0,0,1,1)
    def test_immutable_and_dry_river(self):
        s=copy.deepcopy(self.s);s['river']=dict(water_ng=0,salt_ng=0,heat_nj=0);b=copy.deepcopy(s)
        self.assertEqual(step(s,0,0,0,0,0,1),step(s,0,0,0,0,0,1,integer=True));self.assertEqual(s,b)

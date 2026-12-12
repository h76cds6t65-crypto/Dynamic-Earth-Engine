import math,unittest
from src.atmosphere_column_candidate import column
from tools.experiment_m0r132_atmosphere import science

class Atmosphere(unittest.TestCase):
    def test_science(self):self.assertEqual(len(science()['columns']),202)
    def test_scale_height(self):
        h=287.05*288/9.81;v=column(101325,288,287.05,9.81,[0,h]);self.assertAlmostEqual(v['pressure_pa'][1]/101325,math.exp(-1));self.assertAlmostEqual(sum(v['layer_mass_kg_m2'])+v['remaining_mass_kg_m2'],101325/9.81)
    def test_vacuum(self):
        v=column(0,288,287.05,9.81,[0,1]);self.assertEqual(v['status'],'NO_ATMOSPHERE');self.assertIsNone(v['temperature_k']);self.assertEqual(v['layer_mass_kg_m2'],[0.0])
    def test_invalid(self):
        for a in [(1,0,287,9.81,[0,1]),(1,288,287,0,[0,1]),(True,288,287,9.81,[0,1]),(1,288,287,9.81,[1,2]),(1,288,287,9.81,[0,0]),(1,100,100,30,[0,100000]),(1,288,287,9.81,[0,float('nan')])]:
            with self.assertRaises(ValueError):column(*a)
    def test_thin_layer_and_immutable(self):
        z=[0,1e-10,100];v=column(101325,288,287.05,9.81,z);self.assertGreater(v['layer_mass_kg_m2'][0],0);self.assertEqual(z,[0,1e-10,100]);self.assertEqual(v,column(101325,288,287.05,9.81,z,cached=True))

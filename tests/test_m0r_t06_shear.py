import unittest
from fractions import Fraction as F
from src.mixed_shear_candidate import stress,Material
from tools.experiment_m0r97_shear import experiment,terrain_control
class TestShear(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(stress((F(1,10),F(1,100),0)).erosion,0)
        self.assertEqual(stress((F(1,10),F(1,50),0)).erosion,F(9,5000))
    def test_rotation(self):
        a=stress((1,F(3,10),F(4,10)))
        for x,y in ((F(4,10),-F(3,10)),(-F(3,10),-F(4,10)),(F(1,2),0)):
            self.assertEqual(a,stress((1,x,y)))
    def test_scaling(self):self.assertEqual(stress((1,F(1,2),0)),stress((2,1,0)))
    def test_unsupported(self):
        self.assertEqual(stress((F(1,1000),1,0)).status,'UNSUPPORTED_SHALLOW')
        self.assertEqual(stress((1,4,0)).status,'UNSUPPORTED_SPEED')
        self.assertIsNone(stress((0,0,0)).tau)
        self.assertEqual(stress((F(1,100),F(3,100),0)).status,'SUPPORTED')
    def test_invalid(self):
        for x in ((0,1,0),(-1,0,0),(1.,0,0)):
            with self.assertRaises(ValueError):stress(x)
        with self.assertRaises(ValueError):Material(kd=-1)
    def test_terrain(self):self.assertEqual(len(terrain_control()),2)
    def test_actual(self):self.assertEqual(len(experiment()['cases']),16)

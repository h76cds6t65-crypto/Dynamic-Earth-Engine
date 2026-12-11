import math, unittest
from src.solar_thermal_candidate import daily_mean, absorbed, thermal_step, DAY
from tools.experiment_m0r110_solar import science

class SolarThermal(unittest.TestCase):
    def test_equinox(self):
        self.assertAlmostEqual(daily_mean(0,0,1361),1361/math.pi,places=10)
        self.assertEqual(daily_mean(90,0,1361),0)
        self.assertEqual(daily_mean(-90,0,1361),0)
    def test_poles(self):
        self.assertEqual(daily_mean(90,-23.44,1361),0)
        self.assertAlmostEqual(daily_mean(90,23.44,1361),1361*math.sin(math.radians(23.44)))
        self.assertEqual(absorbed(0,0,1361,1),0)
    def test_equilibrium_and_cooling(self):
        r=thermal_step(288,240,2e7,DAY);self.assertEqual(r['end_k'],288);self.assertEqual(r['residual_j_m2'],0)
        r=thermal_step(288,0,2e7,DAY);self.assertLess(r['end_k'],288);self.assertGreater(r['outgoing_j_m2'],0)
    def test_invalid(self):
        for args in [(91,0,1361),(0,float('nan'),1361),(0,0,-1),(True,0,1361)]:
            with self.assertRaises(ValueError):daily_mean(*args)
        for args in [(219,0,2e7,DAY),(288,0,0,DAY),(288,0,2e7,0),(340,2000,1e6,DAY),(288,0,2e7,1.5)]:
            with self.assertRaises(ValueError):thermal_step(*args)
        with self.assertRaises(ValueError):absorbed(0,0,1361,1.01)
    def test_science(self):
        r=science();self.assertEqual(len(r['solar']),25);self.assertEqual(len(r['thermal']),20);self.assertEqual(len(r['seeded']),100)

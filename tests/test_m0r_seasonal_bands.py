import unittest
from src.seasonal_band_candidate import band_means,trajectory,DAY
from tools.experiment_m0r111_season import science,fixture
class SeasonalBands(unittest.TestCase):
    def test_science(self):
        r=science();self.assertEqual(len(r['trajectory']),12);self.assertEqual(len(r['geometry']),6)
    def test_zero_and_symmetry(self):
        self.assertEqual(band_means(8,64,0,0),(0,)*8)
        for a,b in zip(band_means(8,64,23.44,1361),reversed(band_means(8,64,-23.44,1361))):self.assertAlmostEqual(a,b,places=9)
    def test_windows(self):
        w,t,c=fixture();
        for bad in [[w[0],w[2]],[w[0],w[0]],[(1,DAY+1,0,1361,w[0][-1])],[(0,DAY-1,0,1361,w[0][-1])]]:
            with self.assertRaises(ValueError):trajectory(bad,t,c)
    def test_forcing_and_albedo(self):
        w,t,c=fixture();a,_=trajectory(w,t,c);b,info=trajectory(w,t,c,cached=True);self.assertEqual(a,b);self.assertGreater(info['hits'],0);self.assertEqual(info['maxsize'],4)
        self.assertNotEqual(a[1]['toa_w_m2'],a[3]['toa_w_m2']);self.assertEqual(a[0]['toa_w_m2'],a[9]['toa_w_m2']);self.assertNotEqual(a[0]['albedo'],a[9]['albedo'])
    def test_invalid(self):
        for args in [(0,64,0,1361),(8,0,0,1361),(8,64,91,1361),(8,64,0,float('nan'))]:
            with self.assertRaises(ValueError):band_means(*args)
        w,t,c=fixture()
        with self.assertRaises(ValueError):trajectory(w,t,c[:-1])

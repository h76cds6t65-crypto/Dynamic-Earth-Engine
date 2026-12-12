import tempfile,unittest
from tools.experiment_m0r172_geometry import check,science,fixture
from src.synthetic_geometry_candidate import declare,geometry
from src.m0 import Rejected
class Geometry(unittest.TestCase):
    def test_open(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(check(d,2)['rejected'],10)
    def test_sealed(self):
        with tempfile.TemporaryDirectory() as d:self.assertTrue(check(d,3)['db_unchanged'])
    def test_exact_area(self):
        c,s,df,g=fixture(0);self.assertEqual(geometry(g,100,10**8,[0,0])['soil_bottom_z_nm'],0)
        with self.assertRaises(Rejected):geometry(g,101,10**8,[0,0])
    def test_science(self):
        x=science();self.assertEqual((x['geometry_cases'],x['views'],x['rejected']),(200,60,40))

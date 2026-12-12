import tempfile,unittest
from tools.experiment_m0r176_raster import check,science,oracle
from tools.experiment_m0r172_geometry import fixture
from src.committed_raster_candidate import coverage
class Raster(unittest.TestCase):
    def test_open(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(check(d,2)['rejected'],10)
    def test_closed(self):
        with tempfile.TemporaryDirectory() as d:self.assertTrue(check(d,3)['db_unchanged'])
    def test_exact_boundary(self):
        _,_,_,g=fixture(0);x,y,w,h=g['rect'];r=coverage(g,[x,y,w,h],2,2);self.assertIsNone(r['anchor_pixels']['river/inlet']);self.assertEqual(r['anchor_pixels']['land/B'],[1,1]);oracle(g,[x,y,w,h],2,2,r)
    def test_science(self):
        s=science();self.assertEqual((s['views'],s['random_cases'],s['rejected']),(72,200,40))

import unittest
from src.multi_domain_raster_candidate import clipped_edges
from tools.experiment_m0r186_multiraster import science
class MultiRaster(unittest.TestCase):
    def test_science(self):
        s=science();self.assertEqual((s['views'],s['subset_views'],s['rejected'],s['db_unchanged']),(48,36,12,4))
    def test_closed_boundary_not_contact(self):
        self.assertEqual(clipped_edges([0,0,10,10],[10,0,5,10]),[{'side':'east','segment_nm':[[10,0],[10,10]]}])
        self.assertEqual(clipped_edges([0,0,10,10],[10,10,5,5]),[])

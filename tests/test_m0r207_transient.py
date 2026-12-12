import unittest
from tools.experiment_m0r207_transient import closed,continuum,reference

class Transient(unittest.TestCase):
    def test_closed_both_directions(self):
        for t in ([400,250],[250,400]):self.assertEqual(len(closed([1,40],[1000,3000],t)['rows']),4)
    def test_continuum(self):
        a=continuum([1,10],[1000,10000]);self.assertTrue(a['spatial_pass']);self.assertTrue(a['flux_pass'])
    def test_reference(self):
        p=[100,125,150,175,200];t=[0,1,10];a=reference(p,[1,10],[1000,10000],t);self.assertEqual(a,reference(p,[1,10],[1000,10000],t,cached=True));self.assertTrue(all(abs(row[i]-300)<1e-12 for row in a for i in (0,2,4)))

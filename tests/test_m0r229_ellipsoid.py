import unittest, math
from src.ellipsoid_area_candidate import area,batch,seam_parts,band
from tools.experiment_m0r229_ellipsoid import independent
class Ellipsoid(unittest.TestCase):
    def test_reference(self):
        for r in [(-90_000_000,-89_999_999,179999999,2),(89999999,90000000,0,360000000),(-45_000_000,45_000_000,0,360000000)]: self.assertAlmostEqual(area(*r)/independent(r),1,places=8)
    def test_seam(self):
        r=(-40000000,90000000,179999999,360000000); self.assertEqual(len(seam_parts(*r)),2); self.assertAlmostEqual(math.fsum(area(*x) for x in seam_parts(*r))/area(*r),1,places=14)
    def test_reject(self):
        for r in [(0,0,0,1),(0,1,180000000,1),(0,1,0,360000001),(False,1,0,1),(-90000001,0,0,1),(0,1,0,0)]:
            with self.assertRaises(ValueError): area(*r)
            with self.assertRaises(ValueError): batch([r],cached=True)
    def test_batch(self):
        rows=[(0,1000000,w,1000000) for w in [-180000000,0,179999999]]; self.assertEqual(batch(rows),batch(rows,cached=True)); self.assertEqual(band(-90000000,90000000,a=1,e2=0),2)

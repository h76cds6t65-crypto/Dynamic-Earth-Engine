import unittest
from dataclasses import replace
from fractions import Fraction as F
from hashlib import sha256
from src.dem_intake_candidate import Manifest, intake
from src.deep_frame_reference import Stamp,EPOCH

RAW=b'-2000,0,-2147483648\n1000,3000,5000\n'

def manifest(raw=RAW):
    h=sha256(raw).hexdigest()
    return Manifest('synthetic-dem','1','https://example.invalid/fixture','synthetic fixture','2026-12-10','integer mm CSV','unknown',h,h,'EGM2008',0,30,15,15,2,3,-2147483648,True)

class DEM(unittest.TestCase):
    def test_fixture(self):
        t=intake(manifest(),RAW)
        self.assertEqual(t.values,((-2000,0,None),(1000,3000,5000)))
        self.assertEqual(t.summary(),dict(valid=5,missing=1,min_mm=-2000,max_mm=5000,mean_mm='1400'))
    def test_centers(self):
        m=manifest()
        self.assertEqual(m.center(0,0),(F(1,160),F(1,480)))
        self.assertEqual(m.center(1,2),(F(1,480),F(1,96)))
        with self.assertRaises(ValueError): m.center(-1,0)
    def test_hash(self):
        with self.assertRaisesRegex(ValueError,'hash'): intake(manifest(),RAW+b'\n')
    def test_metadata(self):
        m=manifest()
        for kw in [dict(datum='unknown'),dict(license=''),dict(acquired='2026-02-30'),dict(nodata=0),dict(dx_arcsec=0),dict(rows=65),dict(west_arcsec=647990),dict(north_arcsec=-323990),dict(original_sha256='x')]:
            with self.assertRaises(ValueError): replace(m,**kw)
    def test_malformed(self):
        for raw in (b'1,2\n3,4\n',b'1,2,3\n',b'1.0,2,3\n4,5,6\n',b'01,2,3\n4,5,6\n',b'100000001,2,3\n4,5,6\n'):
            with self.assertRaises(ValueError): intake(manifest(raw),raw)
    def test_datum_gate(self):
        m=manifest(); stamp=Stamp(EPOCH,0)
        with self.assertRaisesRegex(ValueError,'geoid'): intake(m,RAW).ecef(0,0,stamp)
        t=intake(replace(m,datum='WGS84_ELLIPSOID'),RAW)
        with self.assertRaises(ValueError): t.ecef(0,2,stamp)
        a=t.ecef(0,0,stamp); self.assertTrue(6378000 < sum(x*x for x in a)**.5 < 6378200)
    def test_all_missing(self):
        raw=b'-2147483648,-2147483648,-2147483648\n'*2
        self.assertEqual(intake(manifest(raw),raw).summary(),dict(valid=0,missing=6,min_mm=None,max_mm=None,mean_mm=None))

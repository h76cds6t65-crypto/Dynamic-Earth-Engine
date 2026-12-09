import unittest
from dataclasses import replace
from hashlib import sha256
import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from src.dem_raster_candidate import decode
from test_m0r_dem_intake import manifest, RAW


def fixture(**kw):
    opts=dict(driver='GTiff',height=2,width=3,count=1,dtype='float32',crs='EPSG:4326',transform=from_origin(0,30/3600,15/3600,15/3600),nodata=-99999)
    opts.update(kw)
    with MemoryFile() as mem:
        with mem.open(**opts) as d:
            d.write(np.array([[-2,0,-99999],[1,3,5]],dtype='float32'),1)
            d.set_band_unit(1,'m'); d.update_tags(AREA_OR_POINT='Area',TIFFTAG_IMAGEDESCRIPTION='Topography; EGM2008 height')
        return mem.read()


def run(raw, row=0,col=0,rows=2,cols=3,**kw):
    h=sha256(raw).hexdigest()
    return decode(raw,h,replace(manifest(),original_sha256=h,**kw),row,col,rows,cols)


class Raster(unittest.TestCase):
    def test_exact(self):
        t,raw=run(fixture()); self.assertEqual(raw,RAW)
        self.assertEqual(t.summary(),dict(valid=5,missing=1,min_mm=-2000,max_mm=5000,mean_mm='1400'))
        self.assertEqual(t.manifest.center(1,2),manifest().center(1,2))
    def test_window(self):
        t,raw=run(fixture(),1,1,1,2)
        self.assertEqual(raw,b'3000,5000\n'); self.assertEqual(t.manifest.center(0,0),manifest().center(1,1))
    def test_wrong_hash(self):
        with self.assertRaisesRegex(ValueError,'hash'): decode(fixture(),'0'*64,manifest(),0,0,2,3)
    def test_bad_grid(self):
        for raw in (fixture(crs='EPSG:3857'),fixture(transform=from_origin(0,30/3600,14.5/3600,15/3600)),fixture(nodata=None),fixture(nodata=0)):
            with self.assertRaises(ValueError): run(raw)
    def test_bounds_datum(self):
        with self.assertRaises(ValueError): run(fixture(),1,0,2,3)
        with self.assertRaisesRegex(ValueError,'datum'): run(fixture(),datum='WGS84_ELLIPSOID')
    def test_replay(self):
        raw=fixture(); self.assertEqual(run(raw),run(raw))

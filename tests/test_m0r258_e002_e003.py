import unittest,tempfile
from pathlib import Path
from src import spatial
from src.m0 import Rejected
from src.e002_e003_spill_index import compile_index
from tools.experiment_m0r258_e002_e003 import synthetic,run
class E002E003(unittest.TestCase):
    def test_channel(self):self.assertEqual([len(r['mask']) for r in synthetic()],[3,6])
    def test_index(self):
        for factor in (1,2,4):
            f=spatial.fixture(factor);e=f['elevation'];g=spatial.geometry(f['rows'],f['cols'],f['side_mm']);idx=compile_index(e,g)
            for l in (-2000,-1000,-999,0,999,1000,1999,2000,2001,5000):self.assertEqual(idx.mask(l),spatial.ocean_mask(e,l,g))
            with self.assertRaises(Rejected):idx.mask(True)
            with self.assertRaises(Rejected):compile_index({},g)
    def test_native(self):
        with tempfile.TemporaryDirectory() as t:r=run(Path(t));self.assertEqual((r['commits'],r['checks'],r['rejections']),(18,194,8))

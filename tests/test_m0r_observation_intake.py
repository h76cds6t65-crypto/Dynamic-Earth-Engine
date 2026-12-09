import tempfile,unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from src import observation_intake as o

class ObservationIntake(unittest.TestCase):
    def test_measured_rows(self):
        rows=o.read_observations();self.assertEqual(len(rows),19)
        self.assertEqual([(float(h),float(q)) for c,i,h,q in rows if (c,i) in ((1,1),(1,9),(2,1),(2,10))],[(.170,.018),(.289,.046),(.209,.039),(.284,.059)])
        self.assertEqual(o.summary(rows)['status'],'NOT_SUPPORTED_MATCHED_VALIDATION')
    def test_malformed_and_duplicate(self):
        raw=o.DATA.read_text()
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.csv'
            for s in (raw.replace('depth_m','depth_mm'),raw.replace('1,2,','1,1,'),raw.replace('0.018','-0.018'),raw.rsplit('\n',2)[0]+'\n'):
                p.write_text(s)
                with self.assertRaises(ValueError):o.read_observations(p)
    def test_native_quantization(self):
        a=[o.strip(s,160) for s in (1000,500,250)]
        self.assertEqual([r['zero_faces'] for r in a],[8,24,56])
        self.assertTrue(a[0]['relative_rmse']<a[1]['relative_rmse']<a[2]['relative_rmse'])
    def test_rational_head_reference(self):
        for s in (1000,500,250):
            for d in (160,320):
                r=o.strip(s,d,candidate=True)
                self.assertLessEqual(r['max_relative_error'],1e-6)
                self.assertEqual(r['zero_faces'],0)
                self.assertEqual(r['water_residual_ng'],0)
                self.assertGreater(r['min_water_ng'],0)
    def test_depth_insensitivity_retained(self):
        for s in (1000,500,250):
            for c in (False,True):
                a=o.strip(s,160,candidate=c);b=o.strip(s,320,candidate=c)
                self.assertEqual(a['face_masses_ng'],b['face_masses_ng'])
                self.assertEqual(a['water_residual_ng'],b['water_residual_ng'])
                self.assertEqual(a['water_residual_ng'],0)
    def test_cache_and_invalid(self):
        for s in (1000,500,250):
            for c in (False,True):
                self.assertEqual(o.strip(s,160,candidate=c),o.strip(s,160,candidate=c,cached=False))
        for s,d in ((125,160),(True,160),(500,0),(500,True)):
            with self.assertRaises(ValueError):o.strip(s,d)
    def test_observation_svg(self):
        rows=o.read_observations();s=o.render_observations(rows);self.assertEqual(s,o.render_observations(rows));root=ET.fromstring(s)
        self.assertEqual(len(root.findall('.//{http://www.w3.org/2000/svg}circle')),21)
        self.assertIn('not matched model validation',s)

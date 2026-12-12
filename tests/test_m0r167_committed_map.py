import tempfile,unittest
from tools.experiment_m0r167_committed_map import check,science
class TestCommittedMap(unittest.TestCase):
    def test_open(self):
        with tempfile.TemporaryDirectory() as d:
            r,s=check(d,2);self.assertEqual(r['rejected'],6);self.assertIn('river/mouth',s)
    def test_closed(self):
        with tempfile.TemporaryDirectory() as d:
            r,s=check(d,1);self.assertFalse(any(e[2]=='declared_outlet' for e in r['projection']['edges']))
    def test_four(self):
        r=science();self.assertEqual((r['snapshots'],r['intervals'],r['views'],r['rejected']),(12,56,60,24))

import unittest
from tools.experiment_m0r262_e013 import *
from tools.benchmark_m0r262_e013 import work

class EarthPairTests(unittest.TestCase):
    def test_independent(self):
        r=science();self.assertEqual(r['total_checks'],656);self.assertEqual(r['rejections'],7);self.assertFalse(r['network_enabled'])
    def test_prepared_exact(self):
        self.assertEqual(work(False),work(True))
    def test_both_support_bounds(self):
        p=make_pair(PAIRS[0]);self.assertRaises(ValueError,p.convert,(-99000,0,0),STAMP);self.assertRaises(ValueError,p.inverse,(99000,0,0),STAMP)
        self.assertRaises(ValueError,p.inverse,(0,0,0),STAMP.advance(1));self.assertRaises(ValueError,LocalPair,p.source,None)

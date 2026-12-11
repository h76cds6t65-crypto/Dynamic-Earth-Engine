import unittest
from tools.experiment_m0r123_profile import prepare,measure,summarize
class ProfileTests(unittest.TestCase):
    def test_exchange(self):self.compare('exchange')
    def test_chemistry(self):self.compare('chemistry')
    def test_view(self):self.compare('view')
    def compare(self,name):
        d=prepare(name);a=measure(name,6,d);b=measure(name,3,d)
        self.assertEqual((a['sha256'],a['rows'],a['raw_bytes']),(b['sha256'],b['rows'],b['raw_bytes']))
        self.assertTrue(a['gzip_bytes']>0 and b['gzip_bytes']>0)
    def test_unknown(self):
        with self.assertRaises(ValueError):prepare('unknown')
    def test_summary_rejects_mismatch(self):
        d=prepare('exchange');a=measure('exchange',6,d);b=dict(a,sha256='bad')
        with self.assertRaises(AssertionError):summarize({'x':[{'6':a,'3':b}]})
    def test_summary_same(self):
        a=measure('exchange',6,prepare('exchange'));s=summarize({'x':[{'6':a,'3':a}]})['x'];self.assertEqual(s['median_ratio'],1);self.assertEqual(s['gzip_ratio'],1);self.assertEqual(s['faster_pairs'],0)

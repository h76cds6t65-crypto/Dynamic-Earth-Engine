import tempfile
import unittest
from tools.experiment_m0r195_regional import fixture, history, requests, science


class Regional(unittest.TestCase):
    def test_oracle(self):
        r = science()
        self.assertEqual(r['rejected'], 10)
        for n in r['totals'].values():
            self.assertGreater(n,0)

    def test_return(self):
        with tempfile.TemporaryDirectory() as root:
            data,m,s,l = fixture(root)
            r = requests(data,m)
            a,b,c,d = history(l,l.pin,s,(r[0],r[4],r[0],r[12]),direct=True)['frames']
            self.assertEqual(a['pins'],c['pins'])
            self.assertEqual([x[:4] for x in a['rows']],[x[:4] for x in c['rows']])
            self.assertTrue(all(x[4]==0 for x in b['rows']+c['rows']))
            self.assertNotEqual(a['pins'],d['pins'])
            self.assertTrue(all(x[5] is None for x in d['rows'] if x[3] is None))

    def test_independent_camera_sequences(self):
        with tempfile.TemporaryDirectory() as root:
            data,m,s,l = fixture(root)
            r = requests(data,m)
            def projected(j):
                h = history(l,l.pin,s,r[j::6],direct=True)
                return [(v['pins'],[x[:3] for x in v['rows']]) for v in h['frames']]
            self.assertEqual(projected(0),projected(4))

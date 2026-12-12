import tempfile,unittest,copy
from src.m0 import Rejected
from src.multi_domain_geometry_candidate import layout,views,overlap
from tools.experiment_m0r182_multidomain import science,fixture,requests,oracle
class MultiDomain(unittest.TestCase):
    def test_science(self):
        x=science();self.assertEqual((x['domains'],x['views'],x['subset_views'],x['rejected'],x['db_unchanged']),(4,18,36,23,4))
    def test_touching_half_open(self):
        self.assertFalse(overlap([0,0,10,10],[10,0,10,10]));self.assertTrue(overlap([0,0,10,10],[9,9,10,10]))
    def test_snapshot_roster_and_unknowns(self):
        with tempfile.TemporaryDirectory() as d:
            data,m,s,l=fixture(d);req=requests(data,m);v=views(l,l.pin,s,(req[0],))[0];oracle(data,m,req[0],v)
            self.assertEqual(len(v['stocks']),48);self.assertTrue(all('water_ng' not in r for r in v['visible_rows']))
            self.assertEqual(sum(r['spatial_support'] is None for r in v['stocks']),24)
            seqs=copy.deepcopy(req[0][1]);seqs[m[0]['identity']]=2
            with self.assertRaises(Rejected):views(l,l.pin,s,((0,seqs,req[0][2]),))
    def test_output_detached(self):
        with tempfile.TemporaryDirectory() as d:
            data,m,s,l=fixture(d);r=requests(data,m)[0];a,b=views(l,l.pin,s,(r,r));a['visible_rows'][0]['geometry']['rect'][0]=999;a['stocks'][0]['water_ng']=-1;self.assertNotEqual(a,b);self.assertEqual(b,views(l,l.pin,s,(r,))[0])

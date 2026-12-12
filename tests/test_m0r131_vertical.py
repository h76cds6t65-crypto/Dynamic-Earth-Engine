import copy,unittest
from src.m0 import digest
from src.vertical_view_candidate import project,select
from tools.experiment_m0r131_vertical import science

class Vertical(unittest.TestCase):
    def setUp(self):self.r=dict(scope='SYNTHETIC_NET_REACTION_NOT_ACTIVATED',start_ns=0,end_ns=1,stock_after=dict(O2_pmol=0,O3_pmol=2,radiation_nj=0,chemical_nj=0,heat_nj=0))
    def test_science(self):self.assertEqual(len(science()),426)
    def test_zero_and_geometry(self):
        v=project('M129',0,self.r,digest(self.r));s=v['layers'][0];self.assertEqual(s['stocks']['O2_pmol'],dict(unit='pmol',value=0,status='KNOWN'));self.assertIsNone(s['geometry']);self.assertIsNone(v['binding'])
    def test_invalid(self):
        for r in (dict(self.r,end_ns=0),dict(self.r,scope='other'),dict(self.r,stock_after=dict(self.r['stock_after'],O2_pmol=True))):
            with self.assertRaises(ValueError):project('M129',0,r,digest(r))
        with self.assertRaises(ValueError):project('M129',0,self.r,'bad')
        with self.assertRaises(ValueError):project('M129',-1,self.r,digest(self.r))
    def test_independent_cases(self):
        a=project('M129',0,self.r,digest(self.r));b=project('M129',1,self.r,digest(self.r));self.assertNotEqual(a,b);self.assertEqual(a['snapshot_ns'],b['snapshot_ns'])
        self.assertEqual(select([a,b],[('M129',1),('M129',0)]),[b,a]);self.assertEqual(select([a,b],[('M129',1)],indexed=True),[b])
        for v,q in (([a,a],[('M129',0)]),([a],[('M130',0)])):
            with self.assertRaises(ValueError):select(v,q)
    def test_immutable(self):
        old=copy.deepcopy(self.r);a=project('M129',0,self.r,digest(self.r));b=select([a],[('M129',0)])[0];b['layers'][0]['stocks']['O2_pmol']['value']=99;self.assertEqual(self.r,old);self.assertEqual(a['layers'][0]['stocks']['O2_pmol']['value'],0)

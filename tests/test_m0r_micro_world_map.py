import copy, tempfile, unittest
from xml.etree import ElementTree as ET
from src import m0_v19 as runtime, micro_world_map as m, world_projection
from src.m0 import digest, canonical, Rejected
from tools.experiment_m0r29 import run

class MicroWorldMap(unittest.TestCase):
    def setUp(self):
        self.s=runtime.genesis('natural');self.i=runtime.identity('natural');self.h=digest(self.s)
    def project(self,s=None,**kw):
        s=self.s if s is None else s
        return m.project(s,self.i,digest(s),**kw)
    def test_identity_and_hash(self):
        for bad in (dict(self.i,schema=18),dict(self.i,profile='civil'),dict(self.i,schema=19.0)):
            with self.assertRaises(Rejected):m.project(self.s,bad,self.h)
        with self.assertRaises(Rejected):m.project(self.s,self.i,'0'*64)
    def test_invalid_stock_and_clock(self):
        for edit in (lambda s:s['natural']['water_ng'].__setitem__('r0c0',1),lambda s:s.__setitem__('tick',1),lambda s:s.__setitem__('version',True),lambda s:s.pop('delegations')):
            s=copy.deepcopy(self.s);edit(s)
            with self.assertRaises(Rejected):self.project(s)
    def test_exact_native_fields(self):
        v=self.project(baseline=self.s,baseline_hash=self.h);n=self.s['natural'];ref=world_projection.reference(self.s)
        self.assertEqual(len(v['cells']),100);self.assertEqual(v['grid']['side_mm'],500)
        for a,b in zip(v['cells'],ref['cells']):
            k=b['id'];self.assertEqual((a['id'],a['elevation_mm'],a['ocean'],a['use'],int(a['water_ng'])),(k,b['elevation_mm'],b['ocean'],b['use'],b['water_ng']))
            self.assertEqual(a['depth_mm'],[str(n['water_ng'][k]),str(n['config']['area_mm2']*10**6)])
            self.assertEqual(a['concentration_kg_m3'],[str(n['suspended_ng'][k]*1000),str(n['water_ng'][k])] if n['water_ng'][k] else None)
            self.assertEqual(a['elevation_delta_mm'],0)
        self.assertIn('instantaneous_flow',v['unavailable']);self.assertEqual(digest(self.s),self.h)
    def test_baseline_constraints(self):
        s,_=runtime.apply('coordinator',runtime.command('a',0,'step',profile='natural',to=250000000),self.s)
        for b,bh in [(s,digest(s)),(self.s,'0'*64),(None,self.h)]:
            with self.assertRaises(Rejected):self.project(baseline=b,baseline_hash=bh)
        self.assertTrue(all(x['elevation_delta_mm'] is None for x in self.project()['cells']))
    def test_civil_and_output_isolation(self):
        s=runtime.genesis('civil');h=digest(s);i=runtime.identity('civil');v=m.project(s,i,h);ref=world_projection.reference(s)
        self.assertEqual([a['use'] for a in v['cells']],[a['use'] for a in ref['cells']]);v['cells'][0]['water_ng']='999';v['identity']['schema']=1;self.assertEqual(digest(s),h);self.assertEqual(i['schema'],19)
    def test_render_fixed_legend_and_mixed_view_rejected(self):
        v=self.project(baseline=self.s,baseline_hash=self.h);svg=m.render(v);ET.fromstring(svg)
        self.assertIn(self.h,svg);self.assertIn('5 x 5 m',svg);self.assertIn('M1 convergence FAIL',svg);self.assertEqual(svg,m.render(v,repeated=[v]*6))
        q=copy.deepcopy(v);q['version']=1
        with self.assertRaises(Rejected):m.render(v,repeated=[v]*5+[q])
    def test_persistent_sequence(self):
        with tempfile.TemporaryDirectory() as root:e,a,asvg,b,bsvg,raw=run(root)
        self.assertTrue(e['read_only'] and e['reopen_exact']);self.assertEqual([x['ocean_cells'] for x in e['observations']],[12,40,40,12,12]);self.assertEqual(len(raw['receipts']),4)
        self.assertEqual([x['tick'] for x in e['observations']],[0,0,250000000,250000000,500000000]);self.assertTrue(all(x['solid_residual_ng']==x['water_residual_ng']==0 for x in e['observations']));self.assertNotEqual(asvg,bsvg)

if __name__=='__main__':unittest.main()

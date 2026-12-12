import unittest
from copy import deepcopy
from src import map_snapshot_candidate as m
from tools.experiment_m0r154_map import inputs, check_view

class MapSnapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.data=inputs()
    def test_source_pins(self):
        with self.assertRaises(ValueError): m.load('114',b'{}')
        d=self.data; c=m.detached(d['135'],d['141'],d['154A']); self.assertIsNone(c['cross_source_totals']); self.assertEqual(c['physical_bindings'],0)
    def test_same_world_and_duplicate(self):
        h,p=self.data['114'],self.data['125']; f=h['streams']['civil']['frames'][0]; pin=h['streams']['civil']['hashes'][0]
        a=next(r for r in p['historical'] if r['stream']=='civil' and r['version']==0 and r['factor']==1)
        self.assertEqual(m.matched(f,pin,a),a['result'])
        for path,value in [(('identity','world'),'other'),(('grid','side_mm'),999),(('tick_ns',),'1'),(('version',),1),(('source_hash',),'0'*64)]:
            b=deepcopy(a); q=b['result']['binding'];
            for k in path[:-1]: q=q[k]
            q[path[-1]]=value
            with self.assertRaises(ValueError): m.matched(f,pin,b)
        b=deepcopy(a); b['result']['blocks'][0]['surface']['water_ng']+=1
        with self.assertRaises(ValueError): m.matched(f,pin,b)
        with self.assertRaises(ValueError): m.prepare(h,{'historical':[a,a]},'civil',0,1)
        with self.assertRaises(ValueError): m.prepare(h,p,'natural',999,1)
    def test_viewport(self):
        h,p=self.data['114'],self.data['125']; f=h['streams']['natural']['frames'][0]; a=m.prepare(h,p,'natural',0,5); b=a.payload
        for c in ((0,0,10,10),(3,4,2,2),(9,9,1,1)):
            v=m.viewport(a,c); self.assertGreater(check_view(v,f,c),0); self.assertIn('Underground unknown',m.svg(v))
            v['blocks'][0]['surface']['water_ng']=-1
            self.assertEqual(a.payload,b)
            self.assertGreaterEqual(m.viewport(a,c)['blocks'][0]['surface']['water_ng'],0)
        for c in ((0,0,0,1),(9,9,2,2),(False,0,1,1),(-1,0,1,1)):
            with self.assertRaises(ValueError): m.viewport(a,c)
    def test_native_unbound(self):
        p=self.data['125']; h=self.data['114']; a=m.prepare(h,p,'civil',0,1); b=m.prepare(h,p,'natural',0,1)
        self.assertNotEqual(a.payload,b.payload); self.assertTrue(all(q['total'] is None for r in m.viewport(a,(0,0,10,10))['blocks'] for q in r['subsurface'].values()))

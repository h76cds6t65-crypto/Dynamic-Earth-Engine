import unittest,copy
from fractions import Fraction as F
from src import m0_v19 as w,world_projection,road_land
from src.m0 import digest,Rejected
from src.civil_geography_candidate import project
from src.terrain_mesh_candidate import snapshot

class CivilGeography(unittest.TestCase):
    def p(self,s):return project(s,w.identity(s['profile']),digest(s))
    def op(self,s,op,actor='coordinator',**a):return w.apply(actor,w.command('t'+str(s['version']),s['version'],op,**a),s)[0]
    def built(self):
        s=w.genesis()
        for k,p in [('A','r3c2'),('B','r3c3')]:s=self.op(s,'build',road_land.ACTORS[k],project_id=k,village=k,plot=p,kind='road')
        return self.op(s,'step',to=road_land.CYCLE)
    def test_natural_unknown(self):
        s=w.genesis('natural');p=self.p(s);self.assertEqual(len(p['cells']),100);self.assertTrue(all(x['registry_status']=='UNREGISTERED_UNKNOWN' for x in p['cells'].values()));self.assertEqual(p['villages'],{});self.assertIsNone(p['corridor_available']);self.assertEqual(p['registered_label_edges'],[])
    def test_registry_and_mesh(self):
        s=w.genesis();p=self.p(s);m=snapshot(s,w.identity('civil'),digest(s));q=world_projection.reference(s);self.assertEqual(p['registered_use_area_mm2'],q['registered_use_area_mm2']);self.assertEqual(len(p['registered_label_edges']),18);self.assertEqual(sum(c['area_mm2'] for c in p['cells'].values()),25_000_000)
        ids=[]
        for k,x in p['cells'].items():
            self.assertIsNone(x['actual_control']);self.assertIsNone(x['administration']);self.assertEqual([m['owners'][i] for i in x['mesh_face_ids']],[k]*4);ids+=x['mesh_face_ids']
        self.assertEqual(sorted(ids),list(range(400)))
        seen=set()
        for e in p['registered_label_edges']:
            a,b=e['edge_vertices'];self.assertEqual(e['geometry'],[m['vertices'][a],m['vertices'][b]]);self.assertNotEqual(*e['registered_labels']);key=tuple(sorted((a,b)));self.assertNotIn(key,seen);seen.add(key)
        self.assertEqual(sum(v['population'] for v in p['villages'].values()),7);self.assertEqual(sum(v['named_count'] for v in p['villages'].values()),2)
    def test_active_and_cancelled(self):
        s=self.op(w.genesis(),'build','alice',project_id='x',village='A',plot='r3c2',kind='road');p=self.p(s);self.assertEqual(p['road_cells'],[]);self.assertEqual(p['projects']['x']['status'],'ACTIVE');s=self.op(s,'cancel_build','alice',project_id='x');p=self.p(s);self.assertEqual(p['road_cells'],[]);self.assertEqual(p['projects']['x']['status'],'CANCELLED')
    def test_completed_geometry(self):
        s=self.built();p=self.p(s);self.assertEqual(p['road_cells'],sorted(road_land.ROAD_CELLS));self.assertTrue(p['corridor_available']);self.assertEqual(len(p['road_links']),1);line=p['road_links'][0]['polyline_mm'];m=snapshot(s,w.identity('civil'),digest(s));v=m['vertices'];a,b=3*11+3,4*11+3;f=lambda x:F(*map(int,x));self.assertEqual(list(map(f,line[1])),[(f(x)+f(y))/2 for x,y in zip(v[a],v[b])]);self.assertEqual(p['registered_use_area_mm2']['road'],500_000)
    def test_flood_no_erasure(self):
        s=self.built();a=self.p(s);s=self.op(s,'sea_level',level_mm=5000);b=self.p(s);self.assertFalse(b['corridor_available']);self.assertFalse(b['road_links'][0]['available']);self.assertEqual(a['road_cells'],b['road_cells']);self.assertEqual(a['registered_use_area_mm2'],b['registered_use_area_mm2']);self.assertEqual(b['ocean_overlay_area_mm2']['road'],500_000);s=self.op(s,'sea_level',level_mm=0);self.assertTrue(self.p(s)['corridor_available'])
    def test_hash_invalid_state_and_detached(self):
        s=w.genesis();h=digest(s);p=self.p(s);p['cells']['r2c2']['registered_owner']='X';self.assertEqual(digest(s),h);self.assertEqual(self.p(s)['cells']['r2c2']['registered_owner'],'A')
        with self.assertRaises(Rejected):project(s,w.identity('civil'),'0'*64)
        with self.assertRaises(Rejected):project(s,w.identity('natural'),h)
        bad=copy.deepcopy(s);bad['land']['parcels']['r2c2'][0]='X'
        with self.assertRaises(Rejected):self.p(bad)
    def test_no_fake_cargo_position(self):
        s=self.built();s=self.op(s,'offer','alice',contract_id='x',seller='A',buyer='B',grain_g=1,price=1,expiry=2*road_land.CYCLE);s=self.op(s,'accept','bob',contract_id='x');s=self.op(s,'dispatch','alice',contract_id='x');p=self.p(s);self.assertEqual(p['contracts']['x']['route'],'road');self.assertIsNone(p['contracts']['x']['position'])

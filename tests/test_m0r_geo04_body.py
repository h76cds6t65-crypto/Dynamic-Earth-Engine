import unittest,json
from pathlib import Path
from fractions import Fraction as F
from src.terrain_body_candidate import reconstruct,archived_ocean,wet_segment
from src.terrain_mesh_candidate import mesh
from src.m0 import digest,Rejected
from src import m0_v19 as rt

class Body(unittest.TestCase):
 def fixture(self,z=None):
    m=mesh(z or [[500,1500],[500,1500]],1000);m['source_hash']='fixture';s=dict.fromkeys(m['owners'],0);s.update(r0c0=10**9,r0c1=125000000);b=dict(id='lake',members=['r0c0','r0c1'],links=[['r0c0','r0c1']],evidence='manufactured hydrostatic ramp',source_hash='fixture',fixed_level_mm=1500);return m,s,b
 def test_ramp(self):
    m,s,b=self.fixture();h=digest(m);o=reconstruct(m,s,[b],'fixture');r=o['bodies']['lake'];v=r['fixed_stage'];self.assertEqual(v['volume_mm3'],['1125000000','1']);self.assertEqual(v['cells']['r0c0']['wet_area_mm2'],['1000000','1']);self.assertEqual(v['cells']['r0c1']['wet_area_mm2'],['500000','1']);self.assertEqual(r['stock_screen'],'PASS_BOUNDED');self.assertEqual(r['fixed_screen'],'PASS_BOUNDED');self.assertEqual(v['equal_level_seams'],1);self.assertEqual(digest(m),h);self.assertEqual(o['unassigned'],['r1c0','r1c1'])
 def test_mismatch(self):
    m,s,b=self.fixture();b['fixed_level_mm']=1700;r=reconstruct(m,s,[b],'fixture')['bodies']['lake'];self.assertEqual(r['fixed_screen'],'DISCREPANCY_NOT_ADOPTED');self.assertEqual(r['stock_screen'],'PASS_BOUNDED');self.assertNotEqual(r['fixed_stage']['residual_mm3'],['0','1'])
 def test_graph(self):
    m,s,b=self.fixture();b['links']=[]
    with self.assertRaises(Rejected):reconstruct(m,s,[b],'fixture')
    m,s,b=self.fixture();b['source_hash']='stale'
    with self.assertRaises(Rejected):reconstruct(m,s,[b],'fixture')
    m,s,b=self.fixture();other=dict(b,id='other')
    with self.assertRaises(Rejected):reconstruct(m,s,[b,other],'fixture')
    m,s,b=self.fixture();b['members']=['r0c0','r1c1'];b['links']=[b['members']]
    with self.assertRaises(Rejected):reconstruct(m,s,[b],'fixture')
 def test_sill(self):
    m,s,b=self.fixture([[0,0],[0,0]]);m=mesh([[0,0],[0,0]],1000,corner_heights=[F(2000)]*9);m['source_hash']='fixture';s=dict.fromkeys(m['owners'],0);s.update(r0c0=10**8,r0c1=10**8);b['fixed_level_mm']=2000;r=reconstruct(m,s,[b],'fixture')['bodies']['lake'];self.assertEqual(r['stock_screen'],'REJECT_TOPOLOGY');self.assertEqual(r['stock_fit']['wet_triangle_components'],2);self.assertFalse(r['fixed_stage']['topology_ok'])
 def test_point_and_zero(self):
    e=((F(0),F(0),F(0)),(F(1),F(0),F(1)));self.assertEqual(wet_segment(e,F(0)),());self.assertEqual(wet_segment(e,F(1,2)),((0,0,F(1,2)),(F(1,2),0,F(1,2))))
    m,s,b=self.fixture();s=dict.fromkeys(s,0);b.update(members=['r0c0'],links=[],fixed_level_mm=0);r=reconstruct(m,s,[b],'fixture')['bodies']['lake'];self.assertEqual(r['stock_screen'],'PASS_BOUNDED');self.assertEqual(r['stock_fit']['volume_mm3'],['0','1'])
 def test_archive(self):
    s=json.loads(Path('evidence/M0R30-source.json').read_text())['base'];h=digest(s);o=archived_ocean(s,rt.identity('natural'),h);self.assertEqual(digest(s),h);self.assertEqual(sum(len(b['members']) for b in o['bodies'].values()),12);self.assertEqual(len(o['unassigned']),88)
    with self.assertRaises(Rejected):archived_ocean(s,rt.identity('natural'),'stale')

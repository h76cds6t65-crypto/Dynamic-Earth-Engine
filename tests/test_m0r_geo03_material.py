import unittest,copy
from dataclasses import asdict,replace
from fractions import Fraction as F
from collections import Counter
from src import m0_v19 as rt,world_projection
from src.m0 import digest,Rejected
from src.terrain_mesh_candidate import obj,mesh
from src.terrain_material_candidate import from_snapshot,from_relief,export
from src.land_cover_candidate import World,Cell
from tools.experiment_m0r39_land import fixture
class Materials(unittest.TestCase):
    def setUp(self):self.z=[[r+c for c in range(4)] for r in range(4)];self.w=fixture();self.h=digest(self.z)
    def view(self,w=None):return from_relief(self.z,100000,self.h,world=w,world_hash=digest(asdict(w)) if w is not None else None)
    def test_snapshot_native_masks(self):
        s=rt.genesis('civil');h=digest(s);v=from_snapshot(s,rt.identity('civil'),h);ref=world_projection.reference(s)
        for row in ref['cells']:
            c=v['cells'][row['id']];self.assertEqual(c['land_use'],row['use']);self.assertEqual(c['wet_status'],'ocean' if row['ocean'] else 'wet' if row['water_ng'] else 'dry');self.assertEqual(c['cover_area_mm2']['unknown'],row['area_mm2'])
        self.assertEqual(digest(s),h);self.assertEqual(sum(v['wet_status_area_mm2'].values()),ref['area_mm2'])
        v['cells']['r0c0']['land_use']='fake';self.assertEqual(digest(s),h)
    def test_cover_exact_and_no_wet_inference(self):
        v=self.view(self.w);self.assertEqual(v['cover_total_mm2'],{'unknown':0,'forest':120000*10**6,'crop':40000*10**6,'fallow':0});self.assertEqual(v['wet_status_area_mm2']['unknown'],160000*10**6)
        for r in v['cells'].values():self.assertEqual(sum(F(*map(int,x)) for x in r['cover_fraction'].values()),1);self.assertIsNone(r['land_use'])
        self.assertEqual(v['geometry'],mesh(self.z,100000))
    def test_unknown_is_not_biome(self):
        v=self.view();self.assertTrue(all(r['cover_fraction']['unknown']==['1','1'] and r['wet_status'] is None for r in v['cells'].values()))
    def test_hash_and_grid_rejections(self):
        for kw in [dict(world=self.w,world_hash='0'*64),dict(world_hash=digest(asdict(self.w))),dict(world=replace(self.w,cells=self.w.cells[:-1]),world_hash=digest(asdict(replace(self.w,cells=self.w.cells[:-1]))))]:
            with self.assertRaises(Rejected):from_relief(self.z,100000,self.h,**kw)
        with self.assertRaises(Rejected):from_relief(self.z,50000,self.h,world=self.w,world_hash=digest(asdict(self.w)))
        with self.assertRaises(Rejected):from_relief(self.z,100000,'0'*64)
        s=rt.genesis('civil');with_hash=digest(s)
        with self.assertRaises(Rejected):from_snapshot(s,rt.identity('natural'),with_hash)
    def test_obj_mtl_binding(self):
        v=self.view(self.w);o,m=export(v);base=obj(v['geometry']);self.assertEqual('\n'.join(l for l in o.splitlines() if not l.startswith(('mtllib ','usemtl ')))+'\n',base)
        names={l.split()[1] for l in m.splitlines() if l.startswith('newmtl ')};owner=mat=None;counts=Counter()
        for l in o.splitlines():
            if l.startswith('g '):owner=l[2:]
            if l.startswith('usemtl '):mat=l[7:]
            if l.startswith('f '):self.assertIn(mat,names);self.assertEqual(mat,'cover_'+''.join(f'{x:02x}' for x in v['cells'][owner]['diagnostic_rgb']));counts[owner]+=1
        self.assertEqual(counts,{k:4 for k in v['cells']});self.assertEqual(export(v),(o,m));v['geometry']['faces'][0]=(1,2,3)
        with self.assertRaises(Rejected):export(v)

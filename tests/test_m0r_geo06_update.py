import unittest,copy,json
from pathlib import Path
from src.m0 import digest,Rejected
from src.terrain_mesh_candidate import mesh,snapshot
from src.terrain_block_lod_candidate import prepare,select,emit
from src.terrain_update_candidate import DisplayCache,SnapshotDisplay
from src import m0_v19 as rt

def grid(n=8):return [[100*r+200*c for c in range(n)] for r in range(n)]
def tags(m):return dict(source=digest(m),cells={o:dict(dry=True,protected=False,material='test') for o in m['owners']})
def archived():
    x=json.loads(Path('evidence/M0R30-source.json').read_text());idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index'];return x['base'],x['raw'][-1]['snapshot'],idx[0]['state_hash'],idx[-1]['state_hash']
class UpdateTests(unittest.TestCase):
    def check(self,c,z,e=None):
        m=c.current();self.assertEqual(m,mesh(z,m['side_mm']));e=tags(m) if e is None else e;p,stats=c.block_plan(e);q=prepare(m,e);self.assertEqual(p,q)
        for approx in (False,True):
            for scale in (100,125000):self.assertEqual(emit(m,p,select(p,scale,approximate=approx)),emit(m,q,select(q,scale,approximate=approx)))
        return stats
    def test_sparse_and_boundary(self):
        z=grid();c=DisplayCache(z,250000);self.check(c,z)
        for r,col in [(3,3),(0,0),(7,7),(0,5)]:
            z[r][col]+=123;_,s=c.advance(z);self.assertEqual(s['changed_cells'],1);self.assertLess(s['recomputed_centers'],64);a=self.check(c,z);self.assertGreater(a['reused_blocks'],0);self.assertGreater(a['recomputed_blocks'],0)
    def test_repeat_and_camera(self):
        z=grid();c=DisplayCache(z,250000);self.check(c,z);m,s=c.advance(z);self.assertEqual(s['recomputed_centers'],0);a=self.check(c,z);self.assertEqual(a,dict(reused_blocks=16,recomputed_blocks=0));self.assertEqual(digest(m),digest(c.current()))
    def test_tag_changes(self):
        z=grid();c=DisplayCache(z,250000);self.check(c,z);e=tags(c.current())
        for key,val in [('dry',False),('protected',True),('material','other')]:
            e['cells']['r0c0'][key]=val;a=self.check(c,z,e);self.assertEqual(a,dict(reused_blocks=15,recomputed_blocks=1))
        del e['cells']['r0c0'];self.assertEqual(self.check(c,z,e)['recomputed_blocks'],1)
    def test_stale_grid_and_detach(self):
        z=grid();c=DisplayCache(z,250000);m=c.current();e=tags(m);p,_=c.block_plan(e);p['blocks'][0]['options'].clear();self.check(c,z);m['vertices'].clear();self.assertEqual(c.current(),mesh(z,250000));z[0][0]+=5;c.advance(z)
        with self.assertRaises(Rejected):c.block_plan(e)
        with self.assertRaises(Rejected):c.advance([[0]*2]*2)
        self.assertEqual(c.current(),mesh(z,250000))
    def test_archived(self):
        a,b,h0,h1=archived();i=rt.identity('natural');c=SnapshotDisplay(a,i,h0);c.block_plan();m,s=c.advance(b,h1);self.assertEqual(m,snapshot(b,i,h1));self.assertEqual(digest(a),h0);self.assertEqual(digest(b),h1);self.assertEqual(s['water_body_cache'],'INVALIDATE_ALL');p,stats=c.block_plan();self.assertTrue(all(not b['options'] for b in p['blocks']));self.assertGreater(len(s['water_stock_changed']),0)
        with self.assertRaises(Rejected):c.advance(a,h0)
        with self.assertRaises(Rejected):c.advance(b,h0)
        self.assertEqual(c.advance(b,h1)[1]['water_body_cache'],'NO_NEW_SNAPSHOT')
    def test_dense(self):
        z=grid();c=DisplayCache(z,250000);self.check(c,z);z=[[x+500 for x in row] for row in z];_,s=c.advance(z);self.assertEqual(s['recomputed_centers'],64);self.assertEqual(self.check(c,z)['recomputed_blocks'],16)

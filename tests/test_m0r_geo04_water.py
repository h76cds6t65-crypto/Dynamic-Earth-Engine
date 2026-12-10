import unittest,json
from pathlib import Path
from fractions import Fraction as F
from src.terrain_water_candidate import clip,fit,storage,groups,render_cell,from_snapshot,obj
from src.terrain_mesh_candidate import mesh
from src.shore_geometry import analytical
from src.m0 import digest,Rejected
from src import m0_v19 as rt

class Water(unittest.TestCase):
 def test_ramp(self):
    g=groups(mesh([[500,1500],[500,1500]],1000));ts=[t for v in g.values() for t in v]
    for h in (-1000,0,250,500,1000,2000,3000):
        a,v=analytical(F(h,1000),length=2,width=2,slope=1)
        p=[clip(t,F(h)) for t in ts];self.assertEqual(sum(q[1] for q in p),a*10**6);self.assertEqual(sum(q[2] for q in p),v*10**9)
 def test_zero_and_peak(self):
    t=((F(0),F(0),F(0)),(F(2),F(0),F(0)),(F(0),F(2),F(2)))
    self.assertEqual(clip(t,0),((),0,0));self.assertEqual(clip(t,1)[1:],(F(3,2),F(5,6)));self.assertEqual(clip(t,2)[1:],(2,F(8,3)))
    self.assertEqual(clip(tuple((x,y,F(0)) for x,y,z in t),0),((),0,0))
 def test_fit(self):
    ts=groups(mesh([[500,1500],[500,1500]],1000))['r0c0']
    for v in (0,1,100000,123456789,10**10):
        h=fit(ts,v);actual=storage(ts,h);self.assertTrue(0<=v-actual<=F(v,10**9))
    with self.assertRaises(Rejected):fit(ts,-1)
 def test_shared_edge(self):
    a=((F(0),F(0),F(0)),(F(2),F(0),F(2)),(F(0),F(2),F(0)))
    b=((F(2),F(0),F(2)),(F(0),F(0),F(0)),(F(2),F(-2),F(2)))
    p,q=clip(a,1)[0],clip(b,1)[0];self.assertEqual({v for v in p if v[1]==0},{v for v in q if v[1]==0})
    r={'a':render_cell([a],1),'b':render_cell([b],1)};lines=obj(r).splitlines();self.assertEqual(len([l for l in lines if l.startswith('v ')]),len(set(l for l in lines if l.startswith('v '))))
 def test_snapshot(self):
    s=json.loads(Path('evidence/M0R30-source.json').read_text())['base'];h=digest(s);v=from_snapshot(s,rt.identity('natural'),h);self.assertEqual(digest(s),h);self.assertEqual(len(v['stock_fit']),100);self.assertEqual(len(v['ocean_level']),12)
    with self.assertRaises(Rejected):from_snapshot(s,rt.identity('natural'),'bad')
if __name__=='__main__':unittest.main()

import unittest
from fractions import Fraction as F
from src.g1_storage_candidate import Cell,invert,edge_depth,exchange
from src.terrain_water_candidate import clip
from src.shore_subgrid_candidate import square
class TestG1(unittest.TestCase):
 def test_invert(self):
  for z,c in [((0,0,0,0),0),((0,1,1,0),F(1,2)),((0,0,0,0),1),((1,1,1,1),0),((0,2,0,2),1),((0,0,1,1),0)]:
   cell=Cell(z,c)
   for h in [min(cell.bed),min(cell.bed)+F(1,10**6),F(1,4),F(1,2),F(1),F(2),F(3)]:
    if h<min(cell.bed):continue
    v=cell.storage(h);self.assertEqual(v,square(h,z,c)[2])
    for opt in [True,False]:
     lo,hi,_=invert(cell,v,shortcut=opt);self.assertLessEqual(lo,h);self.assertGreaterEqual(hi,h);self.assertLessEqual(hi-lo,F(1,10**9));self.assertLessEqual(v-cell.storage(lo),v/F(10**9))
 def test_clip(self):
  c=Cell((0,2,0,2),1);pts=((F(0),F(1),F(0)),(F(1),F(1),F(2)),(F(1),F(0),F(0)),(F(0),F(0),F(2)));mid=(F(1,2),F(1,2),F(1))
  for h in [F(1,4),F(1),F(7,4),F(3)]:
   self.assertEqual(c.storage(h),sum(clip((pts[(i+1)%4],pts[i],mid),h)[2] for i in range(4)))
 def test_edge(self):
  self.assertEqual(edge_depth(F(1,2),0,1,1),F(1,8));self.assertEqual(edge_depth(2,0,1,1),F(3,2));self.assertEqual(edge_depth(0,0,1,1),0)
 def test_exchange(self):
  a,b,c=(0,0),(0,1),(1,0);cells={k:Cell((0,0,0,0),0) for k in (a,b,c)};v={a:F(1),b:F(0),c:F(0)}
  n,t,s=exchange(cells,v,[(a,b,2),(a,c,2)],1);self.assertEqual(n,{a:0,b:F(1,2),c:F(1,2)});self.assertEqual(s[a],F(1,4));self.assertEqual(sum(n.values()),1)
  n2,_,_=exchange(cells,n,[(a,b,-1),(a,c,-1)],1);self.assertEqual(n2,v)
  self.assertEqual(exchange(cells,v,[(a,b,0)],1)[0],v)
 def test_invalid(self):
  a,b=(0,0),(0,1);c=Cell((0,0,0,0),0);v={a:F(1),b:F(0)}
  for links,dt,cells in [([(a,b,1),(b,a,-1)],1,{a:c,b:c}), ([(a,b,1)],1,{a:c,b:Cell((1,1,1,1),1)}),([],0,{a:c,b:c})]:
   with self.assertRaises(ValueError):exchange(cells,v,links,dt)
  with self.assertRaises(ValueError):invert(c,-1)

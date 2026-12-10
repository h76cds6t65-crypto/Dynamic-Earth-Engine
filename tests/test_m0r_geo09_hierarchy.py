import unittest,random
import numpy as np
from src import globe_hierarchy_candidate as h
from src import globe_land_candidate as g
class Hierarchy(unittest.TestCase):
 def test_partition(self):
  self.assertEqual(sorted(x for p in range(648) for x in h.children(p)),list(range(16200)))
  for p in range(648):self.assertTrue(all(h.parent(*divmod(x,180))==p for x in h.children(p)))
 def test_areas(self):
  a=np.ones((90,180));f=np.zeros((90,180,3));f[:45,:,0]=1;f[45:,:,1]=1
  fine,coarse=h.hierarchy(a,f);np.testing.assert_array_equal(fine.sum(axis=(0,1)),coarse.sum(axis=(0,1)))
  self.assertRaises(ValueError,h.hierarchy,a,f*.5)
 def test_shells(self):
  for s in ([],[0],[35,36,647],[18*36//2],list(range(648)),[x for x in range(648) if x%17==0]):
   v,f,o=h.shell(s);self.assertEqual(h.audit(v,f,o)['euler'],2)
  self.assertEqual(len(h.shell(range(648))[1]),len(g.mesh(2)[1]))
 def test_invalid(self):
  for s in ([-1],[648],[1,1],[True]):self.assertRaises(ValueError,h.shell,s)
  self.assertRaises(ValueError,h.rectangle,2,1,0,0);self.assertRaises(ValueError,h.point,91,0)
 def test_queries(self):
  rng=random.Random(78)
  for _ in range(100):
   a,b=sorted(rng.sample(range(90),2));c,d=rng.sample(range(180),2);self.assertEqual(h.rectangle(a,b,c,d),h.scan(a,b,c,d))
  self.assertEqual(h.point(0,180),h.point(0,-180));self.assertEqual(h.point(90,0)[0]//180,89)
 def test_corrupt(self):
  v,f,o=h.shell([0,35]);f[0]=f[0,::-1];self.assertRaises(ValueError,h.audit,v,f,o)
 def test_labels(self):
  v,f,o,l=h.shell([0,323,647],True)
  for p in range(648):
   actual=set(l[o==p]);self.assertEqual(actual,set(h.children(p)) if p in (0,323,647) else {-p-1})

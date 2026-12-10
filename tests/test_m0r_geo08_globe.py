import unittest,gzip,hashlib,math
import numpy as np
from src import globe_land_candidate as g
class Globe(unittest.TestCase):
 def setUp(self): self.a=np.zeros((g.NROWS,g.NCOLS),dtype=np.uint8)
 def test_decode(self):
  raw=gzip.compress(self.a.tobytes(),mtime=0); h=hashlib.sha256(raw).hexdigest();self.assertTrue(np.array_equal(g.decode(raw,h),self.a));self.assertRaises(ValueError,g.decode,raw,'0'*64)
 def test_invalid(self):
  for buf in (b'abc',bytes([3])*self.a.size):
   raw=gzip.compress(buf,mtime=0);self.assertRaises(ValueError,g.decode,raw,hashlib.sha256(raw).hexdigest())
 def test_weights(self):
  self.a[:540]=1;self.a[540:600]=2
  for step in (2,5):
   area,f=g.aggregate(self.a,step);self.assertLess(abs(area.sum()/(4*math.pi*g.RADIUS_M**2)-1),1e-12);self.assertLess(np.max(abs(f.sum(axis=-1)-1)),1e-12);self.assertLess(abs((area*f[:,:,1]).sum()/area.sum()-.5),1e-12)
 def test_mesh(self):
  for step in (2,5):
   v,f,o=g.mesh(step);x=g.audit(v,f,o,step);self.assertEqual(x['euler'],2);self.assertEqual(x['open_edges'],0);self.assertEqual(x['faces'],len(f))
 def test_periodic(self):
  self.a[:,0]=1;self.assertEqual(g.sample(self.a,0,-180),g.sample(self.a,0,180));self.assertEqual(g.sample(self.a,0,540),1);self.assertRaises(ValueError,g.sample,self.a,91,0)
 def test_reject(self):
  self.assertRaises(ValueError,g.aggregate,self.a,1);self.assertRaises(ValueError,g.mesh,1);v,f,o=g.mesh(5);f[0]=f[0,::-1];self.assertRaises(ValueError,g.audit,v,f,o,5)

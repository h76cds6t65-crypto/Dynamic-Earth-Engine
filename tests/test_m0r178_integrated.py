import tempfile,unittest
from src.m0 import Rejected
from src.integrated_observation_candidate import grouped_rasters
from tools.experiment_m0r178_integrated import build,check,acquire,requests,bundle,query

class IntegratedTests(unittest.TestCase):
    def test_common_histories(self):
        with tempfile.TemporaryDirectory() as d:
            out=[check(build(d,i)) for i in range(4)]
        self.assertEqual(sum(v['commits'] for v in out),33)
        self.assertEqual(sum(v['stages'] for v in out),206)
        self.assertEqual(sum(v['rejected'] for v in out),24)
    def test_geometry_reuse_no_alias(self):
        with tempfile.TemporaryDirectory() as d:
            a=build(d,0);c=acquire(a);r=a['g']['rect'];original=r.copy();req=((0,r,3,4),(1,r,3,4),(0,r,3,4))
            v=query(a,c,req,True);self.assertEqual(v,query(a,c,req));v[0]['land_overlap_numerators'][0][0]=-1;v[0]['rect'][0]=-1;v[0]['footprint_owners'].clear();v[0]['anchor_pixels']['land/A'][0]=-1
            self.assertEqual(v[1:],query(a,c,req[1:]));self.assertEqual(a['g']['rect'],original)
    def test_unique_viewports_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            a=build(d,1);c=acquire(a);x,y,w,h=a['g']['rect'];req=tuple((i%6,[x+i,y,w,h],i+1,3) for i in range(6))+((99,[x,y,w,h],1,1),)
            self.assertEqual(bundle(a,c,req),bundle(a,c,req,True));self.assertIsNone(query(a,c,req,True)[-1])
    def test_foreign_and_malformed(self):
        with tempfile.TemporaryDirectory() as d:
            a=build(d,0);b=build(d,1);c=acquire(a);req=requests(a);decl=b['decl']
            with self.assertRaises(Rejected):grouped_rasters(decl,c,a['identity'],a['head'],decl.pin,c.pin,req)
            for bad in (req*5,(),((0,[0,0,0,1],1,1),),((True,[0,0,1,1],1,1),)):
                with self.assertRaises(Rejected):query(a,c,bad,True)

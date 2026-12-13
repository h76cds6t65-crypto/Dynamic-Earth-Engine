import unittest,math
from src import e004_cube_area as a
from src import cube_topology_candidate as c
from tools.experiment_m0r259_e004 import TOTAL,independent,rel,sphere_exact
class E004(unittest.TestCase):
    def test_global_refinement(self):
        for n in (1,2,4,8):
            vals=a.batch(n);self.assertEqual(vals,a.batch(n,cached=True));self.assertLess(rel(math.fsum(vals),TOTAL),1e-10)
            for cell,v in zip(c.cells(n),a.batch(n,sphere=True)):self.assertLess(rel(v,sphere_exact(n,cell)),1e-10)
        for f,i,j in c.cells(4):self.assertLess(rel(math.fsum(a.area(8,(f,2*i+x,2*j+y)) for x in (0,1) for y in (0,1)),a.area(4,(f,i,j))),1e-10)
    def test_frame_reference(self):
        for f in range(6):
            q=(f,1,3);ref,_=independent(8,q);self.assertLess(rel(a.area(8,q),ref),1e-10)
        self.assertNotEqual(a.area(8,(0,0,0)),a.area(8,(0,3,3)))
        self.assertNotEqual(a.area(8,(0,0,3)),a.area(8,(0,3,0)))
    def test_invalid(self):
        for n in (0,-1,True,2.0):self.assertRaises(ValueError,a.batch,n)
        for q in ((6,0,0),(0,-1,0),(0,2,0),(True,0,0),[0,0,0]):self.assertRaises(ValueError,a.area,2,q)
        self.assertRaises(ValueError,a.area,2,(0,0,0),sphere=1)
        self.assertRaises(ValueError,a.batch,2,cached=1)

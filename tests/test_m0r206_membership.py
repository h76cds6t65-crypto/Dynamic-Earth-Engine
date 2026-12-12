import math, unittest
from src.curved_membership_candidate import lookup
from tools.experiment_m0r206_membership import science,point,case,Z,Y

class Membership(unittest.TestCase):
    def test_science(self):
        self.assertEqual(science()['cases'],89)
    def test_boundary(self):
        args=case((-2000,2000,179000,2000),Z,.4)
        pts=tuple(point(a,b,Z,.8) for a,b in [(0,180000),(1000,-179500),(1000,0)])
        got=lookup(args,pts,indexed=True)
        self.assertEqual([len(x) for x in got],[4,1,0])
        self.assertTrue(all(x[2]=='edge_band' for x in got[0]))
    def test_pole(self):
        args=case((88000,90000,-180000,360000),Y,math.pi/4)
        hit=lookup(args,(point(90000,123000,Y,math.pi/2),),indexed=True)[0]
        self.assertEqual(len(hit),180)
        self.assertTrue(all(x[2]=='polar_band' for x in hit))
    def test_invalid(self):
        args=case((0,2000,0,2000),Z,0.)
        for bad in ((0.,0.,0.),(float('nan'),0.,1.),(1.,1.,0.)):
            with self.assertRaises(ValueError):lookup(args,(bad,))
        with self.assertRaises(ValueError):lookup(args,[(1.,0.,0.)])
        with self.assertRaises(ValueError):lookup(args,(),indexed=1)
        with self.assertRaises(ValueError):lookup(args[:3]+('bad',)+args[4:],())

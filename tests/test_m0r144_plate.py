import unittest,math
from tools.experiment_m0r144_plate import science,stamp
from src.plate_rotation_candidate import step

class Plate(unittest.TestCase):
    def test_science(self): self.assertEqual(science()['cases'],203)
    def test_poles_dateline(self):
        a=('synthetic-body-fixed',True,(0,0,1),math.pi/4,stamp(0),stamp(2*10**9),((1,0,0),(0,0,1),(-1,0,0)))
        rows=step(*a)['rows'];self.assertLess(math.dist(rows[0][0],(0,1,0)),1e-12);self.assertLess(math.dist(rows[1][0],(0,0,1)),1e-12);self.assertEqual(rows[1][1],(0,0,0));self.assertLess(math.dist(rows[2][0],(0,-1,0)),1e-12)
        q=step(*a[:3],-a[3],*a[4:6],tuple(r[0] for r in rows))['rows'];self.assertLess(math.dist(q[0][0],(1,0,0)),1e-12)
    def test_reject(self):
        a=['synthetic-body-fixed',True,(0,0,1),.1,stamp(0),stamp(10**9),((1,0,0),)]
        for i,v in [(0,'inertial'),(1,False),(2,(0,0,0)),(3,float('nan')),(5,stamp(0)),(5,stamp(10**12)),(6,((2,0,0),))]:
            b=a.copy();b[i]=v
            with self.assertRaises(ValueError):step(*b)

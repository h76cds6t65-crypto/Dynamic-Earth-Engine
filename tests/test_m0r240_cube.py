import unittest
from src import cube_topology_candidate as c
class Cube(unittest.TestCase):
    def test_faces(self):
        for n in (1,2,3,7):self.assertEqual(c.direct(n),c.oracle(n))
    def test_known_edges(self):
        self.assertEqual(c.neighbor(4,(0,3,1),1),((2,0,1),0))
        self.assertEqual(c.neighbor(4,(0,2,3),3),((4,3,2),1))
        self.assertEqual(c.neighbor(4,(1,2,3),3),((4,0,1),0))
    def test_identity(self):
        for q in c.cells(5):self.assertEqual(c.locate(5,c.center(5,q)),q)
        self.assertEqual(c.ray_key((3,3,-3)),(1,1,-1))
        self.assertNotEqual(c.ray_key((3,3,-3)),c.ray_key((-3,-3,3)))
    def test_rejections(self):
        for n in (0,-1,True,1.0):self.assertRaises(ValueError,c.direct,n)
        for q in ((6,0,0),(0,-1,0),(0,1,0),(False,0,0),[0,0,0]):self.assertRaises(ValueError,c.neighbor,1,q,0)
        for p in ((0,0,0),(1,1,0),(1,1,1),(1,0,0),(1.0,0,0)):self.assertRaises(ValueError,c.locate,2,p)
        for s in (-1,4,True):self.assertRaises(ValueError,c.neighbor,1,(0,0,0),s)
    def test_parent(self):
        for n in (1,3):
            for q in c.cells(2*n):
                f,i,j=q; parent=(f,i//2,j//2)
                for s in range(4):
                    p,t=c.neighbor(2*n,q,s);gp=(p[0],p[1]//2,p[2]//2)
                    if parent!=gp:self.assertEqual(c.neighbor(n,parent,s),(gp,t))

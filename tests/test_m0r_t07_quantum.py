import unittest,random
from fractions import Fraction as F
from src.mixed_quantum_candidate import apportion,transport,local

class Quantum(unittest.TestCase):
    def test_seeded(self):
        r=random.Random(99)
        for _ in range(300):
            n=r.randint(1,12);d=[(i,F(r.randrange(100),17)) for i in range(n)]; stock=100
            a=apportion(stock,d);self.assertEqual(sum(a.values()),int(sum(v for _,v in d)));self.assertTrue(all(abs(a[k]-v)<1 for k,v in d));self.assertEqual(a,apportion(stock,list(reversed(d))))
    def test_ties(self):
        self.assertEqual(apportion(1,[(2,F(1,2)),(1,F(1,2))]),{2:0,1:1})
    def test_exhaustion(self):
        self.assertEqual(sum(apportion(3,[(0,F(3,2)),(1,F(3,2))]).values()),3)
    def test_invalid(self):
        for d in [[(1,F(2))],[(1,F(-1))],[(1,F(0)),(1,F(0))]]:
            with self.assertRaises(ValueError):apportion(1,d)
    def test_reverse(self):
        g=[(0,1)];r=[(0,1,(-.5,0,0))]; self.assertEqual(transport((0,6),(F(1),F(1)),(F(3,2),F(1,2)),g,r)[:2],((3,3),(-3,)))
    def test_no_reexport(self):
        g=[(0,1),(1,2)];r=[(0,1,(.5,0,0)),(1,2,(.5,0,0))];self.assertEqual(transport((8,0,0),(F(1),)*3,(F(1,2),F(1),F(3,2)),g,r)[:2],((4,4,0),(4,0)))
    def test_dry_and_local(self):
        self.assertEqual(local(2,3,F(0),F(1),dry=True)[:4],(5,0,0,3));self.assertEqual(local(2,3,F(9),F(1,2))[:4],(1,4,2,1))
    def test_wall_and_budget(self):
        with self.assertRaises(ValueError):transport((1,),(F(1),),(F(1),),[(0,None)],[(0,None,(.5,0,0))])
        with self.assertRaises(ValueError):transport((1,0),(F(1),F(1)),(F(0),F(2)),[(0,1)],[(0,1,(2,0,0))])

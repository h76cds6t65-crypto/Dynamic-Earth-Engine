import unittest,random,copy
from src import m1_authority_coast as c
from src.m0 import Rejected
class Positive(unittest.TestCase):
    def test_controls(self):
        for rows,out in [([],[]),([[0,0],[1,0]],[]),([[2,4],[0,0],[2,3],[1,1]],[[2,4],[2,3],[1,1]])]:
            self.assertEqual(c.positive_packets(rows),out);self.assertEqual(c.positive_packets(out),out)
    def test_invalid(self):
        for rows in [[[0,-1]],[[3,0]],[[False,0]],[[0,0.]],[[0,True]]]:
            with self.assertRaises(Rejected):c.positive_packets(rows)
    def test_random(self):
        rng=random.Random(320758)
        for _ in range(3000):
            rows=[[rng.randrange(3),rng.choice([0,0,rng.randrange(10**12)])] for _ in range(rng.randrange(20))];old=copy.deepcopy(rows);p=c.positive_packets(rows)
            self.assertEqual(rows,old);self.assertEqual(p,[x for x in rows if x[1]>0]);self.assertEqual(c.positive_packets(p),p)
            for k in range(3):self.assertEqual(sum(m for j,m in rows if j==k),sum(m for j,m in p if j==k))
            cell=dict(base_m=-.5,active=rows,substrate=[]);self.assertEqual(c.geom(cell,.0625),c.geom(dict(cell,active=p),.0625))
    def test_authority(self):
        for f in (1,2,4):
            s=c.genesis(f);c.verify(s);s['cells'][0]['substrate'].insert(0,[0,0])
            with self.assertRaises(Rejected):c.verify(s)
if __name__=='__main__':unittest.main()

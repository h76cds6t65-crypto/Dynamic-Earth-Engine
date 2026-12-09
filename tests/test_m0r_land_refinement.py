import unittest, random
from dataclasses import replace
from src.land_cover_candidate import Cell,World,convert,totals
from src.land_refinement_candidate import split,merge,Lineage,partition

class Refinement(unittest.TestCase):
    def test_seeded_exact(self):
        r=random.Random(401)
        for _ in range(200):
            a=4*r.randint(1,10000); f=r.randint(0,a); c=r.randint(0,a-f)
            w=World((Cell('p',a,f,c,a-f-c,r.randint(0,1000003) if f else 0),),7,11,100)
            n,rec=split(w,'p');self.assertEqual(totals(n),totals(w));self.assertEqual(split(w,'p'),(n,rec))
            m,receipt=merge(n,rec);self.assertEqual(replace(m,version=0),w);self.assertFalse(receipt['modified'])
    def test_edit_and_loss(self):
        w=World((Cell('p',10000,6000,2500,1500,60000000),),work_left=5000)
        n,r=split(w,'p');e,_=convert(n,'p/0','clear',1000)
        with self.assertRaises(ValueError):merge(e,r)
        m,receipt=merge(e,r,acknowledge_loss=True);self.assertTrue(receipt['modified']);self.assertEqual(totals(m),totals(e));self.assertEqual(m.work_left,3000);self.assertEqual(len(receipt['children_before_merge']),4)
    def test_nested(self):
        w=World((Cell('p',16,7,5,4,103),));n,r=split(w,'p');s,r2=split(n,'p/0')
        with self.assertRaises(ValueError):merge(s,r)
        s,_=merge(s,r2);m,_=merge(s,r);self.assertEqual(m.cells,w.cells)
    def test_invalid(self):
        for w in [World((Cell('p',3,3,0,0,1),)),World((Cell('p',4,4,0,0,1),Cell('p/0',1,1,0,0,1))),World((Cell('p',4,4,0,0,1),Cell('q/z',1,1,0,0,1)))]:
            with self.assertRaises(ValueError):split(w,'p')
        with self.assertRaises(ValueError):split(World((Cell('p',4,4,0,0,1),)),'q')
    def test_bad_lineage(self):
        p=Cell('p',4,4,0,0,7);ch=partition(p)
        with self.assertRaises(ValueError):Lineage(p,ch[:-1]);
        with self.assertRaises(ValueError):Lineage(p,(replace(ch[0],standing_g=100),)+ch[1:])
    def test_zero_forest(self):
        w=World((Cell('p',4,0,3,1,0),));n,r=split(w,'p');self.assertEqual(sum(c.standing_g for c in n.cells),0);self.assertEqual(totals(n),totals(w))
    def test_unrelated_cells_shared(self):
        w=World((Cell('p',4,4,0,0,1),Cell('q',4,0,4,0,0)));n,r=split(w,'p');self.assertIs(n.cells[-1],w.cells[-1])

import unittest
from fractions import Fraction as F
from src.mixed_bed_candidate import Column,area,exchange
from src.mixed_mesh_candidate import cells
from tools.experiment_m0r95_bed import run

class Bed(unittest.TestCase):
    def col(self,**kw):
        p=dict(area=F(1,4),depth=F(1,10),bed=F(1),suspended=F(1,2),datum=F(-2),density=F(1600),erosion=F(1,5));p.update(kw);return Column(**p)
    def test_all_frozen_cases(self):
        j=run();self.assertEqual(j['solid_residual_kg'],0);self.assertEqual(len(j['convergence']),4)
    def test_dry(self):
        c=self.col(depth=0);r=exchange({'a':c},1)[0]['a'];self.assertEqual((r.eroded,r.after.suspended,r.after.bed),(0,0,F(3,2)))
    def test_unsafe(self):
        c=self.col(depth=F(1,1000));original={'a':self.col(),'z':c}
        with self.assertRaises(ValueError):exchange(original,1)
        self.assertEqual(original['a'],self.col())
    def test_units(self):
        for s in (500,501):
            p=cells(1,1,s,{(0,0)});self.assertEqual(sum(area(poly) for _,poly in p.values()),F(s*s,10**6))
    def test_cap_and_simultaneous(self):
        c=self.col(bed=0,suspended=1,erosion=100,depth=F(1,100));r=exchange({'a':c},1)[0]['a'];self.assertEqual((r.eroded,r.deposited,r.after.bed,r.after.suspended),(0,1,1,0))
    def test_validation(self):
        for kw in ({'area':0},{'density':0},{'bed':-1},{'depth':-1},{'settling':-1},{'erosion':True},{'suspended':.1}):
            with self.assertRaises(ValueError):self.col(**kw)
        for t in (0,-1,True,.1):
            with self.assertRaises(ValueError):exchange({'a':self.col()},t)
    def test_cache_and_depth_unchanged(self):
        cs={'a':self.col(),'b':self.col(bed=2,datum=-3),'c':self.col(depth=0)}
        a,n=exchange(cs,F(1,4),cached=False);b,m=exchange(cs,F(1,4));self.assertEqual(a,b);self.assertEqual((n,m),(3,2));self.assertTrue(all(r.before.depth==r.after.depth for r in a.values()))

import unittest
from fractions import Fraction as F
from dataclasses import replace
from src.mixed_remap_candidate import *

def parent(w=Stock(100000000000001,F(1,3)),s=Stock(11,F(-1,3)),p=(F(3),F(-7))):
    return State('r2c3',geometry(501)[0],19,'history-A',w,s,Stock(37,F(2,7)),*p)

class RemapTests(unittest.TestCase):
    def test_uniform(self):
        p=parent();c,r=split(p,501,F(0));self.assertEqual(merge(c,501,F(0))[0],p);self.assertEqual(r['total_delta_J'],0);self.assertEqual(len(set(x.key for x in c)),4)
    def test_dry(self):
        p=parent(Stock(0),Stock(0),(F(0),F(0)));c,_=split(p,501,F(0));self.assertEqual(merge(c,501,F(0))[0],p)
    def test_skew(self):
        p=parent();c,r=split(p,501,F(10000),(F(1,2),F(1,4),F(1,4),F(0)));self.assertGreater(r['potential_delta_J'],0);self.assertEqual(r['kinetic_delta_J'],0);self.assertEqual(c[3].water.exact,0);q,z=merge(c,501,F(10000));self.assertEqual(q,p);self.assertEqual(z['potential_delta_J'],-r['potential_delta_J'])
    def test_variance(self):
        c,_=split(parent(),501,F(0));c=tuple(replace(x,px=F(i-2),py=F(2-i)) for i,x in enumerate(c));p,r=merge(c,501,F(10000));m=[x.water.exact/F(10**12) for x in c];M=sum(m);loss=sum(((x.px-m[i]*p.px/M)**2+(x.py-m[i]*p.py/M)**2)/(2*m[i]) for i,x in enumerate(c));self.assertEqual(-r['kinetic_delta_J'],loss);self.assertGreater(loss,0)
    def test_invalid(self):
        p=parent();c,_=split(p,501,F(0));
        for bad in [c[:3],(c[0],)*4,(replace(c[0],tick=20),*c[1:]),(replace(c[0],history='other'),*c[1:]),(replace(c[0],area=F(1)),*c[1:])]:
            with self.assertRaises(ValueError):merge(bad,501,F(10000))
        with self.assertRaises(ValueError):split(p,501,F(0),(F(1),F(0),F(0),F(0)))
        with self.assertRaises(ValueError):parent(Stock(0),Stock(0))
        with self.assertRaises(ValueError):merge(tuple(replace(x,water=Stock(x.water.ng,F(3,4))) for x in c),501,F(10000))
    def test_shortcut(self):
        for n in range(32):
            for d in (F(0),F(1,3),F(-1,3)):
                if n+d<0:continue
                s=Stock(n,d);w=(F(1,4),)*4;self.assertEqual(partition(s,w),partition(s,w,fast=False))
    def test_odd_and_tiny(self):
        for n in range(1,8):
            p=parent(Stock(n,F(-1,2)),Stock(0),(F(0),F(0)));c,_=split(p,501,F(0));self.assertEqual(merge(c,501,F(0))[0],p)

import unittest
from fractions import Fraction as F
from src import coastal_spill_candidate as m

class Spill(unittest.TestCase):
    def test_sill(self):
        args=(1,3,(0,4,0),(1,1,1),(0,))
        d=m.thresholds(*args); self.assertEqual(d,(0,4,4))
        self.assertEqual(m.flood(*args,4),((0,),F(4)))
        self.assertEqual(m.gaps(args[2],args[3],d),((4,F(4),F(8)),))
        self.assertEqual(m.flood(*args,F(9,2)),((0,1,2),F(19,2)))
    def test_multiple_seed_nonuniform(self):
        args=(2,2,(-2,5,0,-1),(2,3,5,7),(0,3))
        self.assertEqual(m.query(*args,range(-3,8)),m.query(*args,range(-3,8),fast=True))
    def test_no_seed(self):
        args=(1,2,(0,-3),(1,2),())
        self.assertEqual(m.query(*args,(0,10),fast=True),(((),F(0)),((),F(0))))
    def test_reconcile(self):
        args=(1,3,(0,4,0),(2,3,4),(0,))
        self.assertEqual(m.reconcile(*args,4,(12,7,9)),((F(8),F(7),F(9)),F(0),F(4)))
        self.assertEqual(m.reconcile(*args,5,(12,7,9)),((F(10),F(3),F(20)),F(11),F(6)))
    def test_invalid(self):
        for args in [(1,2,(0,0),(1,0),(0,)),(1,2,(0,0),(1,1),(0,0)),(1,2,(0,0),(1,1),(True,)),(1,2,(0,0),(1,1),(2,))]:
            with self.assertRaises(ValueError): m.thresholds(*args)
        with self.assertRaises(ValueError): m.flood(1,1,(0,),(1,),(0,),1.0)

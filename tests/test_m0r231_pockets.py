import unittest
from fractions import Fraction as F
from src.dry_pocket_candidate import pockets,ledger,query
from tools.experiment_m0r231_pockets import science


class DryPocket(unittest.TestCase):
    def test_reference(self):
        r=science();self.assertEqual(r['cases'],1008);self.assertEqual(r['exact_geometry_matches'],1008)
    def test_crest(self):
        self.assertEqual(len(pockets((0,2,0),(1,1),2)),2)
        self.assertEqual(len(pockets((0,2,0),(1,1),F(201,100))),1)
    def test_tiny(self):
        p=pockets((0,2,0),(1,1),F(1,1000000));self.assertEqual(ledger(p)[-1],2)
        self.assertGreater(ledger(p)[1],0);self.assertEqual(ledger(p)[2],0)
    def test_cache(self):
        a=((0,2,0),(1,1),(0,1,2,F(201,100),0,1))
        self.assertEqual(query(*a),query(*a,cached=True))
        with self.assertRaises(ValueError):query((0,2),(1,),(1,True),cached=True)
    def test_invalid(self):
        for z,w,s in (((0,1),(0,),0),((0,1),(1,),.5),((0,),(1,),0),((False,1),(1,),1)):
            with self.assertRaises(ValueError):pockets(z,w,s)

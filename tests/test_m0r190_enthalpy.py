import unittest
from fractions import Fraction
from src.ice_enthalpy_candidate import invert,advance
from src.m0 import Rejected
from tools.experiment_m0r190_enthalpy import science,oracle
class Enthalpy(unittest.TestCase):
    def test_science(self):
        s=science();self.assertEqual(len(s['rows']),207);self.assertEqual(len(s['native']),80)
    def test_cross_phase(self):
        r=advance(10,-420,4600,'snow');self.assertEqual(r['after']['offset_K'],[20,1]);oracle(r['after'])
    def test_fractional_plateau(self):
        r=invert(1,1,'land');self.assertEqual(r['liquid_ng'],[1,334]);self.assertEqual(r['ice_ng'],[333,334]);oracle(r)
    def test_reject_nonpure(self):
        with self.assertRaises(Rejected):invert(1,0,'floating',salt_ng=1)
        with self.assertRaises(Rejected):advance(1,0,419,'land')
    def test_paths(self):
        for h in (-42,0,1,333,334,335,418):self.assertEqual(invert(1,h,'land'),invert(1,h,'land',fast=False))

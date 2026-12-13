import unittest
from fractions import Fraction as Q
from src.mixed_exchange_candidate import geometry
from tools.experiment_m0r222_shared_ledger import case,negative_controls,experiment
class SharedLedger(unittest.TestCase):
    def setUp(self): self.meshes=geometry(1,3,1000,set()),geometry(1,3,1000,{(0,1)})
    def test_uniform_exhaustion(self):
        x=case(*self.meshes,1,Q(1,4),Q(1),Q(1),False)
        self.assertEqual(x['delta'],['0','0','0']);self.assertEqual(x['dry_children'],1)
    def test_heterogeneous_both_directions(self):
        for d,delta in [(1,['0','1/4','-1/4']),(-1,['1/4','-1/4','0'])]:
            self.assertEqual(case(*self.meshes,d,Q(1,4),Q(1),Q(1),True)['delta'],delta)
    def test_rejections(self): self.assertEqual(len(negative_controls()),4)
    def test_full_cached_equivalence(self):
        a=experiment();self.assertEqual(a,experiment(True));self.assertEqual(a['summary']['cases'],240);self.assertEqual(a['summary']['hetero_noncommuting'],96)

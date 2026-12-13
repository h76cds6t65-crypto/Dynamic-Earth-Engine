import unittest
from src.closed_ring_candidate import simulate,discrete,binomial_weights
from src.m0 import Rejected
from tools.experiment_m0r227_ring import science

class Ring(unittest.TestCase):
    def test_full_science(self):
        s=science(); self.assertEqual(s['passed'],6); self.assertEqual(len(s['groups']),6)
    def test_reference(self):
        for n in range(1,65):
            for d in (1,2):
                self.assertEqual(binomial_weights(n,d),binomial_weights(n,d,recurrence=True))
        self.assertEqual(discrete((100,0,0),1,1),(0,100,0))
    def test_reject(self):
        for x,d,n in [((-1,0,0),1,4),((1,0,0),0,4),((1,0,0),1,3),((1,0,0),1,0),((1,0,0),True,4)]:
            with self.assertRaises(Rejected): simulate(x,d,n)
    def test_integer_stall(self):
        self.assertEqual(simulate((1,0,0),1,4)[0],(1,0,0))
        self.assertEqual(simulate((100,0,0),1,1)[0],(0,100,0))

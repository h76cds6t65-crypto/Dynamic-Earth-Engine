from dataclasses import replace
import unittest

from src.m0 import Rejected
from tools.experiment_m0r203_remainder import (
    BASIS, PASSIVE, Pair, Salt, advance, check, examples, feasible, initialize, seeds,
)


class Remainder(unittest.TestCase):
    def test_all_small_parcels(self):
        self.assertGreater(feasible(), 20000)

    def test_budget_and_negative_factor(self):
        for st, n in examples():
            with self.subTest(st=st):
                result = check(st, n)
                if st.pair.upper_ng == st.pair.lower_ng == st.pair.swap_ng:
                    self.assertEqual(result['max_error'], '0')

    def test_ties_and_exhaustion(self):
        pair = Pair('saline',4,4,2)
        pos = Salt(pair,0,1,0,0)
        neg = Salt(pair,0,0,1,0)
        self.assertEqual(advance(pair,0,pos), (Salt(pair,1,0,1,-8),1,0))
        self.assertEqual(advance(pair,0,neg), (Salt(pair,1,0,1,-8),0,0))
        self.assertEqual(advance(pair,0,pos), advance(pair,0,pos,integer=True))

    def test_identity_and_carry(self):
        s = Salt(Pair('salt',7,8,2),0,2,7,0)
        for p in (replace(s.pair, owner='elsewhere'), replace(s.pair, upper_ng=8),
                  replace(s.pair, swap_ng=3)):
            with self.assertRaises(Rejected):
                advance(p, 0, s)
        for invalid in (dict(remainder=1),dict(seq=1,remainder=28),dict(lower=9)):
            with self.assertRaises(Rejected):
                replace(s, **invalid)
        with self.assertRaises(Rejected):
            advance(s.pair, 1, s)
        with self.assertRaises(Rejected):
            Pair('salt', 4, 2, 3)

    def test_import_basis(self):
        st, rows, _ = next(seeds())
        with self.assertRaises(Rejected):
            initialize('a',rows,0,dict(BASIS,salt_ng='mol'),PASSIVE)
        with self.assertRaises(Rejected):
            initialize('a',rows,0,BASIS,'heat')
        self.assertEqual(advance(st.pair,0,st)[0].remainder, 0)

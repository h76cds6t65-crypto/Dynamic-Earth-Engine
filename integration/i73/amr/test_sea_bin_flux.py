# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from collections import Counter
from fractions import Fraction as F
import unittest

from sea_bin_flux import settle, difference


class TestBudget(unittest.TestCase):
    def budget(self, both, error=0):
        # A paid volume of one, with left/right x impulses 2 and 4 respectively.
        def wire(*values):
            return [[hex(v),'0x1'] for v in values]
        before = dict(stocks=[wire(2,0,0),wire(1,0,0)])
        after = dict(stocks=[wire(1,-2+error,0),wire(2,4,0)])
        tr = dict(rain=wire(0,0),faces=[[0,1,wire(1,2,0),wire(1,4,0)]],
                  local=[(i,wire(0,0,0,0)) for i in range(2)],
                  friction=[[wire(1)[0],wire(0,0)]]*2,rounding=[wire(0,0)]*2)
        return settle([0,1],{0,1} if both else {0},
                      [(0,0,1,True,both,None if both else 'E')],before,after,tr)

    def test_internal_drops_transfer_retains_bed(self):
        s=self.budget(True)
        self.assertEqual((s['out_E'],s['E',1],s['bed_pair',1],s['change',1]),(0,0,2,2))

    def test_cut_counts_one_side(self):
        s=self.budget(False)
        self.assertEqual((s['out_E'],s['E',1],s['bed_pair',1],s['change',1]),(1,-3,1,-2))

    def test_mismatch_rejected(self):
        with self.assertRaises((AssertionError,RuntimeError,ValueError)):
            self.budget(True,1)

    def test_last_close_does_not_open_a_window(self):
        seq=[Counter() for _ in range(1000)]
        seq[-1]['drag',1]=seq[-1]['closing',1]=F(1,2)
        x=difference([Counter()]*1000,seq)
        self.assertEqual(x['first_different_closing_ms'],1000)
        self.assertIsNone(x['first_different_opening_ms'])

    def test_window_carries_closing(self):
        seq=[Counter() for _ in range(1000)]
        seq[499]['drag',2]=F(1,10)
        for s in seq[499:]:
            s['closing',2]=F(1,10)
        x=difference([Counter()]*1000,seq)
        self.assertEqual(x['first_different_closing_ms'],500)
        self.assertEqual(x['second_half']['end_mean_q_m2_s'],[0,0.1])
        self.assertEqual(x['second_half']['impulse_m4_s']['drag'],[0,0])


if __name__=='__main__':
    unittest.main()

# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from collections import Counter
from fractions import Fraction as F
import unittest

from sea_bin_drag import groups, compare_pair, SIDES


class DragControls(unittest.TestCase):
    def test_same_integrals_under_local_concentration(self):
        row=tuple((i,F(1,2),F(),F(i%2,8),F(1)) for i in range(4))
        data=list(groups([row],2))
        self.assertEqual(data[-1],((2,0,F(1,4),0),1))
        self.assertEqual(sum(a for u,a in data[:-1]),1)

    def test_bad_support_and_dry_velocity_rejected(self):
        wet=(1,F(1),F(),F(),F(1))
        for cells,f in [([wet]*4,2),([wet],2),([(1,0,1,0,0)],1),([(1,1,0,0,2)],1)]:
            with self.subTest(cells=cells),self.assertRaises((RuntimeError,ValueError,AssertionError)):
                list(groups([cells],f))

    @staticmethod
    def fake(value):
        fields={name:dict.fromkeys(SIDES,F()) for name in
                ('native','common_factor','uniform_bin','mean_depth','mean_discharge')}
        fields['native'].update(N=value,S=-value)
        fields['common_factor'].update(N=-value,S=value)
        return [((F(),F(value)),(F(),F(0)))]*1000,fields,[Counter()]*1000

    def test_signed_changes_do_not_cancel_across_faces(self):
        result=compare_pair(self.fake(0),self.fake(1))
        self.assertEqual(result['step_2_abs_change_ratio']['common_factor'],2)
        self.assertEqual(result['step_2_abs_remaining_ratio']['common_factor'],1)
        self.assertEqual(result['step_2_abs_remaining_ratio']['uniform_bin'],0)
        self.assertEqual(result['first_half']['difference_m4_s'],[0,500])
        self.assertEqual(result['full']['difference_m4_s'],[0,1000])

    def test_zero_difference_has_no_ratio(self):
        result=compare_pair(self.fake(1),self.fake(1))
        self.assertIsNone(result['step_2_abs_change_ratio']['common_factor'])
        self.assertIsNone(result['step_2_abs_remaining_ratio']['uniform_bin'])


if __name__=='__main__':
    unittest.main()

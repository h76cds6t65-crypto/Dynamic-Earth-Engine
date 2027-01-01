# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from fractions import Fraction as F
import os
from pathlib import Path
import unittest

from origin_projection import capacity,compare,packets,project,run,WATER,SOLID


class Projection(unittest.TestCase):
    def test_exact_native_and_reference(self):
        out = run(Path(os.environ['M1_ROOT']).resolve())
        self.assertFalse(out['native_equal'])
        self.assertTrue(out['shadow_equal'])
        for k,water,bed in [('f1_f2',50,50),('f2_f4',0,200),('f1_f4',50,250)]:
            r = out['checks'][k]
            self.assertEqual(r['native_pore']['signed_ng'],str(water))
            self.assertEqual(r['native_pore']['mismatched_bins'],25 if water else 0)
            self.assertEqual(r['native_active']['signed_ng'],str(bed))
            self.assertEqual(r['native_substrate']['signed_ng'],str(-bed))
            self.assertEqual(r['native_active']['mismatched_bins'],25)
            for name in ('exact_active','exact_pore'):
                self.assertEqual(r[name],dict(mismatched_bins=0,signed_ng='0',l1_ng='0'))

    def test_no_cancellation_between_bins(self):
        left = {i:F(1) for i in range(25)}
        right = dict(left)
        right[3] += F(1,WATER)
        right[4] -= F(1,WATER)
        self.assertEqual(compare(left,right),dict(mismatched_bins=2,signed_ng='0',l1_ng='2'))
        right.pop(8)
        with self.assertRaisesRegex(ValueError,'footprint'):
            compare(left,right)

    def test_refuse_other_beds_and_unsaturated_pores(self):
        t = F(800*SOLID//3,SOLID)
        a,b = ((0,t),),((0,800-t),)
        c = capacity(a,b)
        n = round(c*WATER)
        self.assertEqual(project(a,b,F(n,WATER),n,c),c)
        with self.assertRaisesRegex(ValueError,'saturation'):
            project(a,b,F(n-1,WATER),n-1,c)
        with self.assertRaisesRegex(ValueError,'saturation'):
            project(a,b,F(n,WATER),n,c+1)
        with self.assertRaisesRegex(ValueError,'homogeneous'):
            packets(a,((1,800-t),),t)
        with self.assertRaisesRegex(ValueError,'active split'):
            packets(a,b,t-1)
        with self.assertRaisesRegex(ValueError,'physical packets'):
            capacity(a,((-1,800-t),))


if __name__=='__main__':
    unittest.main(verbosity=2)

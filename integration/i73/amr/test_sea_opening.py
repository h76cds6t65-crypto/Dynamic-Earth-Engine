# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
import unittest
from fractions import Fraction as F
from pathlib import Path
from sea_opening import opening, split, hydraulic_terms, probe, rows_for, run, compare


def wire(x):
    return [hex(x.numerator), hex(x.denominator)]


def sample(mass, part):
    return F(mass), F(part), F(mass)*part


class Opening(unittest.TestCase):
    def test_ground_state_area_and_rain(self):
        state = dict(stocks=[[wire(F(1,2)), wire(F(1,4)), wire(-1), wire(99)]],
                     layers=[[[[0,wire(8)], [1,wire(2)]], [[0,wire(900)]], wire(0)]])
        self.assertEqual(opening(state,0,F(1,4),F(1,4*10**8)),[2.00000001,1,-4,10])
        with self.assertRaises(ValueError):
            opening(state,0,F(1,4),F(0))

    def test_equal_physical_area(self):
        a,b = sample(4,F(1,4)), sample(1,F(1,4))
        self.assertEqual(split(a,b),(0,0,0,0))
        self.assertEqual(split(a,None),(0,0,-F(1,4),0))
        self.assertEqual(split(None,b),(0,0,F(1,4),0))

    def test_stock_and_shear_split(self):
        a,b = sample(4,F(1,4)),sample(3,F(1,2))
        self.assertEqual(split(a,b),(F(3,4),F(1,2),0,0))
        self.assertEqual(sum(split(a,b)),b[2]-a[2]/4)

    def test_depth_and_discharge_only(self):
        a,b = sample(8,F(1,8)),sample(2,F(3,8))
        self.assertEqual(hydraulic_terms(a,b,a[1],b[1]),(F(1,2),0))
        self.assertEqual(hydraulic_terms(a,b,b[1],a[1]),(0,F(1,2)))
        self.assertEqual(sum(hydraulic_terms(a,b,F(0),F(3,4))),split(a,b)[1])

    def test_all_masks_and_missing_demand(self):
        state = dict(wet=['sea'],core={})
        tr = dict(solid=[],dry=[],rain=[wire(0)])
        self.assertEqual(list(rows_for(['sea'],[0],F(1),state,tr)),[(None,0,0,0,0)])
        with self.assertRaises(ValueError):
            list(rows_for(['land'],[0],F(1),state,tr))
        tr['solid']=[['E:sea',0,0,0,1,wire(0),wire(0)]]
        with self.assertRaises(ValueError):
            list(rows_for(['sea'],[0],F(1),state,tr))

    def test_actual_formula_symmetric_flow_and_threshold(self):
        cfg=dict(mode='physical',fluid=dict(density=1000),materials=[
            dict(id='quartz-0p8mm',density=2650,diameter=.0008,erosionShields=.045)])
        result=probe(cfg, [[1,0,0,10],[1,1,0,10],[1,-1,0,10]])
        self.assertAlmostEqual(result['threshold'],.582714)
        quiet,right,left=result['responses']
        self.assertEqual(quiet, [0,0,0])
        self.assertEqual(right, left)
        self.assertGreater(right[2],0)
        self.assertLess(right[2],10)

    def test_untrusted_or_incomplete_inputs(self):
        with self.assertRaises(ValueError):
            run(Path('missing'),b'{}','false')
        with self.assertRaises(ValueError):
            compare([None]*999,[None]*4000)


if __name__=='__main__':
    unittest.main()

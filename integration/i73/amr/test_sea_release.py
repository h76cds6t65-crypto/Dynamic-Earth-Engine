# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
import os
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace
import unittest

from coarsen import _water_mismatch
from sea_release import classify, unequal
from sea_release_cycle import check_balance, run


class Release(unittest.TestCase):
    def setUp(self):
        keys = tuple(range(8))
        self.grid = SimpleNamespace(groups={0:keys},
            parents={i:(0,F(1,8)) for i in keys},index={i:i for i in keys})
        self.u = dict(stocks=[[0,0,0,0] for _ in keys],layers=[[[],[],0] for _ in keys])

    def test_only_exact_water_difference_on_congruent_support(self):
        group = self.grid.groups[0]
        x = self.u['stocks']
        x[1][1] = F(1,8)
        self.assertFalse(_water_mismatch(self.grid,group,x))
        x[7][0] = F(1,10**30)
        self.assertTrue(_water_mismatch(self.grid,group,x))
        # The child order and the stock index order need not coincide.
        self.grid.index[0], self.grid.index[7] = 7,0
        self.assertTrue(_water_mismatch(self.grid,group,x))

    def test_area_fallback(self):
        group = self.grid.groups[0]
        x = self.u['stocks']
        for i in group:
            x[i][0] = F(1,8)
        for area in (F(1,16),0,-1):
            self.grid.parents[7] = (0,area)
            x[7][0] = area
            self.assertFalse(_water_mismatch(self.grid,group,x))
        for invalid in (0,-1):
            self.grid.parents = {i:(0,invalid) for i in group}
            self.assertFalse(_water_mismatch(self.grid,group,x))

    def test_split_channels(self):
        self.assertEqual(unequal(self.grid,self.u,0),[])
        self.u['stocks'][1][1] = 1
        self.u['layers'][2][0] = [[0,1]]
        self.u['layers'][3][2] = 2
        self.assertEqual(unequal(self.grid,self.u,0),['east','active_layer','pore'])
        self.grid.parents[7] = (0,F(1,16))
        with self.assertRaises(ValueError):
            unequal(self.grid,self.u,0)

    def test_active_count_is_not_a_layer_count(self):
        model = SimpleNamespace(coast=SimpleNamespace(current=lambda s:SimpleNamespace(grid=self.grid)))
        self.u['layers'][1][0] = [[1,2]]
        state = dict(mask=[[0,0],[0,1],[0,2]],physical=self.u)
        d = dict(marked=[[0,1]],accepted=[],retained=[[[0,0],'physical'],[[0,2],'local remainder']])
        c = Counter()
        classify(model,state,d,c,{})
        self.assertEqual([c[k] for k in ('active','protected','requested','physical',
                                         'active_layer','local remainder')],[3,1,2,1,1,1])
        for bad in (dict(d,accepted=[[0,0]]),dict(d,retained=d['retained']*2),
                    dict(d,marked=[]),dict(d,retained=[[[0,0],'unknown']])):
            with self.assertRaises(ValueError):
                classify(model,state,bad,Counter(),{})

    def test_small_imbalance_is_fatal(self):
        observed = [F() for _ in range(5)]
        drift = F(1,10**30)
        with self.assertRaisesRegex(ValueError,'stock residual'):
            check_balance([1,1,1,drift,-drift],[1,1,1,0,0],observed)
        self.assertEqual(observed,[0,0,0,drift,drift])

    def test_free_coast_cycle(self):
        evidence = run(Path(os.environ['M1_ROOT']).resolve())
        import json
        snapshot = Path(__file__).resolve().parents[1]/'sea_release_cycle_results.json'
        self.assertEqual(evidence,json.loads(snapshot.read_text()))
        self.assertEqual(evidence['head_at_2ms'][3],
            '861fc1eec6898387125e7c97f6541e1ddfb77abb2247e014319232f1119fbc24')
        self.assertEqual(evidence['head'][3],
            'aa88a895e45caffdd23f9d5bc0f004b88b134b80a0e3d74bf1b5c8c59e6ea17f')
        self.assertEqual(evidence['uncached_full_reopen'],'PASS')
        self.assertEqual(evidence['water_with_pores_solid_carbon_xy_residuals'],[0]*5)
        details = evidence['additional_2_to_50ms']
        for key in ('nonzero_suspension','nonzero_water_corrections','nonzero_bed',
                    'nonzero_suspended_carbon'):
            self.assertGreater(details[key],0)
        self.assertEqual(details['subface_times'],2*details['corrections'])


if __name__=='__main__':
    unittest.main()

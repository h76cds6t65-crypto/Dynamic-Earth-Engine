# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
from fractions import Fraction as F
import os
from pathlib import Path
import sys
import unittest

from e018_reference import C, TIME, geometry, ritter, settlement, simulate
from sea_window_compare import topology


class Reference(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(Path(os.environ['M1_ROOT'])/'I33/positive'))
        cls.addClassCleanup(sys.path.pop, 0)

    def test_closed_form_integrals(self):
        for t in (TIME, 4*TIME, 8*TIME):
            length = C*float(t)
            self.assertAlmostEqual(ritter(-2, 2, t), 2.)
            self.assertAlmostEqual(ritter(0, 2, t), 8*length/27)
            self.assertEqual(ritter(2*length, 2, t), 0.)
            self.assertEqual(ritter(-2, -length, t), 2-length)
        with self.assertRaises(ValueError):
            ritter(-1, 0, 0)

    def test_contact_crosses_in_both_directions(self):
        for fine in (True, False):
            grid = geometry(1, fine)
            for direction in (1, -1):
                for sync in (True, False):
                    result = simulate(grid, direction, sync, True)
                    self.assertEqual(result['tracer_error_kg'], 0)
                    self.assertEqual(result['gate_tracer_kg'], .001)

    def test_mirror_mesh_and_flow(self):
        for sync in (False, True):
            a = simulate(geometry(1), 1, sync)
            b = simulate(geometry(1, False), -1, sync)
            self.assertEqual(a, b)
            self.assertGreater(a['gate_volume_m3'], 0)
            self.assertGreater(a['gate_normal_momentum_m4_s'], 0)

    def test_common_bands_integrate_before_comparison(self):
        for direction in (1, -1):
            result = simulate(geometry(2), direction, False)
            errors = result['common_band_errors_m']
            self.assertEqual(len(errors), 4)
            self.assertAlmostEqual(sum(errors), 0)
            self.assertAlmostEqual(sum(errors[2:]), result['volume_error_m3'])
            self.assertLessEqual(result['common_depth_mae_m'], result['depth_column_mean_abs_m'])

    def test_timing_and_support(self):
        with self.assertRaises(ValueError):
            simulate(geometry(1), 1, False, duration=F(1, 300))
        with self.assertRaises(ValueError):
            simulate(geometry(1), 1, False, duration=F(1, 2))
        with self.assertRaises(ValueError):
            simulate(geometry(1, uniform=True), 1, False)

    def test_ledger_rejects_unpaid_flux(self):
        grid = geometry(1)
        x = [(F(),)*4]*len(grid.mesh.keys)
        rows = [(i, j, x[0], x[0]) for i, j, *_ in grid.mesh.faces]
        k = next(iter(grid.gate))
        i, j = rows[k][:2]
        for n in range(4):
            paid = tuple(F(a == n) for a in range(4))
            rows[k] = (i, j, paid, paid)
            with self.assertRaisesRegex(ValueError, 'crossing payment'):
                settlement(grid, x, x, rows)
        with self.assertRaises(ValueError):
            settlement(grid, x, x, rows[:-1])

    def test_projection_rejects_repetition_and_stale_remap(self):
        row = [0, ['parent'], list(range(8))]
        r = dict(parents=[row], quadrants_verified=4)
        self.assertEqual(topology(r, set()), [0])
        for bad, active in [(r, {0}), (dict(r, parents=[row, row]), set()),
                            (dict(r, quadrants_verified=0), set())]:
            with self.assertRaises(ValueError):
                topology(bad, active)


if __name__ == '__main__':
    unittest.main()

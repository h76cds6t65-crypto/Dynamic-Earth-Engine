import unittest
from tools.experiment_m0r200_trajectory import (
    distances, expand, fixture, lake, prepare, screen, slope_case, time_check,
)


class Trajectory(unittest.TestCase):
    def test_strict_gate_also_at_zero(self):
        def record(n, q, hits=0):
            return dict(n=n, wall=dict(core_hits=hits), metrics=dict(q_error=q, relative_q_error=q),
                        slope=(.04, 0.), kind='mixed')
        a, b = record(8, .5), record(16, .3)
        self.assertTrue(screen([a, b, record(32, .25)])['passed'])
        self.assertFalse(screen([a, b, record(32, .251)])['passed'])
        self.assertFalse(screen([a, b, record(32, .1, 1)])['passed'])
        self.assertFalse(screen([record(n, 0.) for n in (8,16,32)])['passed'])

    def test_mixed_support(self):
        x = slope_case(8, 'mixed', (.04, .03))
        self.assertEqual(x['metrics']['area'], 4.)
        self.assertEqual(x['wall']['core_hits'], 0)
        self.assertLessEqual(x['metrics']['relative_q_error'], 1e-12)

    def test_stencil_radius(self):
        args, _ = fixture(8, 'square')
        mesh = prepare(*args).mesh
        d = distances(mesh)
        self.assertEqual(d, [min(i,j,7-i,7-j) for i in range(8) for j in range(8)])
        self.assertEqual([len(expand(mesh, k)) for k in (1,2,3)], [28,60,64])

    def test_translating_and_resting(self):
        control = time_check((.04, .03), True)
        self.assertTrue(all(control['decreasing'].values()))
        self.assertLessEqual(lake((.04, .03))['drift'], 1e-12)

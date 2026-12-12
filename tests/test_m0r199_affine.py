import math
import unittest

from src.mixed_affine_candidate import prepare, step
from tools.experiment_m0r199_affine import DT, KINDS, audit, case, field, fixture


class Affine(unittest.TestCase):
    def setUp(self):
        args, self.p = fixture(8, 'mixed')
        self.st = prepare(*args)
        self.slope = (-.02, .05)
        self.u = field(self.p, self.slope, 'pulse')

    def test_affine_gradient_on_boundary_and_interior(self):
        for kind in KINDS:
            args, _ = fixture(8, kind)
            st = prepare(*args)
            h = [2+3*x-5*y for x, y in st.centers]
            for i, row in enumerate(st.weights):
                for k, value in ((1, 3), (2, -5)):
                    self.assertAlmostEqual(math.fsum((h[w[0]]-h[i])*w[k] for w in row),
                                           value, delta=1e-12)

    def test_equilibria_reversed_component(self):
        for m in ('lake','uniform'):
            case(self.st, self.p, self.slope, m)

    def test_exchanges_and_fresh_state(self):
        first = step(self.st, self.u, self.slope, 1.)
        self.assertLess(first[0], 1.)
        self.assertGreater(audit(self.st.mesh, self.u, self.slope, first)['exchanges'], 0)
        self.assertNotEqual(first, step(self.st, self.u, (0.,0.), 1.))
        self.assertEqual(first, step(self.st, self.u, self.slope, 1.))

    def test_receipt_tamper_detected(self):
        r = step(self.st, self.u, self.slope, DT)
        with self.assertRaises(AssertionError):
            audit(self.st.mesh, self.u, self.slope, (*r[:-1], (0., 0.)))
        altered = (*r[:3], r[3][::-1], *r[4:])
        with self.assertRaises(AssertionError):
            audit(self.st.mesh, self.u, self.slope, altered)

    def test_invalid_state_or_bound(self):
        for u, slope, limit in ((self.u[:-1], self.slope, DT), (self.u, (math.nan,0.), DT),
                                (self.u, self.slope, 0.), (self.u, self.slope, math.inf),
                                (((0.,0.,0.), *self.u[1:]), self.slope, DT)):
            with self.assertRaises(ValueError):
                step(self.st, u, slope, limit)
        for kwargs in (dict(g=0), dict(cfl=.36), dict(cfl=0)):
            with self.assertRaises(ValueError):
                step(self.st, self.u, self.slope, DT, **kwargs)

    def test_deficient_or_dry_vertex(self):
        with self.assertRaises(ValueError):
            prepare(1, 3, 500, set())
        with self.assertRaisesRegex(ValueError, 'wet face'):
            step(prepare(2, 2, 500, set()), ((.001,0.,0.), *((1.,0.,0.),)*3),
                 self.slope, DT)

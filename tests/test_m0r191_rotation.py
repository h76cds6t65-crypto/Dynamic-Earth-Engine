import math
import unittest
from tools.experiment_m0r191_rotation import Z, Y, case, stamp, image, front_samples, science


class Rotation(unittest.TestCase):
    def test_oracle(self):
        self.assertEqual(science()['cases'], 87)

    def test_rejected(self):
        q = case((0, 2000, 0, 2000), Z, 0.5)
        for i, x in ((0, dict(q[0], frame='local')), (1, (0, 2000, 0, 1)),
                     (2, {}), (3, '0'*64), (4, False), (5, (0, 0, 0)),
                     (6, float('nan')), (7, stamp(1)), (8, q[7])):
            with self.subTest(i=i), self.assertRaises(ValueError):
                image(*q[:i], x, *q[i+1:])
        with self.assertRaises(ValueError):
            image(*case((0, 10000, 0, 360000), Z, 0.))

    def test_split_keeps_one_stock(self):
        v = image(*case((0, 1000, 500, 359800), Z, 0.2))
        self.assertEqual(len(v['fragments']), 181)
        self.assertEqual(len(v['source']['rows']), 180)
        self.assertEqual(sum(r['cell'] == 8190 for r in v['source']['rows']), 1)
        self.assertEqual(sum(k == 8190 for k, _, _ in v['fragments']), 2)

    def test_seam_and_pole(self):
        v = image(*case((88000, 90000, 179000, 2000), Y, math.pi/4), shared=True)
        west, east = (f[2] for f in v['fragments'])
        self.assertEqual(west[0], east[2])
        self.assertEqual(len(set(west[6:]+east[6:])), 1)
        self.assertLess(math.dist(west[8], (1.,0.,0.)), 2e-12)

    def test_camera(self):
        v = image(*case((4000, 8000, 0, 2000), Z, 0.1))
        self.assertEqual(front_samples(v, (0., 0., -1.)), ())
        self.assertEqual(len(front_samples(v, Z)), 18)
        with self.assertRaises(ValueError):
            front_samples(v, (1., 1., 0.))

import unittest
from tools.experiment_m0r194_stencil import stencil, predict, probe, F


class Stencil(unittest.TestCase):
    def test_square_gradient(self):
        for k, (_, linear, midpoint) in predict(stencil(8, 'square',(4,3))):
            self.assertEqual(linear, midpoint)
            self.assertEqual(linear, (F(-981*4,50000),F(-981*3,50000)))

    def test_flat(self):
        for _, values in predict(stencil(8, 'mixed',(0,0))):
            self.assertEqual(values, ((0,0),)*3)

    def test_mirror(self):
        for kind in ('mixed','full'):
            a = predict(stencil(8,kind,(4,3)))
            b = predict(stencil(8,kind,(-4,-3)),integer=False)
            for (key, x), (other,y) in zip(a,b,strict=True):
                self.assertEqual(key,other)
                self.assertEqual(x,tuple(tuple(-v for v in p) for p in y))

    def test_two_steps(self):
        r = probe(8,'mixed',(4,3))['steps']
        self.assertEqual(r[0]['rows'], r[1]['rows'])
        self.assertLessEqual(r[0]['max_prediction_error'], 2e-12)

    def test_square_centroid_jump(self):
        row = stencil(8,'square',(4,0))[0][2]
        self.assertEqual(sorted(e[2] for e in row), [-24000,0,0,24000])
        self.assertEqual(sorted(e[3] for e in row), [-12000,0,0,12000])

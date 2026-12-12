import unittest
from src.radiation_candidate import Column


class Radiation(unittest.TestCase):
    def test_vacuum(self):
        self.assertEqual(Column((), .25).solve(100), ((), (), 75, 25, 0))

    def test_night(self):
        self.assertEqual(Column((1, 2), .5).solve(0), ((0, 0), (0, 0), 0, 0, 0))

    def test_transparent(self):
        self.assertEqual(Column((0, 0), 1).solve(100), ((0, 0), (0, 0), 0, 100, 0))

    def test_opaque(self):
        d, u, s, e, r = Column((100,), 1).solve(100)
        self.assertEqual(d, (100,))
        self.assertLess(e, 1e-80)
        self.assertLess(abs(r), 1e-10)

    def test_split(self):
        a = Column((2,), .7).solve(100)
        b = Column((.5, 1.5), .7).solve(100)
        for x, y in [(sum(a[0]), sum(b[0])), (sum(a[1]), sum(b[1])), (a[2], b[2]), (a[3], b[3])]:
            self.assertAlmostEqual(x, y, places=12)

    def test_rejections(self):
        for depths, a in [((-1,), 0), ((float('nan'),), 0), ((), 2), ([], 0), ((True,), 0)]:
            with self.assertRaises(ValueError): Column(depths, a)
        for e in [-1, float('inf'), True]:
            with self.assertRaises(ValueError): Column((), 0).solve(e)

    def test_prepared(self):
        c = Column((.000000000001, 1, 100), .8)
        p = c.prepare()
        for e in (0, 1, 100, 1e12):
            self.assertEqual(c.solve(e), p.solve(e))

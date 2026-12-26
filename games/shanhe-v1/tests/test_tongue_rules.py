import unittest

from src import tongue_rules_candidate as T


def run(x, s, n, school=0):
    for _ in range(n):
        x = T.tide(x, s, school)
    return x


class Tide(unittest.TestCase):
    def test_root(self):
        for x in (1, 7, 50, 250, 640, 999, 1000):
            self.assertAlmostEqual(T.root16(x, 5), (x / 1000) ** (5 / 16) * 1000, delta=1.5)

    def test_even_is_unstable(self):
        self.assertGreater(run(560, 500, 40), 900)
        self.assertLess(run(440, 500, 40), 100)

    def test_few_and_useless_melts(self):
        self.assertLess(run(100, 450, 20), 40)

    def test_few_but_useful_wins(self):
        self.assertGreater(run(80, 760, 40), 900)

    def test_same_status_more_people_wins(self):
        self.assertLess(run(120, 600, 40), 60)
        self.assertGreater(run(300, 600, 40), 800)

    def test_tip_falls_with_use(self):
        v = [T.tip(s) for s in range(300, 901, 50)]
        self.assertEqual(v, sorted(v, reverse=True))

    def test_nobody_never_grows(self):
        self.assertEqual(run(0, 950, 50), 0)
        self.assertEqual(run(1000, 50, 50), 1000)

    def test_school_is_faster(self):
        self.assertGreater(run(300, 750, 3, 900), run(300, 750, 3, 0))

    def test_kin_shifts_slower(self):
        self.assertLess(T.tide(300, 750, 500, True) - 300, T.tide(300, 750, 500) - 300)


class Use(unittest.TestCase):
    def test_court_ramps(self):
        self.assertLess(T.use(court=30), T.use(court=120))
        self.assertEqual(T.use(court=120), T.use(court=900))

    def test_big_native_beats_court(self):
        # 少數人統治、說的話出了官府沒人用：官府的話輸
        self.assertLess(T.status(T.use(court=200, reach=20), T.use(reach=980, book=True, trade=900)), 450)

    def test_majority_state_beats_village(self):
        self.assertGreater(T.status(T.use(court=200, reach=900, book=True), T.use(reach=60)), 700)


class Mix(unittest.TestCase):
    def test_people_counted_once(self):
        m = {1: 1000}
        for came, l in ((80, 2), (350, 3), (999, 2), (0, 4)):
            m = T.arrive(m, l, came)
            self.assertEqual(sum(m.values()), 1000)
        for _ in range(30):
            m = T.settle(m, 1, {1: 500, 2: 600, 3: 300})
            self.assertEqual(sum(m.values()), 1000)

    def test_arrival_capped(self):
        self.assertLess(T.arrive({1: 1000}, 2, 5000)[2], 270)

    def test_settlers_take_over_empty_land(self):
        m = {1: 1000}
        for _ in range(4):
            m = T.arrive(m, 2, 300)
        self.assertEqual(T.chief(m, 1), 2)

    def test_small_army_melts(self):
        m = T.arrive({1: 1000}, 2, 30)
        for _ in range(40):
            m = T.settle(m, 1, {1: T.use(reach=950, trade=900, book=True), 2: T.use(court=200, reach=50)})
        self.assertEqual(m, {1: 1000})

    def test_half_needed(self):
        self.assertEqual(T.chief({1: 500, 2: 500}, 1), 1)
        self.assertEqual(T.chief({1: 499, 2: 501}, 1), 2)
        self.assertEqual(T.chief({1: 400, 2: 450, 3: 150}, 1), 1)

    def test_repeatable(self):
        a = T.settle({1: 700, 2: 200, 3: 100}, 1, {2: 700, 3: 650}, 200)
        self.assertEqual(a, T.settle({3: 100, 2: 200, 1: 700}, 1, {3: 650, 2: 700}, 200))


class Audit(unittest.TestCase):
    def e(self, **k):
        return dict(dict(kind='come', year=0, lang=2, cause='land', ref=dict(via=3), share=80, since=0), **k)

    def test_good(self):
        self.assertEqual(T.audit([self.e(), self.e(kind='shift', year=300, share=510)]), [])

    def test_no_proof(self):
        self.assertTrue(T.audit([self.e(ref={})]))

    def test_shift_without_coming(self):
        self.assertTrue(T.audit([self.e(kind='shift', share=600)]))

    def test_shift_below_half(self):
        self.assertTrue(T.audit([self.e(), self.e(kind='shift', year=90, share=400)]))


if __name__ == '__main__':
    unittest.main()

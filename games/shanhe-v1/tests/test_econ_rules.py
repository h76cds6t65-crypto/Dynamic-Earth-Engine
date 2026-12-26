import random
import unittest

from src import econ_rules_candidate as E

DAY = 1000000


class Metal(unittest.TestCase):
    def test_dug_only(self):
        for m in ('金', '銀', '銅', '鐵'):
            self.assertEqual(E.tradable(m, {'bronze', 'iron'}), 'ok')

    def test_factory_made_is_not_money(self):
        self.assertEqual(E.tradable('鐵', {'bronze', 'iron', 'steam'}), 'made')
        self.assertEqual(E.tradable('鋁', {'steam'}), 'ok')
        self.assertEqual(E.tradable('鋁', {'steam', 'electric'}), 'made')
        self.assertEqual(E.tradable('金', {'steam', 'electric', 'net', 'star'}), 'made')

    def test_not_yet(self):
        self.assertIsNone(E.tradable('銀', set()))
        self.assertIsNone(E.tradable('鋁', {'iron'}))

    def test_iron_was_dearer_than_gold(self):
        self.assertGreater(E.cost('鐵', {'bronze'}), E.cost('金', {'bronze'}))
        self.assertLess(E.cost('鐵', {'bronze', 'iron'}), E.cost('銅', {'bronze', 'iron'}))

    def test_skill_makes_cheaper(self):
        T = ['bronze', 'iron', 'paper', 'ship', 'steam', 'electric', 'net']
        for m in E.METALS:
            v = [E.cost(m, set(T[:i])) for i in range(len(T) + 1)]
            v = [x for x in v if x is not None]
            self.assertEqual(v, sorted(v, reverse=True), m)

    def test_far_is_dearer(self):
        self.assertEqual(E.worth('錫', {'bronze'}, 1000), 2 * E.worth('錫', {'bronze'}, 0))

    def test_rate_goes_both_ways(self):
        sheep, shell = E.GOODS['羊']['day'], E.GOODS['貝']['day']
        silver = E.worth('銀', {'bronze', 'iron'}, 0)
        self.assertEqual(E.swap_rate(1, sheep, shell), 10000)
        a = E.swap_rate(100, sheep, silver)
        self.assertAlmostEqual(E.swap_rate(a, silver, shell) / 1000 / 1000, 1000, delta=10)      # 一百隻羊換成銀，再換成貝，還是一千串


class Money(unittest.TestCase):
    def test_what_others_take_matters_most(self):
        self.assertGreater(E.appeal('穗', 800), E.appeal('貝', 0))

    def test_own_produce_is_less_rare(self):
        self.assertLess(E.fit('鹽', True), E.fit('鹽'))

    def test_silver_beats_gold_for_trade(self):
        t = {'bronze', 'iron'}
        self.assertGreater(E.appeal('銀', 0, value=E.cost('銀', t)), E.appeal('金', 0, value=E.cost('金', t)))

    def test_copper_beats_silver_for_small_coin(self):
        t = {'bronze', 'iron'}
        self.assertGreater(E.appeal('銅', 0, value=E.cost('銅', t), coin=True), E.appeal('銀', 0, value=E.cost('銀', t), coin=True))

    def test_no_needless_change(self):
        self.assertEqual(E.pick({'貝': 900, '鹽': 1000}, '貝'), '貝')
        self.assertEqual(E.pick({'貝': 900, '鹽': 1060}, '貝'), '鹽')
        self.assertEqual(E.pick({'鹽': 100}, '貝'), '鹽')
        self.assertEqual(E.pick({}, '貝'), '貝')


class Stage(unittest.TestCase):
    def test_no_money_is_fine(self):
        self.assertEqual(E.reach(400, 2)[0], 1)

    def test_ladder(self):
        k = dict(metal='銅', by='r1', bronze=True, iron=True, script=True, paper=True, ship=True, net=True)
        self.assertEqual([E.reach(x, 9, **k)[0] for x in E.LOADS], list(range(8)))

    def test_what_is_missing(self):
        self.assertEqual(E.reach(10 ** 9, 9, metal='銅', bronze=True, iron=True)[0], 3)
        self.assertEqual(E.reach(10 ** 9, 9, metal='銅', by='l1', bronze=True)[0], 3)
        self.assertEqual(E.reach(10 ** 9, 9)[0], 2)

    def test_paper_does_not_need_metal(self):
        self.assertEqual(E.reach(10 ** 9, 9, None, 'r1', script=True, paper=True, ship=True, iron=True)[0], 6)

    def test_three_generations(self):
        s, log = E.fresh(0), []
        for y in range(0, 301, 30):
            s, e = E.step(s, y, 2, 700, dict(via=1, loads=700, groups=4))
            if e:
                log.append(e)
        self.assertEqual([(e['year'], e['to']) for e in log], [(90, 1), (180, 2)])
        self.assertEqual(E.audit(log), [])

    def test_broken_reason_restarts(self):
        s = E.fresh(0)
        for y, can in ((0, 1), (30, 1), (60, 0), (90, 1), (120, 1), (150, 1)):
            s, e = E.step(s, y, can, 100, dict(via=1, loads=100))
            self.assertIsNone(e)
        self.assertIsNotNone(E.step(s, 180, 1, 100, dict(via=1, loads=100))[1])

    def test_slides_back(self):
        s = dict(stage=4, at=0, up=None, down=None)
        for y in (300, 330, 360):
            s, e = E.step(s, y, 3, 50000, {}, '作保的國家或聯盟')
            self.assertIsNone(e)
        s, e = E.step(s, 390, 3, 50000, {}, '作保的國家或聯盟')
        self.assertEqual((e['to'], e['cause']), (3, 'lost'))

    def test_small_dip_is_ignored(self):
        s = dict(stage=3, at=0, up=None, down=None)
        for y in range(300, 900, 30):
            s, e = E.step(s, y, 2, E.LOADS[3] * 6 // 10, {}, '貨不夠多')
            self.assertIsNone(e)


class Pay(unittest.TestCase):
    def test_never_makes_metal(self):
        R = random.Random(3)
        for _ in range(300):
            st = {m: R.randrange(0, 10 ** R.randrange(1, 9)) for m in E.METALS}
            w = {m: R.randrange(1, 10 ** 9) for m in E.METALS}
            owes = {k: R.randrange(-5, 10 ** R.randrange(1, 15)) for k in range(6)}
            out = E.pay(st, owes, w)
            for m in st:
                self.assertLessEqual(sum(d.get(m, 0) for d in out.values()), st[m] * E.P['BUDGET'] // 1000)
            self.assertLessEqual(sum(q * w[m] for d in out.values() for m, q in d.items()), sum(x for x in owes.values() if x > 0))

    def test_poor_pays_in_proportion(self):
        out = E.pay({'銅': 100000}, {1: 10 ** 15, 2: 3 * 10 ** 15}, {'銅': DAY})
        self.assertAlmostEqual(out[2]['銅'] / out[1]['銅'], 3, delta=.01)

    def test_nothing_to_pay_with(self):
        self.assertEqual(E.pay({}, {1: 5}, {}), {})

    def test_closed(self):
        self.assertTrue(E.closed({'銅': 5}, {'銅': 10}, {'銅': 3}, {'銅': 12}))
        self.assertFalse(E.closed({}, {'銅': 10}, {}, {'銅': 11}))


class League(unittest.TestCase):
    def test_binds(self):
        self.assertEqual(E.binds(300), 'trade')
        self.assertIsNone(E.binds(180))
        self.assertEqual(E.binds(180, True), 'guard')

    def test_conquered_leave_when_weak(self):
        self.assertTrue(E.stays('war', 50, 3000))
        self.assertFalse(E.stays('war', 50, 1200))
        self.assertTrue(E.stays('war', 400, 1200))      # 往來已經綁在一起，不走了
        self.assertFalse(E.stays('trade', 60, 9000))

    def test_better_arms_count(self):
        self.assertTrue(E.beats(E.strength(9000, {'iron'}), E.strength(6000, set())))
        self.assertFalse(E.beats(E.strength(9000, {'iron'}), E.strength(9000, {'iron'})))

    def test_room_grows(self):
        v = [E.room(), E.room(True), E.room(True, True), E.room(True, True, True)]
        self.assertEqual(v, sorted(v))

    def test_big_mixed_league_breaks_sooner(self):
        n = lambda m, f: sum(E.feud(300, m, f, d) for d in range(1000))
        self.assertLess(n(3, 1), n(10, 1))
        self.assertLess(n(6, 1), n(6, 3))
        self.assertFalse(E.feud(60, 14, 3, 0))      # 頭三代不會散

    def test_rivals(self):
        self.assertFalse(E.rivals(3, 100, 100))
        self.assertTrue(E.rivals(6, 90, 100))


class Grow(unittest.TestCase):
    def test_handy_place_grows(self):
        self.assertGreater(E.aim(4000, 3), 1000)
        self.assertLess(E.aim(300, 3), 1000)
        self.assertEqual(E.aim(1000, 5), 1000)

    def test_trade_matters_more_later(self):
        v = [E.aim(3000, s) for s in range(8)]
        self.assertEqual(v, sorted(v))
        self.assertEqual(v[0], 1000)

    def test_bounded(self):
        self.assertEqual(E.aim(10 ** 9, 7), E.P['MOST'])
        self.assertEqual(E.aim(10 ** 9, 7, True), E.P['RAIL'])
        self.assertGreaterEqual(E.aim(1, 7), E.P['LEAST'])

    def test_slow(self):
        self.assertLess(E.grow(1000, 3200) - 1000, 200)


if __name__ == '__main__':
    unittest.main()

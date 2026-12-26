import math
import random
import unittest

from src import disaster_rules_candidate as R

BRICK = {'brick', 'water', 'write'}
NOW = BRICK | {'frame', 'ship', 'steam', 'rail', 'electric', 'net', 'paper'}


class Size(unittest.TestCase):
    def test_lg(self):
        for n in (1, 2, 3, 7, 225, 10225, 999999, 2 ** 40 + 5):
            self.assertAlmostEqual(R.lg(n), 1000 * math.log2(n), delta=2)

    def test_shake_fades(self):
        a = [R.shake(75, d) for d in (0, 10, 30, 80, 200, 600)]
        self.assertEqual(a, sorted(a, reverse=True))
        self.assertGreater(R.shake(80, 20), R.shake(70, 20))

    def test_rupture(self):
        self.assertLess(R.rupture(60), 15)
        self.assertTrue(180 <= R.rupture(80) <= 200)
        self.assertEqual([R.rupture(m) for m in range(60, 91)], sorted(R.rupture(m) for m in range(60, 91)))

    def test_small_quake_no_wave(self):
        self.assertEqual(R.runup(74, 0), 0)
        self.assertGreater(R.runup(90, 100), R.runup(90, 1500))

    def test_shallow_sea_piles_up(self):
        self.assertGreater(R.surge(115, 900), R.surge(115, 100))

    def test_ash(self):
        self.assertEqual(R.ash(5, 200), 0)
        self.assertGreater(R.ash(7, 200), R.ash(6, 200))

    def test_only_big_eruptions_chill(self):
        self.assertEqual(R.chill(5, 1000), 0)
        self.assertGreater(R.chill(7, 900), R.chill(7, 100))

    def test_half_dry_land_suffers_most(self):
        self.assertGreater(R.dry(2, 1000, 450), R.dry(2, 1000, 950))


class Shield(unittest.TestCase):
    def test_what_the_house_is_made_of(self):
        a = [R.crush(950, BRICK | {k}) for k in ('earth', 'none', 'wood')]
        self.assertEqual(a, sorted(a, reverse=True))
        self.assertGreater(a[0], 3 * a[1])
        self.assertGreater(a[1], R.crush(950, set()))

    def test_town_burns(self):
        self.assertGreater(R.blaze(900, 1000, BRICK), R.blaze(900, 100, BRICK))
        self.assertEqual(R.blaze(700, 1000, BRICK), 0)

    def test_high_tide(self):
        self.assertGreater(R.surge(110, 900, 200), R.surge(110, 900))
        self.assertEqual(R.surge(30, 900, 200), 0)

    def test_two_metres_more_water_kills_six_times(self):
        self.assertGreater(R.drown(800, 1000, set()), 5 * R.drown(600, 1000, set()))

    def test_code_saves(self):
        self.assertLess(R.crush(950, NOW) * 20, R.crush(950, BRICK))

    def test_warning_hundredfold(self):
        a, b = R.drown(900, 1000, BRICK), R.drown(900, 1000, NOW)
        self.assertGreaterEqual(a, 20 * b)

    def test_best_guard_only(self):
        self.assertEqual(R.guard('plague', NOW), (6, 'gene'))
        self.assertEqual(R.guard('plague', set()), (1000, None))
        self.assertEqual(R.guard('flood', {'water'}), (700, 'dyke'))

    def test_solar_has_no_old_guard(self):
        self.assertEqual(R.guard('solar', NOW), (1000, None))
        self.assertEqual(R.outage(900, BRICK), 0)
        self.assertGreater(R.outage(900, NOW), 0)

    def test_rich_lose_more_goods(self):
        self.assertGreater(R.damage(200, NOW), R.damage(200, BRICK))


class Hunger(unittest.TestCase):
    def test_store_first(self):
        self.assertEqual(R.hunger(500, 1, 600, 0), (0, 0, 0))

    def test_two_bad_years_are_more_than_twice_as_bad(self):
        a, b, c = (R.hunger(600, y, 100, 0)[1] for y in (1, 2, 3))
        self.assertGreater(b, 2 * a)
        self.assertLess(c - b, b)

    def test_haul_helps(self):
        self.assertLess(R.hunger(600, 3, 200, 300)[1], R.hunger(600, 3, 200, 0)[1])

    def test_neighbours_in_trouble_cannot_help(self):
        self.assertGreater(R.haul(60000, 200000, BRICK, 900), R.haul(60000, 200000, BRICK, 100))

    def test_aid_from_far_away(self):
        self.assertEqual(R.haul(0, 1000, set(), 1000, 240), 240)

    def test_rail(self):
        self.assertGreater(R.haul(30000, 300000, BRICK | {'rail'}, 800), R.haul(30000, 300000, BRICK, 800))

    def test_state_needs_writing(self):
        self.assertEqual(R.store(set(), True, False), R.store(set(), False, False))
        self.assertGreater(R.store(BRICK, True, False), R.store(BRICK, False, False))

    def test_cap(self):
        self.assertEqual(R.hunger(1000, 20, 0, 0)[1], R.P['WORST'] * 100)


class Sick(unittest.TestCase):
    def test_new_disease(self):
        self.assertGreater(R.sick(True, 1000, 0, set()), 4 * R.sick(False, 1000, 0, set()))

    def test_immunity_fades(self):
        a = [R.fade(700, y) for y in range(0, 400, 10)]
        self.assertEqual(a[0], 700)
        self.assertEqual(a, sorted(a, reverse=True))
        self.assertAlmostEqual(R.fade(700, 60), 350, delta=5)


class Chain(unittest.TestCase):
    def test_wave_needs_sea(self):
        self.assertIn('wave', R.follow('quake', mag=85, sea=True, depth=20))
        self.assertNotIn('wave', R.follow('quake', mag=85, sea=False, depth=20))
        self.assertNotIn('wave', R.follow('quake', mag=85, sea=True, depth=200))

    def test_hut_villages_do_not_burn_down(self):
        self.assertNotIn('fire', R.follow('quake', mag=75, level=950, tech=set()))
        self.assertIn('fire', R.follow('quake', mag=75, level=950, tech=BRICK))

    def test_no_marsh_no_locust(self):
        self.assertEqual(R.follow('drought', years=3), [])
        self.assertEqual(R.follow('drought', years=3, marsh=True), ['locust'])

    def test_wave_cannot_start_alone(self):
        self.assertFalse(R.leads('wave', None))
        self.assertTrue(R.leads('flood', None))
        self.assertTrue(R.leads('flood', 'storm'))
        self.assertFalse(R.leads('quake', 'storm'))


class People(unittest.TestCase):
    def test_die_once(self):
        left, o = R.toll(1000, [('quake', 50000), ('wave', 50000), ('fire', 100000)])
        self.assertEqual((left, o), (0, {'quake': 500, 'wave': 250, 'fire': 250}))

    def test_nobody_vanishes(self):
        r = random.Random(3)
        for _ in range(3000):
            n = r.randrange(1, 10 ** 6)
            left, o = R.toll(n, [(k, r.randrange(0, 100001)) for k in 'abc'])
            self.assertEqual(left + sum(o.values()), n)

    def test_ninety_people_fifty_beds(self):
        got, out = R.shelter(90, [('學校', 50)])
        self.assertEqual((got, out), ({'學校': 50}, 40))

    def test_resend(self):
        b = R.Book()
        self.assertEqual(b.post('e1', 3, 40), 40)
        self.assertEqual(b.post('e1', 3, 40), 0)
        with self.assertRaises(ValueError):
            b.post('e1', 3, 41)

    def test_heal(self):
        self.assertEqual(R.heal(1000, 100, 0), 1000)
        a = [R.heal(600, y, 500) for y in range(0, 300, 10)]
        self.assertEqual(a, sorted(a))
        self.assertGreater(R.heal(600, 60, 1000), R.heal(600, 60, 0))
        self.assertGreaterEqual(R.heal(600, 200, 500), 940)
        self.assertLessEqual(R.heal(1080, 100, 0), 1080)


class River(unittest.TestCase):
    def test_silt_and_plough(self):
        self.assertGreater(R.levee(1, 3, 1000), 3 * R.levee(1, 3, 0))
        self.assertGreater(R.levee(1, 3, 500), R.levee(1, 1, 500))


    def test_nobody_mends_the_bank(self):
        self.assertGreater(R.levee(1, 3, 500, 200), R.levee(1, 3, 500, 1000))


class Trade(unittest.TestCase):
    def test_cut(self):
        self.assertEqual(R.cut('quake', 0), 0)
        self.assertEqual(R.cut('slide', 5000), 900)
        self.assertEqual(set(R.CUT), set(R.KINDS))

    def test_trade_mends_before_people_do(self):
        self.assertGreater(R.mend(500, 20, 500), R.heal(500, 20, 500))
        self.assertGreater(R.mend(500, 20, 1000), R.mend(500, 20, 0))


class State(unittest.TestCase):
    def test_income(self):
        self.assertEqual(R.income(1000, 1000, 1000), 1000)
        self.assertEqual(R.income(1000, 1000, 0), 600)
        self.assertEqual(R.income(500, 1000, 1000), 500)

    def test_purse_has_both_ends(self):
        self.assertEqual(R.purse(0, 1000, 1000), R.P['POT'])
        self.assertEqual(R.purse(0, 0, 1000), -R.P['DEBT'])

    def test_empty_purse_feeds_nobody(self):
        self.assertEqual(R.relief(0, 900, 100), (0, 0))
        self.assertEqual(R.relief(1000, 200, 100), (0, 0))
        self.assertEqual(R.relief(1000, 900, 100), (1000, 500))
        self.assertEqual(R.relief(250, 900, 100), (500, 250))

    def test_unfed_people_are_angry(self):
        self.assertGreater(R.anger(20, 200), R.anger(20, 0))
        self.assertLessEqual(R.anger(1000, 9000), 450)

    def test_calm_returns(self):
        o = 300
        for _ in range(60):
            o = R.calm(o, 0, 100)
        self.assertGreater(o, R.P['TRUST'] - 10)
        self.assertLess(R.calm(800, 200, -1000), R.calm(800, 0, 100))

    def test_topple(self):
        self.assertGreater(R.topple(300, 50), 4 * R.topple(850, 50))
        self.assertGreater(R.topple(700, 300), R.topple(700, 10))
        self.assertLess(R.topple(700, 100, True), R.topple(700, 100))

    def test_ruin(self):
        self.assertLess(R.ruin(800, 999)[0], 5)
        self.assertGreater(R.ruin(100, 500)[0], R.ruin(500, 500)[0])
        self.assertGreater(R.ruin(100, 500)[1], R.ruin(500, 500)[1])


class Audit(unittest.TestCase):
    def log(self):
        return [dict(kind='quake', year=10, ref=dict(mag=84), hit=[(1, 100, 5, 0, 95)]),
                {'kind': 'wave', 'year': 10, 'ref': dict(mag=84), 'from': 0, 'hit': [(1, 95, 5, 10, 80)]}]

    def test_clean(self):
        self.assertEqual(R.audit(self.log()), [])

    def test_faults(self):
        for i, k, v, m in ((1, 'from', None, '沒有原因'), (0, 'ref', {}, '沒有憑據'), (0, 'kind', 'x', '不認得的災害'), (1, 'kind', 'locust', '這種災害不會引發它'),
                           (0, 'hit', [(1, 100, 5, 0, 94)], '人數沒有對上'), (1, 'year', 9, '原因在後面')):
            g = self.log()
            g[i] = dict(g[i], **{k: v})
            if k == 'kind' and v == 'locust':
                g[i]['ref'] = dict(years=1)
            self.assertIn((i, m), R.audit(g))


if __name__ == '__main__':
    unittest.main()

import unittest
from src import ledger_rules_candidate as L

SYS = {
    '疊橫畫': dict(kind='mult', base=10, bare=1),
    '點和槓': dict(kind='add', signs=[[1, '點'], [5, '槓'], [20, '圈'], [100, '雙圈'], [400, '葉'], [8000, '花']]),
    '繩結': dict(kind='place', base=10),
    '泥丸印': dict(kind='add', signs=[[1, '錐'], [10, '丸'], [60, '大錐'], [600, '大錐帶丸'], [3600, '大丸']]),
    '刻痕': dict(kind='add', signs=[[1, '劃'], [5, '叉口'], [10, '叉'], [50, '叉劃'], [100, '框'], [500, '半框'], [1000, '滿框']]),
    '位值和零': dict(kind='place', base=10, digits=1, zero=1),
}
MANY = dict(cause='many', ref=dict(loads=400))


def run(s, start, stop, cands, step=30):
    """每隔一段時間重給一次同樣的理由，回傳狀態和全部紀錄。"""
    log = []
    for y in range(start, stop + 1, step):
        s, e = L.step(s, y, cands)
        if e:
            log.append(e)
    return s, log


class Table(unittest.TestCase):
    def test_every_cause_names_its_proof(self):
        for k, (name, to, need) in L.CAUSES.items():
            self.assertTrue(name and need, k)
            self.assertIn(to, (None, 0, 1, 2, 3, 4))
        self.assertEqual(set(L.ORDER), set(L.CAUSES))

    def test_thresholds_only_go_up(self):
        self.assertEqual(list(L.P['LOADS']), sorted(set(L.P['LOADS'])))
        self.assertEqual(len(L.STAGES), len(L.P['LOADS']) + 1)


class Wants(unittest.TestCase):
    def test_little_trade_needs_no_record(self):
        self.assertIsNone(L.wants(0, 299, 9, 9))
        self.assertEqual(L.wants(0, 300, 1, 1), 'many')

    def test_goods_are_named_only_when_there_are_several(self):
        self.assertIsNone(L.wants(1, 5000, 2, 9))
        self.assertEqual(L.wants(1, 900, 3, 1), 'kinds')

    def test_owners_are_marked_only_when_many_groups_meet(self):
        self.assertIsNone(L.wants(2, 9000, 9, 2))
        self.assertEqual(L.wants(2, 2000, 3, 3), 'strangers')

    def test_own_trade_alone_never_asks_for_writing(self):
        self.assertIsNone(L.wants(3, 10**6, 99, 99))


class Coins(unittest.TestCase):
    OK = dict(stage=3, since=-2000, year=-1700, loads=5000, tongue=0, groups=9, store=True)

    def test_all_conditions_together(self):
        self.assertTrue(L.coins(**self.OK))
        self.assertTrue(L.coins(**{**self.OK, 'groups': 3, 'tongue': 200}))

    def test_each_condition_is_needed(self):
        for k, v in dict(stage=2, year=-1900, loads=3999, groups=7, store=False).items():
            self.assertFalse(L.coins(**{**self.OK, k: v}), k)


class Step(unittest.TestCase):
    def test_reason_must_hold_three_generations(self):
        s, log = run(L.fresh(-4000), -4000, -3940, [MANY])
        self.assertEqual((s['stage'], log), (0, []))
        s, log = run(L.fresh(-4000), -4000, -3910, [MANY])
        self.assertEqual(s['stage'], 1)
        self.assertEqual(log[0]['since'], -4000)

    def test_a_break_starts_the_count_again(self):
        s = L.fresh(-4000)
        s, _ = L.step(s, -4000, [MANY])
        s, _ = L.step(s, -3940, [])
        s, e = L.step(s, -3910, [MANY])
        self.assertIsNone(e)
        self.assertEqual(s['wait'], {'many': -3910})

    def test_missing_proof_is_not_zero_and_is_ignored(self):
        s, log = run(L.fresh(0), 0, 600, [dict(cause='many', ref={})])
        self.assertEqual((s['stage'], log), (0, []))
        s, log = run(L.fresh(0), 0, 90, [dict(cause='many', ref=dict(loads=0))])
        self.assertEqual(len(log), 1)

    def test_unknown_cause_is_ignored(self):
        self.assertEqual(run(L.fresh(0), 0, 600, [dict(cause='magic', ref=dict(loads=1))])[1], [])

    def test_steps_cannot_be_skipped(self):
        s, log = run(L.fresh(0), 0, 600, [dict(cause='strangers', ref=dict(groups=9))])
        self.assertEqual((s['stage'], log), (0, []))

    def test_copying_goes_one_step_and_stops_before_writing(self):
        s, log = run(L.fresh(0), 0, 3000, [dict(cause='copy', ref=dict(via=7))])
        self.assertEqual(s['stage'], 3)
        self.assertEqual([e['to'] for e in log], [1, 2, 3])

    def test_writing_may_arrive_from_outside_at_any_step(self):
        s, log = run(L.fresh(0), 0, 90, [dict(cause='faith', ref=dict(via=7))])
        self.assertEqual((log[0]['old'], log[0]['to']), (0, 4))

    def test_writing_is_the_end(self):
        s = dict(stage=4, at=0, wait={})
        self.assertEqual(run(s, 0, 3000, [dict(cause='fade', ref=dict(loads=1))]), (s, []))

    def test_fading_goes_back_one_step(self):
        s, log = run(dict(stage=2, at=0, wait={}), 0, 90, [dict(cause='fade', ref=dict(loads=50))])
        self.assertEqual((s['stage'], log[0]['to']), (1, 1))

    def test_more_makes_it_slower(self):
        slow = dict(MANY, more=60)
        self.assertEqual(run(L.fresh(0), 0, 120, [slow])[1], [])
        self.assertEqual(run(L.fresh(0), 0, 150, [slow])[1][0]['year'], 150)

    def test_input_is_not_changed_and_result_repeats(self):
        s = L.fresh(0)
        a = L.step(s, 0, [MANY])
        self.assertEqual(s, L.fresh(0))
        self.assertEqual(a, L.step(s, 0, [MANY]))


class Audit(unittest.TestCase):
    def good(self):
        return run(L.fresh(0), 0, 3000, [dict(cause='copy', ref=dict(via=7))])[1]

    def test_clean_log(self):
        self.assertEqual(L.audit(self.good()), [])

    def test_finds_each_fault(self):
        for k, v, m in (('ref', {}, '沒有憑據'), ('cause', 'x', '不認得的原因'), ('old', 2, '接不上')):
            g = self.good()
            g[0][k] = v
            self.assertIn((0, m), L.audit(g))
        g = self.good()
        g[1]['year'] = g[0]['year'] + 30
        self.assertIn((1, '改得太密'), L.audit(g))
        g = self.good()
        g[0]['since'] = g[0]['year'] - 60
        self.assertIn((0, '不滿三代'), L.audit(g))


class Numbers(unittest.TestCase):
    def test_every_system_reads_back(self):
        for k, s in SYS.items():
            for n in list(range(1, 2200)) + [3599, 3600, 7999, 9999]:
                self.assertEqual(L.value(L.numeral(n, s), s), n, (k, n))

    def test_no_two_numbers_look_the_same(self):
        for k, s in SYS.items():
            z = [tuple(L.numeral(n, s)) for n in range(1, 2200)]
            self.assertEqual(len(set(z)), len(z), k)

    def test_nothing_has_no_sign_until_zero_exists(self):
        for k, s in SYS.items():
            self.assertEqual(L.numeral(0, s), [('0', 1)] if s.get('zero') else [], k)

    def test_known_shapes(self):
        self.assertEqual(L.numeral(3, SYS['疊橫畫']), [('d3', 1)])
        self.assertEqual(L.numeral(108, SYS['疊橫畫']), [('u2', 1), ('d8', 1)])
        self.assertEqual(L.numeral(108, SYS['刻痕']), [('框', 1), ('叉口', 1), ('劃', 3)])
        self.assertEqual(L.numeral(108, SYS['泥丸印']), [('大錐', 1), ('丸', 4), ('錐', 8)])
        self.assertEqual(L.numeral(108, SYS['點和槓']), [('雙圈', 1), ('槓', 1), ('點', 3)])
        self.assertEqual(L.numeral(108, SYS['繩結']), [('k', 1), ('k', 0), ('k', 8)])

    def test_place_value_needs_the_fewest_signs(self):
        for n in (88, 999, 1082, 3888):
            self.assertEqual(L.ink(L.numeral(n, SYS['位值和零'])), len(str(n)))
            self.assertLess(L.ink(L.numeral(n, SYS['位值和零'])), L.ink(L.numeral(n, SYS['泥丸印'])))


if __name__ == '__main__':
    unittest.main()

"""傳說、信仰、文化規則的測試。不需要引擎：PYTHONPATH=. python -m unittest tests.test_lore_rules -v"""
import unittest

from src import lore_rules_candidate as L

W, N, S, C, PL, T, D = range(7)


def c(part, to, cause, more=0, **ref):
    return dict(part=part, to=to, cause=cause, ref=ref, more=more)


def run(s, born, years, cands):
    log = []
    for y in years:
        s, e = L.step(s, born, y, cands)
        log += e
    return s, log


class Living(unittest.TestCase):
    def test_nothing_changes_while_witnesses_live(self):
        s, log = run(L.fresh(), 0, range(0, 90, 10), [c(S, 1, 'dim', gone=0), c(W, 3, 'saint', realm=1)])
        self.assertEqual((s['v'], log), ([0] * 7, []))

    def test_slow_change_needs_three_more_generations(self):
        s, log = run(L.fresh(), 0, range(90, 180, 10), [c(T, 1, 'dim', gone=90)])
        self.assertEqual(log, [])
        s, log = L.step(s, 0, 180, [c(T, 1, 'dim', gone=90)])
        self.assertEqual([(e['year'], e['part'], e['to']) for e in log], [(180, T, 1)])

    def test_extra_wait_is_added(self):
        _, log = run(L.fresh(), 0, range(90, 400, 10), [c(T, 1, 'dim', more=100, gone=90)])
        self.assertEqual(log[0]['year'], 280)

    def test_broken_pressure_starts_over(self):
        x = [c(T, 1, 'dim', gone=90)]
        s, _ = run(L.fresh(), 0, range(90, 170, 10), x)
        s, _ = L.step(s, 0, 170, [])
        _, log = run(s, 0, range(180, 280, 10), x)
        self.assertEqual(log[0]['year'], 270)


class Causes(unittest.TestCase):
    def test_no_evidence_no_change(self):
        _, log = run(L.fresh(), 0, range(90, 900, 30), [dict(part=N, to=1, cause='worn', ref=dict(x='a'))])
        self.assertEqual(log, [])

    def test_unknown_cause_is_ignored(self):
        _, log = run(L.fresh(), 0, range(90, 900, 30), [c(N, 1, 'because')])
        self.assertEqual(log, [])

    def test_every_cause_names_its_evidence(self):
        self.assertTrue(all(v[2] for v in L.CAUSES.values()))
        self.assertEqual({k for k, v in L.CAUSES.items() if v[1]}, set(L.ORDER))

    def test_one_slow_change_at_a_time(self):
        _, log = run(L.fresh(), 0, range(90, 400, 10), [c(T, 1, 'dim', gone=1), c(S, 1, 'grow', gone=1)])
        y = [e['year'] for e in log]
        self.assertEqual(len(y), 2)
        self.assertGreaterEqual(y[1] - y[0], 90)

    def test_big_event_is_immediate_but_small(self):
        _, log = L.step(L.fresh([1, 0, 0, 0, 0, 0, 0]), 0, 200, [c(N, 1, 'told', old=1, new=2), c(S, 1, 'told', old=1, new=2), c(D, 1, 'told', old=1, new=2)])
        self.assertEqual(len(log), L.P['BIG'])

    def test_big_events_need_rest(self):
        s, _ = L.step(L.fresh(), 0, 200, [c(N, 1, 'told', old=1, new=2)])
        _, log = L.step(s, 0, 230, [c(W, 1, 'saint', realm=1)])
        self.assertEqual(log, [])

    def test_no_instant_god(self):
        _, log = L.step(L.fresh(), 0, 500, [c(W, 3, 'saint', realm=1)])
        self.assertEqual(log, [])
        _, log = L.step(L.fresh(), 0, 500, [c(W, 2, 'saint', realm=1)])
        self.assertEqual(log[0]['to'], 2)
        _, log = L.step(L.fresh([2, 0, 0, 0, 0, 0, 0]), 0, 500, [c(W, 3, 'saint', realm=1)])
        self.assertEqual(log[0]['to'], 3)

    def test_neighbours_cannot_skip_steps_either(self):
        _, log = run(L.fresh(), 0, range(90, 900, 30), [c(W, 3, 'learn', via=4)])
        self.assertEqual(log, [])

    def test_dig_may_restore_the_year(self):
        _, log = L.step(L.fresh([3, 0, 2, 2, 1, 2, 0]), 0, 1900, [c(T, 0, 'dig', event='x'), c(PL, 0, 'dig', event='x')])
        self.assertEqual({e['part'] for e in log}, {T, PL})

    def test_input_state_is_not_modified(self):
        s = L.fresh()
        L.step(s, 0, 500, [c(N, 1, 'told', old=1, new=2)])
        self.assertEqual(s, L.fresh())


class Speech(unittest.TestCase):
    def test_understood_speech_never_becomes_legend(self):
        for k, p in (('blur', D), ('awe', C), ('root', W)):
            _, log = run(L.fresh([1, 0, 0, 0, 0, 0, 0]), 0, range(90, 3000, 30), [c(p, 2 if p == W else 1, k, drift=L.P['CLEAR'] - 1, god=0, kin=0)])
            self.assertEqual(log, [], k)

    def test_changed_speech_does(self):
        s, log = run(L.fresh(), 0, range(90, 900, 30), [c(C, 1, 'awe', drift=L.P['CLEAR'], god=0)])
        self.assertEqual((len(log), L.level(s['v'])), (1, 2))

    def test_more_change_less_waiting(self):
        w = [L.patience(600, d) for d in (150, 300, 600, 900)]
        self.assertEqual(w, [1200, 600, 300, 200])


class Levels(unittest.TestCase):
    def test_age_alone_never_makes_a_legend(self):
        s, log = run(L.fresh(), 0, range(0, 9000, 30), [])
        self.assertEqual((L.level(s['v']), log), (0, []))

    def test_order(self):
        self.assertEqual([L.level(v) for v in ([0] * 7, [1, 0, 1, 0, 0, 1, 0], [2, 0, 0, 0, 0, 0, 0], [1, 2, 0, 0, 0, 0, 0], [3, 0, 0, 0, 0, 0, 0], [2, 0, 0, 1, 0, 2, 0], [4, 0, 0, 0, 0, 0, 0])], [0, 1, 2, 2, 3, 3, 3])

    def test_place_and_year_alone_are_not_legend(self):
        self.assertEqual(L.level([1, 1, 1, 0, 1, 1, 0]), 1)


class Audit(unittest.TestCase):
    def test_clean_log_replays(self):
        s, log = run(L.fresh(), 0, range(0, 900, 30), [c(T, 1, 'dim', gone=1), c(S, 1, 'grow', gone=1), c(N, 1, 'worn', x='a', y='b')])
        self.assertEqual(L.audit(0, [0] * 7, log), ([], s['v']))

    def test_tampering_is_found(self):
        _, log = run(L.fresh(), 0, range(0, 900, 30), [c(T, 1, 'dim', gone=1), c(S, 1, 'grow', gone=1)])
        bad = [dict(log[0], year=60, since=0)] + log[1:]
        self.assertTrue(L.audit(0, [0] * 7, bad)[0])
        self.assertTrue(L.audit(0, [0] * 7, [dict(log[0], ref={})])[0])
        self.assertTrue(L.audit(0, [0] * 7, [dict(log[0], part=W, old=0, to=3)])[0])


class Faith(unittest.TestCase):
    def test_total_is_kept(self):
        s = [90000, 6000, 4000]
        for y in (7, 10, 30, 95, 200):
            s = L.turn(s, [100, 500, 300], y)
            self.assertEqual(sum(s), L.WHOLE)
            self.assertTrue(min(s) >= 0)

    def test_equal_pull_changes_nothing(self):
        self.assertEqual(L.turn([70000, 30000], [400, 400], 900), [70000, 30000])

    def test_majority_takes_generations(self):
        s, y = [98000, 2000], 0
        while s[1] < 50000:
            s = L.turn(s, [0, 5000], 30)
            y += 30
        self.assertGreaterEqual(y, 120)
        self.assertGreaterEqual(y * L.P['MOVE'] // L.P['GEN'], 48000)

    def test_absent_faith_does_not_appear(self):
        self.assertEqual(L.turn([100000, 0], [0, 900], 3000), [100000, 0])


def nm(name='舊名'):
    return dict(name=name, last=None, since={})


def call(s, years, cands, size=0):
    log = []
    for y in years:
        s, e = L.rename(s, y, cands, size)
        log += [e] if e else []
    return s, log


SH = [dict(name='河路陂', cause='shrine', ref=dict(tale=0, since=0), more=0)]


class Places(unittest.TestCase):
    def test_slow_name_needs_six_generations(self):
        self.assertEqual(call(nm(), range(0, 180, 30), SH)[1], [])
        self.assertEqual(call(nm(), range(0, 211, 30), SH)[1][0]['year'], 180)

    def test_big_places_resist(self):
        self.assertEqual(call(nm(), range(0, 1500, 30), SH, 3)[1][0]['year'], 720)

    def test_court_is_immediate_but_not_twice(self):
        c1 = [dict(name='甲', cause='court', ref=dict(tale=0, realm=1))]
        s, log = call(nm(), [0], c1)
        self.assertEqual(log[0]['new'], '甲')
        self.assertEqual(call(s, [270], [dict(c1[0], name='乙')])[1], [])
        self.assertEqual(call(s, [300], [dict(c1[0], name='乙')])[1][0]['new'], '乙')

    def test_no_evidence_no_change(self):
        self.assertEqual(call(nm(), range(0, 3000, 30), [dict(name='甲', cause='shrine', ref=dict(tale=0)), dict(name='乙', cause='whim', ref={})])[1], [])

    def test_name_outlives_its_reason(self):
        s, _ = call(nm(), range(0, 211, 30), SH)
        self.assertEqual(call(s, range(240, 5000, 30), [])[0]['name'], '河路陂')

    def test_broken_pressure_starts_over(self):
        s, _ = call(nm(), range(0, 151, 30), SH)
        s, _ = call(s, [180], [])
        self.assertEqual(call(s, range(210, 600, 30), SH)[1][0]['year'], 390)


class People(unittest.TestCase):
    def test_half_of_believers(self):
        self.assertEqual(L.born_named([1000] * 4)[-1], L.P['KIDS'])

    def test_names_lag_belief(self):
        up = [0, 0, 400, 800]
        self.assertLess(L.living_named(up), L.born_named(up)[-1])

    def test_names_outlast_belief(self):
        x = L.born_named([800] * 4 + [0] * 6)
        self.assertTrue(x[-1] > 0 and x == sorted(x[:4]) + sorted(x[4:], reverse=True))

    def test_no_belief_no_names(self):
        self.assertEqual(L.living_named([0] * 9), 0)


A = dict(faith=[1000, 0], tale=[[0] * 7, None], lang=(1, 0), pic=[[1, 2]], script=None)


class Culture(unittest.TestCase):
    def test_identical_is_1000(self):
        self.assertEqual(L.kin(L.bond(A, A)), 1000)

    def test_symmetric(self):
        B = dict(faith=[300, 700], tale=[[1] * 7, [0] * 7], lang=(2, 0), pic=[[1, 3]], script=4)
        self.assertEqual(L.bond(A, B), L.bond(B, A))

    def test_missing_things_are_not_counted(self):
        a = dict(A, tale=[None, None])
        self.assertIsNone(L.bond(a, a)['tale'])
        self.assertEqual(L.kin(L.bond(a, a)), 1000)

    def test_language_alone_does_not_decide(self):
        b = dict(A, lang=(9, 5))
        self.assertGreater(L.kin(L.bond(A, b)), L.P['ALIKE'])

    def test_faith_and_tales_together_do(self):
        b = dict(A, faith=[0, 1000], tale=[None] * 2 + [[0] * 7] * 4)
        self.assertLess(L.kin(L.bond(dict(A, tale=A['tale'] + [None] * 4), b)), L.P['ALIKE'])

    def test_one_tale_counts_less_than_many(self):
        one = L.kin(L.bond(dict(A, tale=[[0] * 7] + [None] * 5), dict(A, tale=[None] * 6)))
        six = L.kin(L.bond(dict(A, tale=[[0] * 7] * 6), dict(A, tale=[None] * 6)))
        self.assertGreater(one, six)

    def test_weights_sum_to_100(self):
        self.assertEqual(sum(L.WEIGHT.values()), 100)

    def test_switch_takes_three_generations(self):
        s = dict(cur='a', to=None, since=None)
        for y in range(0, 90, 10):
            s, moved = L.settle(s, y, dict(a=600, b=900))
            self.assertFalse(moved)
        s, moved = L.settle(s, 90, dict(a=600, b=900))
        self.assertEqual((s['cur'], moved), ('b', True))

    def test_going_back_resets(self):
        s, _ = L.settle(dict(cur='a', to=None, since=None), 0, dict(a=600, b=900))
        s, _ = L.settle(s, 60, dict(a=900, b=600))
        self.assertIsNone(s['to'])

    def test_unlike_everyone_waits_for_company(self):
        s = dict(cur='a', to=None, since=None)
        for y in range(0, 900, 30):
            s, moved = L.settle(s, y, dict(a=300, b=200))
        self.assertEqual((s['cur'], s['to'], moved), ('a', 'new', False))


if __name__ == '__main__':
    unittest.main()

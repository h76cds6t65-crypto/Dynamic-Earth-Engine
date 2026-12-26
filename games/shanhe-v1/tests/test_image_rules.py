"""圖像傳承規則的測試。只用標準庫，不需要引擎，也不寫入世界。
執行：PYTHONPATH=. python -m unittest tests.test_image_rules -v"""
import copy
import json
import unittest

from src import image_rules_candidate as R

HOLD = R.P['HOLD'] * R.P['GEN']
LEARN = dict(part=0, to=1, cause='learn', ref=dict(via=3))
PUN = dict(part=1, to=1, cause='pun', ref=dict(a='魚', b='餘'))
LOST = dict(part=0, to=0, cause='lost', ref=dict(event='諸城荒廢'))


def run(cands, years, start=(0, 0, 0), named=(), press=False, state=None):
    """每一步都給同樣的理由。cands 可以是函式：年份 → 理由清單"""
    s, log = state or R.fresh(start, years[0]), []
    for y in years:
        s, e = R.step(s, y, cands(y) if callable(cands) else cands, named, press)
        log += e
    return s, log


class Still(unittest.TestCase):
    def test_nothing_happens_without_a_reason(self):
        s, log = run([], range(0, 7000, 10))
        self.assertEqual((s['v'], log), ([0, 0, 0], []))

    def test_a_reason_without_evidence_is_ignored(self):
        for ref in ({}, None, dict(via=None)):
            s, log = run([dict(LEARN, ref=ref)], range(0, 1000, 10))
            self.assertEqual(log, [])

    def test_unknown_cause_is_ignored(self):
        self.assertEqual(run([dict(LEARN, cause='fashion')], range(0, 1000, 10))[1], [])

    def test_every_cause_names_its_evidence(self):
        for k, (name, big, need) in R.CAUSES.items():
            self.assertTrue(name and need, k)
        self.assertEqual(set(R.ORDER), {k for k, v in R.CAUSES.items() if v[1]})


class Slow(unittest.TestCase):
    def test_waits_three_generations(self):
        _, log = run([LEARN], range(0, 300, 10))
        self.assertEqual([(e['year'], e['since']) for e in log], [(HOLD, 0)])

    def test_pressure_restarts_when_the_reason_goes_away(self):
        _, log = run(lambda y: [] if y == 80 else [LEARN], range(0, 300, 10))
        self.assertEqual(log[0]['year'], 90 + HOLD)

    def test_one_part_at_a_time_and_a_rest_between(self):
        _, log = run([LEARN, PUN], range(0, 400, 10))
        self.assertEqual(len(log), 2)
        self.assertGreaterEqual(log[1]['year'] - log[0]['year'], HOLD)

    def test_writing_and_print_hold_named_parts_longer(self):
        t = lambda **k: run([LEARN], range(0, 900, 10), **k)[1][0]['year']
        self.assertEqual(t(), HOLD)
        self.assertEqual(t(named={0}), HOLD + 60)
        self.assertEqual(t(named={0}, press=True), HOLD + 120)
        self.assertEqual(t(named={1}, press=True), HOLD)   # 書上沒寫這個部件，擋不住

    def test_text_itself_is_not_slowed_by_text(self):
        self.assertEqual(R.wait('text', True, True), HOLD)


class Big(unittest.TestCase):
    def test_happens_at_once(self):
        _, log = run([LOST], [500], start=(1, 1, 1))
        self.assertEqual((log[0]['year'], log[0]['old'], log[0]['to']), (500, 1, 0))

    def test_at_most_two_parts(self):
        c = [dict(LOST, part=i) for i in range(5)]
        s, log = run(c, [500], start=(1,) * 5)
        self.assertEqual(len(log), R.P['BIG'])
        self.assertEqual(sum(s['v']), 5 - R.P['BIG'])

    def test_a_generation_between_big_events(self):
        c = [dict(LOST, part=i) for i in range(5)]
        _, log = run(c, range(500, 560, 10), start=(1,) * 5)
        self.assertEqual(sorted({e['year'] for e in log}), [500, 530])

    def test_two_kinds_in_one_year_only_the_first_counts(self):
        c = [dict(part=0, to=2, cause='realm', ref=dict(realm=1)), dict(part=1, to=2, cause='decree', ref=dict(realm=1))]
        _, log = run(c, [500])
        self.assertEqual([e['cause'] for e in log], ['decree'])

    def test_slow_change_waits_after_a_big_one(self):
        f = lambda y: [LOST, PUN] if y == 80 else [PUN]
        _, log = run(f, range(0, 400, 10), start=(1, 0, 0))
        self.assertEqual([(e['cause'], e['year']) for e in log], [('lost', 80), ('pun', 80 + HOLD)])


class Trace(unittest.TestCase):
    def history(self):
        f = lambda y: ([LEARN, PUN] if y < 400 else []) + ([LOST] if y == 700 else [])
        return run(f, range(0, 1000, 10))

    def test_the_log_replays_to_the_same_picture(self):
        s, log = self.history()
        e, v = R.audit([0, 0, 0], log)
        self.assertEqual((e, v), ([], s['v']))

    def test_audit_catches_tampering(self):
        _, log = self.history()
        for k, v, word in (('ref', {}, '憑據'), ('since', log[0]['year'] - 30, '三代'), ('old', 7, '接不上')):
            bad = copy.deepcopy(log)
            bad[0][k] = v
            self.assertTrue(any(word in m for _, m in R.audit([0, 0, 0], bad)[0]), k)

    def test_audit_catches_changes_too_close(self):
        _, log = self.history()
        bad = copy.deepcopy(log)
        bad[1]['year'] = bad[0]['year'] + 40
        bad[1]['since'] = bad[1]['year'] - HOLD
        self.assertTrue(any('太近' in m for _, m in R.audit([0, 0, 0], bad)[0]))

    def test_same_input_same_output_and_input_untouched(self):
        s = R.fresh([0, 0, 0], 0)
        a = json.dumps([s, LEARN], sort_keys=True)
        self.assertEqual(R.step(s, 10, [LEARN]), R.step(s, 10, [LEARN]))
        self.assertEqual(a, json.dumps([s, LEARN], sort_keys=True))


class Civilization(unittest.TestCase):
    def test_alike(self):
        self.assertEqual(R.alike([1, 2, 3, 4], [1, 2, 3, 0]), 750)
        self.assertEqual(R.alike(None, [1]), 0)

    def test_shares(self):
        self.assertEqual(R.shares([0, 0, 1, 2], 3), [500, 250, 250])

    def test_pictures_and_script_together(self):
        p = [[1000, 0], [1000, 0]]
        self.assertEqual(R.belongs(p, []), [1000, 0])
        self.assertEqual(R.belongs(p, [1]), [600, 400])
        self.assertEqual(R.belongs(p, [0, 1]), [800, 200])   # 同時用兩套字，平分


if __name__ == '__main__':
    unittest.main()

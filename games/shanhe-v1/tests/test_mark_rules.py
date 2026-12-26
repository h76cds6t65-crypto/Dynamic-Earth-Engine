import unittest
from src import mark_rules_candidate as M


def run(s, start, stop, cands, step=30):
    """每隔一段時間重給一次同樣的理由，回傳狀態和全部紀錄。"""
    log = []
    for y in range(start, stop + 1, step):
        s, e = M.step(s, y, cands)
        if e:
            log.append(e)
    return s, log


CLASH = dict(pics=['鳥', '人'], cause='clash', ref={'with': 5})


class Table(unittest.TestCase):
    def test_every_cause_says_what_proof_it_needs(self):
        for k, (name, big, need) in M.CAUSES.items():
            self.assertTrue(name and need, k)
            self.assertIsInstance(big, bool)

    def test_only_what_is_kept_differs_between_scripts(self):
        self.assertEqual(M.KEEPS['word'], ('shape', 'sense'))
        for u in ('abugida', 'consonant', 'phone'):
            self.assertEqual(M.KEEPS[u], ('shape', 'first'))
        self.assertEqual(M.KEEPS['feature'], ())


class Slow(unittest.TestCase):
    def setUp(self):
        self.s, self.e = M.fresh(['鳥'], -4000, '雁')

    def test_starts_as_one_picture_with_a_reason(self):
        self.assertEqual(self.e['cause'], 'own')
        self.assertEqual(self.e['ref'], dict(what='雁'))

    def test_empty_or_crowded_mark_is_refused(self):
        for p in ([], ['鳥', '人', '山', '水']):
            with self.assertRaises(ValueError):
                M.fresh(p, 0, 'x')

    def test_waits_three_generations(self):
        s, log = run(self.s, -3990, -3930, [CLASH])
        self.assertEqual((s['pics'], log), (['鳥'], []))
        s, log = run(self.s, -3990, -3900, [CLASH])
        self.assertEqual(s['pics'], ['鳥', '人'])
        self.assertGreaterEqual(log[0]['year'] - log[0]['since'], 90)

    def test_extra_wait_is_added(self):
        s, log = run(self.s, -3990, -3700, [dict(CLASH, more=400)])
        self.assertEqual(log, [])

    def test_a_break_starts_the_clock_again(self):
        s, _ = run(self.s, -3990, -3930, [CLASH])
        s, _ = M.step(s, -3900, [])
        s, log = run(s, -3870, -3810, [CLASH])
        self.assertEqual(log, [])

    def test_no_proof_no_change(self):
        s, log = run(self.s, -3990, -3000, [dict(CLASH, ref={'with': None})])
        self.assertEqual(log, [])
        s, log = run(self.s, -3990, -3000, [dict(pics=['鳥', '山'], cause='same', ref={'with': 3})])
        self.assertEqual(log, [])

    def test_unknown_cause_is_ignored(self):
        s, log = run(self.s, -3990, -3000, [dict(CLASH, cause='whim')])
        self.assertEqual(log, [])

    def test_never_more_than_three_pictures(self):
        s, _ = M.fresh(['鳥', '人', '山'], -4000, '雁')
        s, log = run(s, -3990, -3000, [dict(pics=['鳥', '人', '山', '水'], cause='clash', ref={'with': 1})])
        self.assertEqual(log, [])


class Big(unittest.TestCase):
    def test_split_and_alliance_are_immediate(self):
        s, _ = M.fresh(['鹿'], 0, '鹿')
        s, e = M.step(s, 10, [dict(pics=['鹿', '木'], cause='ally', ref={'with': 2})])
        self.assertEqual((e['year'], s['pics']), (10, ['鹿', '木']))

    def test_writing_freezes_the_mark(self):
        s, _ = M.fresh(['鳥'], -4000, '雁')
        s, e = M.step(s, -1200, [dict(pics=['鳥'], cause='sign', ref=dict(unit='word'))])
        self.assertEqual(e['cause'], 'sign')
        s, log = run(s, -1190, 0, [CLASH])
        self.assertEqual((s['pics'], log), (['鳥'], []))

    def test_merge_keeps_both_only_when_even(self):
        self.assertEqual(M.merge(['鹿'], ['木'], 800), ['鹿', '木'])
        self.assertEqual(M.merge(['鹿'], ['木'], 300), ['鹿'])

    def test_add_never_repeats_or_overflows(self):
        self.assertEqual(M.add(['水'], ['水', '箕']), ['水', '箕'])
        self.assertEqual(len(M.add(['a', 'b'], ['c', 'd', 'e'])), M.P['MOST'])


class Heir(unittest.TestCase):
    def test_sound_scripts_take_the_first_sound(self):
        self.assertTrue(M.heir('phone', 'k', list('kuha')))
        self.assertFalse(M.heir('phone', 'k', list('puga')))
        self.assertFalse(M.heir('consonant', 'k', []))

    def test_word_script_does_not_care_how_it_sounds(self):
        self.assertTrue(M.heir('word', 'k', list('puga')))

    def test_designed_script_has_no_picture_ancestor(self):
        self.assertFalse(M.heir('feature', 'k', list('kuha')))


class Wear(unittest.TestCase):
    def test_marks_get_plainer_with_use_and_then_stop(self):
        v = [M.worn(y) for y in range(0, 4000, 100)]
        self.assertEqual(v, sorted(v))
        self.assertEqual((v[0], v[-1]), (0, len(M.P['WEAR'])))

    def test_reach_grows_with_metal(self):
        a = [M.reach(False, False), M.reach(True, False), M.reach(True, True)]
        self.assertEqual(a, sorted(a))


class Audit(unittest.TestCase):
    def test_good_history_is_clean(self):
        s, e = M.fresh(['鳥'], -4000, '雁')
        s, log = run(s, -3990, -3500, [CLASH])
        s, f = M.step(s, -1200, [dict(pics=s['pics'], cause='sign', ref=dict(unit='word'))])
        self.assertEqual(M.audit([e] + log + [f]), [])

    def test_bad_history_is_reported(self):
        _, e = M.fresh(['鳥'], -4000, '雁')
        quick = dict(year=-3990, pics=['鳥', '人'], cause='clash', ref={'with': 1}, since=-3999)
        blank = dict(year=-3000, pics=['鳥', '人'], cause='clash', ref={}, since=-3500)
        sign = dict(year=-1200, pics=['鳥'], cause='sign', ref=dict(unit='word'), since=-1200)
        late = dict(year=-900, pics=['鳥', '山'], cause='clash', ref={'with': 1}, since=-1100)
        got = {m for _, m in M.audit([e, quick, blank, sign, late])}
        self.assertTrue({'不滿三代', '沒有憑據', '變成字以後又改記號'} <= got)


if __name__ == '__main__':
    unittest.main()

import unittest
from src import turn_rules_candidate as T

RULED = dict(unit='phone', court=1, realm=9, mine=900, theirs=100, kin=False)


def run(s, a, b, readers=20, cands=None, **k):
    log = []
    for y in range(a, b + 1, 30):
        s, e = T.step(s, y, readers, cands or {}, **k)
        if e:
            log.append(e)
    return s, log


class Force(unittest.TestCase):
    def test_every_cause_names_its_proof(self):
        for k, (name, need) in T.CAUSES.items():
            self.assertTrue(name, k)
            self.assertIsInstance(need, tuple)

    def test_missing_numbers_are_left_out_not_zero(self):
        self.assertEqual(T.pull(dict(unit='phone', cur='word', court=1, school=0)), {})
        self.assertNotIn('trade', T.pull(dict(RULED, cur='word', school=0)))

    def test_more_readers_on_their_side_pull_harder(self):
        a = [sum(T.pull(dict(RULED, cur='word', school=0, mine=m, theirs=1000 - m)).values()) for m in (50, 300, 700, 950)]
        self.assertEqual(a, sorted(set(a)))

    def test_easy_script_counts_only_with_paper_and_schools(self):
        a = dict(RULED, cur='word')
        self.assertNotIn('school', T.pull(dict(a, school=40)))
        self.assertGreater(T.pull(dict(a, school=390))['school'], 0)
        self.assertLess(T.pull(dict(a, cur='phone', unit='word', school=390))['school'], 0)

    def test_conquest_is_named_before_ease(self):
        self.assertEqual(T.chief(dict(court=300, mass=100, school=250)), 'court')
        self.assertEqual(T.chief(dict(trade=40, school=250)), 'school')
        self.assertEqual(T.chief(dict(trade=40, school=-100)), 'trade')

    def test_computers_take_the_hurry_away(self):
        a = dict(RULED, cur='word', school=800)
        self.assertNotIn('school', T.pull(dict(a, digital=True)))
        self.assertGreater(T.hold('word', 300, 600, digital=True), T.hold('word', 300, 600))

    def test_hold_grows_with_readers_books_and_mixed_speech(self):
        self.assertLess(T.hold('word', 20, 100), T.hold('word', 200, 100))
        self.assertLess(T.hold('word', 20, 100), T.hold('word', 20, 500))
        self.assertLess(T.hold('word', 20, 100), T.hold('word', 20, 100, talks=800))
        self.assertEqual(T.hold('phone', 20, 100), T.hold('phone', 20, 100, talks=800))
        self.assertEqual(T.hold('word', 300, 600), T.hold('word', 900, 6000))


class Turn(unittest.TestCase):
    def test_few_readers_and_strong_rulers_switch_after_three_generations(self):
        s, log = run(T.fresh(0, 0, 'word'), 0, 900, cands={2: RULED})
        self.assertEqual([e['kind'] for e in log[:2]], ['try', 'done'])
        self.assertEqual(log[0]['year'] - log[0]['since'], 90)
        self.assertGreater(log[1]['year'] - log[0]['year'], 60)
        self.assertEqual((s['s'], s['donor']), (2, 1))

    def test_few_conquerors_cannot_move_many_readers(self):
        a = dict(RULED, mine=100, theirs=900)
        s, log = run(T.fresh(-600, 0, 'word'), 0, 600, readers=200, cands={2: a}, talks=600)
        self.assertEqual((s['s'], log), (0, []))

    def test_an_edict_that_loses_its_backers_fails(self):
        s, log = run(T.fresh(0, 0, 'word'), 0, 120, cands={2: RULED})
        self.assertIsNotNone(s['to'])
        s, log = run(s, 150, 600)
        self.assertEqual(log[0]['kind'], 'fail')
        self.assertEqual((s['s'], s['to']), (0, None))

    def test_schools_make_it_quick(self):
        slow = run(T.fresh(0, 0, 'word'), 0, 900, cands={2: RULED})[1]
        fast = run(T.fresh(0, 0, 'word'), 0, 900, cands={2: RULED}, school=690)[1]
        self.assertLess(fast[1]['year'], slow[1]['year'])

    def test_a_break_starts_the_count_again(self):
        s, _ = run(T.fresh(0, 0, 'word'), 0, 60, cands={2: RULED})
        s, _ = T.step(s, 90, 20, {})
        self.assertEqual(s['wait'], {})

    def test_sound_can_turn_into_sense(self):
        a = dict(RULED, unit='word')
        s, log = run(T.fresh(0, 2, 'phone'), 0, 900, readers=10, cands={0: a})
        self.assertEqual((s['s'], s['unit']), (0, 'word'))
        self.assertEqual(T.turned('phone', 'word'), 'to_sense')
        self.assertEqual(T.turned('word', 'syllable'), 'to_sound')
        self.assertEqual(T.turned('phone', 'consonant'), 'same')

    def test_input_is_not_changed(self):
        s = T.fresh(0, 0, 'word')
        T.step(s, 0, 20, {2: RULED})
        self.assertEqual(s, T.fresh(0, 0, 'word'))


class Unit(unittest.TestCase):
    def test_borrowed_word_signs_end_up_as_sounds(self):
        s, log = run(T.fresh(0, 0, 'word'), 0, 300, related=False)
        self.assertEqual((s['unit'], log[0]['cause'], log[0]['year']), ('syllable', 'sound', 270))
        self.assertEqual(run(T.fresh(0, 0, 'word'), 0, 900, related=True)[1], [])

    def test_foreign_spelling_kept_by_scribes_becomes_a_sign(self):
        s, log = run(T.fresh(0, 3, 'consonant', donor=1), 0, 150, readers=20)
        self.assertEqual((s['unit'], log[0]['cause']), ('word', 'fossil'))
        s, log = run(s, 180, 240, readers=200)
        self.assertEqual((s['unit'], log[0]['cause']), ('consonant', 'spell'))
        self.assertEqual(run(s, 270, 900, readers=20)[1], [])

    def test_own_spelling_never_becomes_a_sign(self):
        self.assertEqual(run(T.fresh(0, 3, 'consonant'), 0, 900, readers=20)[1], [])


class Audit(unittest.TestCase):
    def log(self):
        return [dict(kind='begin', year=0, old=None, to=0, cause='start', ref={}, since=0)] + run(T.fresh(0, 0, 'word'), 0, 900, cands={2: RULED})[1]

    def test_clean(self):
        self.assertEqual(T.audit(self.log()), [])

    def test_faults(self):
        for i, k, v, m in ((1, 'ref', {}, '沒有憑據'), (1, 'cause', 'x', '不認得的原因'), (1, 'old', 5, '接不上'), (2, 'to', 4, '沒有開始就結束')):
            g = self.log()
            g[i] = dict(g[i], **{k: v})
            self.assertIn((i, m), T.audit(g))
        g = self.log()
        g[1] = dict(g[1], since=g[1]['year'])
        self.assertIn((1, '理由撐得不夠久'), T.audit(g))


class League(unittest.TestCase):
    def test_league_pulls_without_court(self):
        a = dict(unit='phone', cur='word', mine=900, theirs=100, league=600)
        self.assertGreater(T.pull(a)['league'], T.P['MASS'])          # 沒有官府，盟也比「同國多數人」有力
        self.assertNotIn('mass', T.pull(a))

    def test_loose_league_pulls_less(self):
        a = dict(unit='phone', cur='word', mine=900, theirs=100)
        self.assertLess(T.pull(dict(a, league=100))['league'], T.pull(dict(a, league=700))['league'])

    def test_minority_script_does_not_spread(self):
        self.assertLess(T.pull(dict(unit='phone', cur='word', mine=100, theirs=900, league=600))['league'], 60)


class Style(unittest.TestCase):
    def go(self, cands, n=6, readers=60):
        s, log = dict(v=1, at=0, wait={}), []
        for y in range(300, 300 + 30 * n, 30):
            s, e = T.restyle(s, y, readers, cands)
            if e:
                log.append(e)
        return s, log

    def test_league_settles_on_one_style(self):
        s, log = self.go({1: dict(league=200, bind=600, ref=dict(league=dict(league=3))), 2: dict(league=800, bind=600, head=1, ref=dict(league=dict(league=3)))})
        self.assertEqual((s['v'], log[0]['cause'], log[0]['year'] - log[0]['since']), (2, 'league', 90))

    def test_nobody_else_no_change(self):
        self.assertEqual(self.go({1: dict(trade=500, ref=dict(trade=dict(via=1)))})[1], [])

    def test_even_split_stays(self):
        a = dict(league=500, bind=500, ref=dict(league=dict(league=3)))
        self.assertEqual(self.go({1: a, 2: a})[1], [])

    def test_many_readers_are_slower(self):
        c = {1: dict(ref={}), 2: dict(trade=600, ref=dict(trade=dict(via=1)))}
        self.assertTrue(self.go(c, readers=10)[1])
        self.assertFalse(self.go(c, readers=250)[1])


if __name__ == '__main__':
    unittest.main()

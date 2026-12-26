import unittest
from src import verse_rules_candidate as V
from src import script_rules_candidate as SR

s = SR.segs


class Parts(unittest.TestCase):
    def test_rhyme_ignores_what_comes_before_the_main_vowel(self):
        self.assertEqual(V.tail(s('kwan')), V.tail(s('tan')))
        self.assertEqual(V.tail(s('tɕiau')), V.tail(s('kau')))
        self.assertNotEqual(V.tail(s('nan')), V.tail(s('nam')))
        self.assertEqual(V.tail([]), ())

    def test_no_consonant_no_head_rhyme(self):
        self.assertEqual(V.onset(s('mudis')), 'm')
        self.assertEqual(V.onset(s('anis')), '')

    def test_beats(self):
        self.assertEqual([V.beats(s(x)) for x in ('dor', 'kukan', 'pisurur', 'bumui')], [1, 2, 3, 2])


class Words(unittest.TestCase):
    def test_common_words_last_longer(self):
        a = [V.odds(k, 1000, 1700) for k in ('base', 'daily', 'plain', 'echo', 'book')]
        self.assertEqual(a, sorted(set(a)))

    def test_half_are_gone_after_a_half_life(self):
        for k, (_, y, _) in V.WORDS.items():
            self.assertAlmostEqual(V.odds(k, y, V.P['PACE']), 500, delta=1)

    def test_more_people_faster_but_capped(self):
        a = [V.odds('daily', 500, SR.pace(p)) for p in (1000, 50000, 400000, 4 * 10**7)]
        self.assertTrue(a[0] < a[1] < a[2])
        self.assertEqual(a[2], a[3])


class EarAndEye(unittest.TestCase):
    OLD, NEAR, FAR = s('nam'), s('nam'), s('laŋ')

    def test_ear_needs_the_sound(self):
        self.assertEqual(V.hear(self.OLD, self.NEAR, True), 1000)
        self.assertEqual(V.hear(self.OLD, self.FAR, True), 0)
        self.assertEqual(V.hear(self.OLD, self.NEAR, False), 0)

    def test_sense_script_survives_sound_change_and_sound_script_does_not(self):
        a, b = ('南', self.OLD), ('南', self.FAR)
        self.assertEqual(V.read('word', a, b, True), 1000)
        for u in ('syllable', 'consonant', 'phone', 'abugida', 'feature'):
            self.assertEqual(V.read(u, a, b, True), 0, u)

    def test_lost_word_is_half_known_in_sense_script_only(self):
        a, b = ('走', self.OLD), ('跑', self.FAR)
        self.assertEqual(V.read('word', a, b, False), V.P['HALF'])
        self.assertEqual(V.read('word', a, b, False, drift=True), 0)
        self.assertEqual(V.read('phone', a, b, False), 0)

    def test_signs_of_lost_words_are_forgotten_in_the_end(self):
        a, b = ('舟', self.OLD), ('船', self.FAR)
        self.assertEqual(V.read('word', a, b, False, lost=500, kind='book'), V.P['HALF'])
        self.assertEqual(V.read('word', a, b, False, lost=900, kind='book'), 0)
        self.assertEqual(V.read('word', a, b, False, lost=900, kind='daily'), V.P['HALF'])

    def test_consonant_script_does_not_see_vowels_move(self):
        a, b = ('x', s('katib')), ('x', s('kutub'))
        self.assertEqual(V.read('consonant', a, b, True), 1000)
        self.assertLess(V.read('phone', a, b, True), 1000)

    def test_brush_talk_needs_a_sense_script(self):
        self.assertGreater(V.across('word'), 0)
        self.assertEqual(V.across('phone'), 0)

    def test_old_script_fades_with_the_people_who_learned_it(self):
        a = [V.old_readers(y) for y in (0, 30, 60, 90, 300)]
        self.assertEqual(a, [1000, 500, 250, 125, 0])


class Craft(unittest.TestCase):
    def test_rhyme_breaks_when_the_endings_part(self):
        g = [[0, 1, 2]]
        self.assertEqual(V.craft('rhyme', {0: s('nam'), 1: s('lam'), 2: s('kam')}, g), 1000)
        self.assertEqual(V.craft('rhyme', {0: s('nan'), 1: s('lin'), 2: s('ɕin')}, g), 333)
        self.assertEqual(V.craft('rhyme', {0: s('nan'), 1: s('lin'), 2: s('fuŋ')}, g), 0)

    def test_tone_pattern(self):
        p = [(i, i % 2 == 0) for i in range(20)]
        self.assertEqual(V.craft('tone', dict(p), p), 1000)
        self.assertEqual(V.state(V.craft('tone', {i: True for i in range(20)}, p)), 2)

    def test_pun_needs_both_words_to_sound_the_same(self):
        self.assertEqual(V.craft('pun', {0: s('len'), 1: s('len')}, [[0, 1]]), 1000)
        self.assertEqual(V.craft('pun', {0: s('len'), 1: None}, [[0, 1]]), 0)

    def test_beats_break_when_a_vowel_drops(self):
        p = [([0, 1], 5)]
        self.assertEqual(V.craft('beat', {0: s('rukamu'), 1: s('dodol')}, p), 1000)
        self.assertEqual(V.craft('beat', {0: s('rukam'), 1: s('dodol')}, p), 0)

    def test_parallel_lines_live_as_long_as_the_meaning(self):
        self.assertEqual(V.craft('pair', {0: 1000, 1: 1000, 2: 1000, 3: 0}, [(0, 1), (2, 3)]), 500)

    def test_verdict(self):
        self.assertEqual([V.verdict(*x) for x in ((900, 900), (100, 900), (900, 100), (0, 0))], [0, 1, 2, 3])
        self.assertEqual([V.level(x) for x in (1000, 800, 799, 500, 200, 199)], [0, 0, 1, 1, 2, 3])


if __name__ == '__main__':
    unittest.main()

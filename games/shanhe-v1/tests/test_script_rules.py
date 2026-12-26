"""文字與口音共用規則的測試。只用標準庫，不需要引擎，也不寫入世界。
執行：PYTHONPATH=. python -m unittest tests.test_script_rules -v"""
import copy
import json
import os
import unittest

from src import script_rules_candidate as R

BAR, SLASH, BACK, POST = [[10, 50, 90, 50]], [[10, 90, 90, 10]], [[10, 10, 90, 90]], [[50, 5, 50, 95]]
HOOK, BOX = [[20, 10, 20, 90, 80, 90]], [[15, 15, 85, 15, 85, 85, 15, 85, 15, 15]]


def pack(unit='phone', signs=None, **k):
    p = dict(format=R.FORMAT, id='test.one', version='1.0.0', name='試文', author='甲', license='CC0-1.0', unit=unit,
             signs=signs or {'p': BAR, 't': SLASH, 'k': BACK, 'a': POST, 'i': HOOK, 'u': BOX})
    p.update(k)
    return p


def word(lex, s):
    return (lex, R.segs(s))


class Sounds(unittest.TestCase):
    def test_same_inputs_same_word(self):
        laws = [('([aeiou])p([aeiou])', '$1b$2', False), ('t(i)', 's$1', False)]
        self.assertEqual(R.speak('kapati', laws), 'kabasi')
        self.assertEqual(R.speak('kapati', laws), R.speak('kapati', laws))

    def test_a_law_never_empties_a_word(self):
        self.assertEqual(R.speak('a', [('a', '', True)]), 'a')

    def test_contact_helps_borders_hurt(self):
        self.assertGreater(R.spread(500, 900, True, True), R.spread(500, 100, True, True))
        self.assertGreater(R.spread(500, 500, True, True), R.spread(500, 500, False, True))
        self.assertGreater(R.spread(500, 500, True, True), R.spread(500, 500, True, False))


class People(unittest.TestCase):
    """人越多，新說法來得越快，到上限為止；人越少，舊詞丟得越快。"""

    def test_more_people_never_slower(self):
        v = [R.pace(n) for n in range(100, 500000, 37)]
        self.assertTrue(all(a <= b for a, b in zip(v, v[1:])))

    def test_one_time_at_the_reference_crowd(self):
        self.assertEqual(R.pace(R.P['CROWD']), 1000)
        self.assertEqual(R.pace(2 * R.P['CROWD']), R.P['GROW'])

    def test_ceiling_and_floor(self):
        self.assertLess(R.pace(300000), R.P['TOP'])
        for n in (400000, 10 ** 6, 10 ** 8, 10 ** 10):
            self.assertEqual(R.pace(n), R.P['TOP'])
        self.assertEqual(R.pace(0), R.P['LOW'])

    def test_small_groups_lose_words_faster(self):
        v = [R.fade(n) for n in (200, 1000, 10000, 100000, 400000)]
        self.assertEqual(v, sorted(v, reverse=True))
        self.assertEqual(R.fade(10 ** 6), R.fade(10 ** 9))

    def test_only_people_in_contact_count(self):
        self.assertEqual(R.crowd([(50000, 1000), (80000, 500), (10 ** 7, 0)]), 90000)


class Recording(unittest.TestCase):
    """第 2 條：同一套函式，差別只有 unit。"""

    def test_word_signs_ignore_sound_change(self):
        self.assertEqual(R.gap('word', [word('水', 'kapati')], [word('水', 'hawas')]), 0)
        self.assertEqual(R.gap('word', [word('河', 'gala')], [word('江', 'gala')]), 1000)

    def test_sound_signs_ignore_word_choice(self):
        for u in R.UNITS[1:]:
            self.assertEqual(R.gap(u, [word('河', 'gala')], [word('江', 'gala')]), 0, u)
            self.assertGreater(R.gap(u, [word('水', 'kapati')], [word('水', 'habasi')]), 0, u)

    def test_consonant_signs_miss_vowels(self):
        a, b = [word('水', 'kapati')], [word('水', 'kopeti')]
        self.assertEqual(R.gap('consonant', a, b), 0)
        self.assertGreater(R.gap('phone', a, b), 0)

    def test_two_scripts_cannot_read_each_other_by_unit(self):
        t = [word('水', 'kapati')]
        self.assertEqual(R.readable('phone', 'consonant', t, t), 0)
        self.assertEqual(R.readable('phone', 'phone', t, t), 1000)

    def test_print_freezes_and_reform_catches_up(self):
        self.assertEqual(R.ref_year(1000, 0), 1000 - R.P['LAG'])
        self.assertEqual(R.ref_year(1800, 0, press=1100), R.ref_year(1300, 0, press=1100))
        self.assertEqual(R.ref_year(1800, 0, press=1100, reforms=[1700]), 1700)
        self.assertEqual(R.ref_year(1800, 0, press=1100, reforms=[1900]), 1100 - R.P['LAG'])


class Encoding(unittest.TestCase):
    """第 4 條：先借最近的，會混再加記號。"""

    def test_word_script_borrows_then_compounds(self):
        p = pack('word', {'水': BAR, '木': SLASH, '山': BACK}, reads={'水': 'kan', '木': 'tok', '山': 'sela'})
        w = [('桐', R.segs('tok'), '山')]
        self.assertEqual(R.encode(p, w, stage=1), [['木', 0, '', '', 0]])
        self.assertEqual(R.encode(p, w, stage=5), [['木', 0, '', '山', 0]])

    def test_letters_borrow_then_mark(self):
        p = pack()
        self.assertEqual(R.encode(p, [('x', ['p', 'a'], '')])[0][:2], ['p', 0])
        self.assertEqual(R.encode(p, [('x', ['b', 'a'], '')], need=['b'])[0][:2], ['p', 0])
        self.assertEqual(R.encode(p, [('x', ['b', 'a'], '')], need=['b', 'p'])[0][:2], ['p', 1])

    def test_nothing_to_borrow_is_reported_as_missing(self):
        out = R.encode(pack(signs={'p': BAR}), [('x', ['a'], '')])
        self.assertEqual(out[0][0], '')

    def test_every_unit_handles_every_demo_word(self):
        for u in R.UNITS:
            out = R.encode(pack(u), [('水', R.segs('kapati'), '水')])
            self.assertTrue(all(len(x) == 5 for x in out), u)


class Borrowing(unittest.TestCase):
    def test_word_to_syllable_only_for_unrelated_speech_and_enough_time(self):
        self.assertEqual(R.adopt_unit('word', False, R.P['REBUS']), 'syllable')
        self.assertEqual(R.adopt_unit('word', False, R.P['REBUS'] - 1), 'word')
        self.assertEqual(R.adopt_unit('word', True, 5000), 'word')

    def test_consonant_gains_vowels_when_words_collide(self):
        w = [word('a', 'kata'), word('b', 'kiti'), word('c', 'kutu')]
        self.assertEqual(R.adopt_unit('consonant', False, 0, w), 'phone')
        self.assertEqual(R.adopt_unit('consonant', True, 0, w), 'consonant')


class Shapes(unittest.TestCase):
    CURL = {'a': [[10, 10, 30, 14, 50, 9, 70, 13, 90, 10], [50, 50, 52, 52]], 'b': SLASH, 'c': POST}

    def test_wear_stops_and_never_makes_signs_alike(self):
        n = lambda s: sum(R.complexity(v) for v in s.values())
        a, b, c = (R.compress(self.CURL, y) for y in (0, R.P['PRESS'], 5000))
        self.assertLess(n(b), n(a))
        self.assertEqual(b, c)
        k = sorted(b)
        for i, x in enumerate(k):
            for y in k[i + 1:]:
                self.assertGreaterEqual(R.apart(b[x], b[y]), R.P['KEEP'])

    def test_input_is_not_modified(self):
        s = copy.deepcopy(self.CURL)
        R.compress(s, 170)
        self.assertEqual(s, self.CURL)


class Literacy(unittest.TestCase):
    def test_more_signs_fewer_readers(self):
        r = {u: R.literacy(0, u, 15, 5, 400, 300) for u in ('word', 'syllable', 'phone', 'consonant')}
        self.assertTrue(r['word'] < r['syllable'] < r['phone'] <= r['consonant'], r)

    def test_lost_scripts(self):
        self.assertEqual(R.decipher('word', False, False, True), dict(sound=False, sense=True))
        self.assertEqual(R.decipher('phone', False, False, True), dict(sound=True, sense=False))
        self.assertEqual(R.decipher('phone', True, False, False), dict(sound=False, sense=False))


class Step(unittest.TestCase):
    S = dict(year=1000, unit='phone', adopt=0, press=None, reforms=[], lit=100, lost=False)
    I = dict(dt=50, gap=0, press=False, school=100, order='', shock=False, teach=False, c=15, v=5)

    def go(self, s=(), i=()):
        return R.step(dict(self.S, **dict(s)), dict(self.I, **dict(i)))

    def test_events_have_rule_year_and_cause(self):
        s, e = self.go(i=dict(press=True))
        self.assertEqual((s['press'], e[0]['rule'], e[0]['year']), (1050, 'L3', 1050))
        self.assertTrue(e[0]['cause'])

    def test_reform_needs_print_gap_and_school(self):
        ok = dict(gap=R.P['REFORM'], school=R.P['SCHOOL'])
        self.assertEqual(self.go(dict(press=900), ok)[0]['reforms'], [1050])
        self.assertEqual(self.go(dict(press=900), dict(ok, school=100))[0]['reforms'], [])
        self.assertEqual(self.go(dict(press=None), ok)[0]['reforms'], [])

    def test_uniform_shapes_do_not_touch_speech(self):
        s, e = self.go(i=dict(order='shape'))
        self.assertEqual(s['reforms'], [])
        self.assertEqual(set(s), set(self.S))   # 狀態裡根本沒有口音欄位

    def test_loss_and_relearning(self):
        s, e = self.go(dict(lit=0), dict(school=0, shock=True))
        self.assertTrue(s['lost'])
        self.assertFalse(self.go(s)[1])
        s, e = self.go(s, dict(teach=True))
        self.assertEqual((s['lost'], e[0]['rule']), (False, 'L10'))

    def test_same_input_same_output_and_input_untouched(self):
        s = dict(self.S, reforms=[])
        i = dict(self.I, press=True, order='spelling')
        a = json.dumps([s, i], sort_keys=True)
        self.assertEqual(R.step(s, i), R.step(s, i))
        self.assertEqual(a, json.dumps([s, i], sort_keys=True))


class Packs(unittest.TestCase):
    def bad(self, needle, **k):
        e, _ = R.validate(pack(**k))
        self.assertTrue(any(needle in x for x in e), (needle, e))

    def test_good_pack(self):
        self.assertEqual(R.validate(pack()), ([], []))

    def test_rules_code_and_unknown_fields_are_refused(self):
        self.bad('只能放資料', rules=[['a', 'b']])
        self.bad('只能放資料', script='x')

    def test_author_licence_id_version_required(self):
        self.bad('作者', author='')
        self.bad('授權', license=None)
        self.bad('id', id='Me')
        self.bad('version', version='1')

    def test_bad_values(self):
        self.bad('unit', unit='magic')
        self.bad('layout', layout='tower')
        self.bad('reads', reads={'水': 5})
        self.bad('born', born='昔')
        self.bad('筆畫', signs={'p': [[0, 0, 500, 0]]})
        self.bad('筆畫', signs={'p': [[0, 0, True, 1]]})
        self.bad('畫得一樣', signs={'p': BAR, 't': BAR})

    def test_similar_signs_only_warn(self):
        e, w = R.validate(pack(signs={'p': BAR, 't': [[10, 50, 90, 50], [50, 40, 50, 41]]}))
        self.assertEqual(e, [])
        self.assertTrue(w)

    def test_digest_ignores_key_order(self):
        p = pack()
        self.assertEqual(R.digest(p), R.digest(dict(reversed(list(p.items())))))

    def test_load_order(self):
        a, b = pack(id='me.base'), pack(id='me.more', depends=['me.base@1.0.0'])
        self.assertEqual(R.load_order([b, a]), (['me.base', 'me.more'], []))

    def test_conflict_missing_wrong_version_and_cycle_load_nothing(self):
        a = pack(id='me.base')
        for ps in ([a, a], [pack(id='me.more', depends=['me.gone'])], [a, pack(id='me.more', depends=['me.base@2.0.0'])],
                   [pack(id='me.aa', depends=['me.bb']), pack(id='me.bb', depends=['me.aa'])]):
            out, e = R.load_order(ps)
            self.assertEqual(out, [])
            self.assertTrue(e)

    def test_bundled_packs(self):
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../packs')
        if not os.path.isdir(d):
            self.skipTest('沒有附 packs 資料夾')
        for f in sorted(os.listdir(d)):
            with open(os.path.join(d, f), encoding='utf-8') as h:
                self.assertEqual(R.validate(json.load(h))[0], [], f)


if __name__ == '__main__':
    unittest.main()

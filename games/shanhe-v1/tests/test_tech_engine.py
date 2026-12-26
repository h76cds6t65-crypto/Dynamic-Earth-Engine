import hashlib
import json
import os
import random
import unittest

from src import disaster_engine_candidate as G
from src import tech_engine_candidate as E
from src import tech_out as O
from src import tech_rules_candidate as T
try:
    from tests.tech_fixture import CALM, CONFIGS, tech_mini
except ImportError:
    from tech_fixture import CALM, CONFIGS, tech_mini

W = G.World(tech_mini())
D = os.path.dirname(os.path.abspath(__file__))
KI, N = T.KI, W.n
MEMO = {}


def go(**c):
    k = json.dumps(c, sort_keys=True)
    if k not in MEMO:
        MEMO[k] = G.run(W, c)
    return MEMO[k]


def at(stop, **c):
    """跑到某一年停下來，交回還能動手腳的那一次"""
    r = G.Run(W, dict(dict(dial=CALM, seed=3), **c))
    for y in r.steps(20):
        if y >= stop:
            break
    return r


def rows(J, k):
    return [O.read(s) for s in J['tc']['ev'][KI[k]]]


class Same(unittest.TestCase):
    def test_vectors(self):
        with open(D + '/tech_vectors.json') as f:
            want = json.load(f)
        with open(D + '/tech_configs.json') as f:
            self.assertEqual(json.load(f), json.loads(json.dumps(CONFIGS)))
        for c, h in zip(CONFIGS[:4], want):
            self.assertEqual(hashlib.sha256(json.dumps(go(**c), ensure_ascii=False, separators=(',', ':')).encode()).hexdigest(), h, c)

    def test_no_hidden_dice(self):
        random.seed(2)
        s = random.getstate()
        G.Run(W, dict(seed=3))
        self.assertEqual(random.getstate(), s)

    def test_bad_numbers_are_refused(self):
        for t in ({'spark': -1}, {'spark': 9999}, {'magic': 1}, {'copy': 1.5}):
            self.assertRaises(ValueError, G.Run, W, dict(tech=t))


class Break(unittest.TestCase):
    def test_nothing_starts_without_its_base(self):
        J = go(seed=3)
        sp = {k: [O.spans(O.read(s)) for s in J['tc']['ev'][KI[k]]] for k in T.KEYS}
        for k in T.KEYS:
            for c in range(N):
                for y, s, cause, _ in O.read(J['tc']['ev'][KI[k]][c]):
                    if s in (3, 4) and cause in (1, 2, 3):
                        for q in T.NODES[k]['need']:
                            self.assertTrue(any(a <= y <= b for p in q for a, b in sp[p][c]), (k, q, c, y))

    def test_writing_waits_for_the_ledger(self):
        for c, d in enumerate(rows(go(seed=3), 'write')):
            self.assertEqual(d[0][0], W.W['tw']['write'][c])

    def test_books_never_come_before_writing(self):
        J = go(seed=3)
        w = [d[0][0] for d in rows(J, 'write')]
        for k in T.KEYS:
            for c, d in enumerate(rows(J, k)):
                for y, s, _, _ in d:
                    if s in (4, 6):
                        self.assertGreaterEqual(y, w[c])

    def test_ideas_matter(self):
        """不需要換想法的話，蒸汽機、電力、網路都早很多"""
        a, b = (go(seed=5, dial=CALM, off=o, tech={'spark': 5000})['tc']['first'] for o in (['ore'], ['ore', 'mind']))
        g = [(a[KI[k]] or [9999])[0] - (b[KI[k]] or [9999])[0] for k in ('steam', 'electric', 'chem', 'net')]
        self.assertGreater(sum(g), 0)

    def test_no_ore_no_bronze(self):
        w = tech_mini()
        w['tw'] = dict(w['tw'], ore=[v & ~2 for v in w['tw']['ore']])
        J = G.run(w, dict(seed=3, dial=CALM))
        self.assertIsNone(J['tc']['first'][KI['bronze']])
        self.assertIsNotNone(J['tc']['first'][KI['copper']])
        self.assertIsNotNone(G.run(w, dict(seed=3, dial=CALM, off=['ore']))['tc']['first'][KI['bronze']])

    def test_no_imagination(self):
        J = go(seed=3, dial=CALM, tech={'spark': 0})
        self.assertEqual([k for k in T.KEYS if J['tc']['first'][KI[k]]], [k for k in T.KEYS if k in T.GIVEN])

    def test_first_new_idea_lists_its_puzzles(self):
        J = go(seed=3)
        f = J['tc']['first'][KI['laws']]
        if f:
            self.assertTrue(f[3])
            self.assertTrue(all(y >= 0 for _, y in f[3]))


    def test_raw_skill_holds_the_next_step_back(self):
        """熟得慢，後面的東西就晚：把『多久才做得熟』調大，平均第一次出現的年份往後"""
        f = lambda v: [x[0] if x else 3000 for x in go(seed=3, dial=CALM, off=['ore'], tech={'ripe': v, 'spark': 4000})['tc']['first']]
        a, b = f(0), f(4000)
        self.assertGreater(sum(b), sum(a))

    def test_able_follows_the_weakest_base(self):
        r = at(1500, tech={'spark': 5000}, off=['ore'])
        S, d = r.S, E.ND[KI['castiron']]
        c = next(c for c in range(N) if all(any(S.on[p][c] for p in q) for q in d['need']))
        ps = [p for q in d['need'] for p in q if S.on[p][c]]
        for p in ps:
            S.since[p][c], S.skill[p][c] = -3000, 1000
        self.assertAlmostEqual(S.able(d, c), 1, delta=.01)
        S.since[ps[0]][c], S.skill[ps[0]][c] = r.y, 0
        if all(len([p for p in q if S.on[p][c]]) == 1 for q in d['need']):
            self.assertLess(S.able(d, c), .01)


class Forget(unittest.TestCase):
    def kill(self, y=1500, book=0, **c):
        c = dict(dict(tech={'spark': 5000}), **c)
        """每一縣會鐵器的人都死了，看下一步怎麼判"""
        r = at(y, **c)
        S, i = r.S, KI['iron']
        for a in range(N):
            S.men[i][a] = 0
            S.book[i][a] = book
        r.y = y + 20
        S.step()
        return r, i

    def test_people_gone_books_gone_is_really_lost(self):
        r, i = self.kill()
        self.assertEqual(sum(r.S.men[i]), 0)
        self.assertTrue(set(r.S.st[i]) <= {0, 1, 7})
        self.assertEqual(sum(r.S.on[i]), 0)

    def test_things_built_on_it_stop_too(self):
        r, _ = self.kill()
        self.assertGreater(sum(at(1500, tech={'spark': 5000}).S.on[KI['castiron']]), 0)
        self.assertEqual(sum(r.S.on[KI['castiron']]), 0)

    def test_books_keep_it(self):
        r, i = self.kill(book=30)
        self.assertIn(6, set(r.S.st[i]) | {s for a in range(N) for _, s, _, _ in O.read(r.S.ev[i][a])} | ({6} if sum(r.S.men[i]) else set()))
        self.assertGreater(sum(b > 0 for b in r.S.book[i]), 0)

    def test_books_nobody_can_read_do_not_count(self):
        r = at(1500)
        S, i = r.S, KI['iron']
        for k in ('iron', 'write'):
            for a in range(N):
                S.men[KI[k]][a] = 0
                S.on[KI[k]][a] = False
        for a in range(N):
            S.book[i][a] = 30
            S.book[KI['write']][a] = 0
        r.y = 1520
        S.step()
        self.assertFalse(any(S.st[i][a] == 6 and not S.on[KI['write']][a] for a in range(N)))

    def test_forgotten_is_never_known_again_by_itself(self):
        """忘了以後又會，一定是有人教、照書做、逃難的人帶來，或重新想出來"""
        for J in (go(seed=3), go(seed=6, off=['ore'], dial={'plague': 4000, 'germ': 2500, 'tough': 300})):
            for E_ in J['tc']['ev']:
                for s in E_:
                    p = 0
                    for y, a, c, _ in O.read(s):
                        if p in (6, 7) and a in (2, 3, 4):
                            self.assertIn(c, (1, 2, 3, 4))
                        if p == 0 and a in (2, 3, 4):
                            self.assertIn(c, (1, 2, 3, 4, 11, 12))
                        p = a

    def test_old_machines_do_not_run_forever(self):
        J = go(seed=6, off=['ore'], dial={'plague': 4000, 'germ': 2500, 'tough': 300})
        for k in T.KEYS:
            for d in rows(J, k):
                for (y, s, _, _), b in zip(d, d[1:]):
                    if s == 5:
                        self.assertLessEqual(b[0] - y, T.NODES[k]['life'] + 20)
                        self.assertGreater(T.NODES[k]['life'], 0)

    def test_every_disaster_loss_points_to_a_real_event(self):
        J = go(seed=6, off=['ore'], dial={'plague': 4000, 'germ': 2500, 'tough': 300})
        n = 0
        for E_ in J['tc']['ev']:
            for c, s in enumerate(E_):
                for y, a, cause, r in O.read(s):
                    if cause == 5 and r >= 0:
                        self.assertLessEqual(J['ev'][r]['y'], y)
                        self.assertIn(c, [G.o2(J['ev'][r]['h'], i) for i in range(0, len(J['ev'][r]['h']), 10)])
                        n += 1
                    elif cause == 6 and r >= 0:
                        self.assertLess(r, len(J['st']))
                        n += 1
        self.assertGreater(n, 5)

    def test_no_books_forget_more(self):
        t = {'teach': 400}
        a, b = (sum(sum(go(seed=s, tech=dict(t, copy=c))['tc']['lost']) for s in (3, 5)) for c in (1000, 0))
        self.assertGreater(b, a)

    def test_nobody_forgets_when_switched_off(self):
        J = go(seed=7, off=['loss'])
        self.assertFalse(any(c in (5, 6) for E_ in J['tc']['ev'] for s in E_ for _, _, c, _ in O.read(s)))

    def test_refugees_carry_skills(self):
        r = at(1500)
        S, i = r.S, KI['iron']
        for a in range(1, N):
            S.men[i][a] = S.book[i][a] = 0
            S.on[i][a] = False
        S.men[i][0] = 200
        S.move(0, 9, 30000, 100000)
        r.y = 1520
        S.step()
        self.assertGreater(S.men[i][9], 0)
        self.assertEqual(O.read(S.ev[i][9])[-1][2], 4)

    def test_losing_power_loses_the_protection(self):
        r = at(2095, tech={'spark': 5000, 'open': 5000, 'ripe': 0, 'talk': 4000}, off=['ore', 'mind'])
        S = r.S
        a = next(c for c in range(N) if S.on[KI['electric']][c])
        self.assertIn('electric', r.tech(a))
        S.turn(E.ND[KI['electric']], a, 5, False)
        r.y += 5
        for k in ('men', 'book'):
            getattr(S, k)[KI['electric']] = [0] * N
        S.on[KI['electric']] = [False] * N
        S.d['spark'] = 0
        S.step()
        self.assertNotIn('electric', r.tech(a))


class Out(unittest.TestCase):
    def test_history_file(self):
        J = go(seed=3)
        H = dict(U=[[9999] * N for _ in T.OLD], K=[[9999] * N for _ in T.OLD], loss=[])
        O.history(H, J['tc']['ev'])
        t = T.OLD.index('iron')
        for c, d in enumerate(rows(J, 'iron')):
            s = O.spans(d)
            self.assertEqual(H['U'][t][c], s[0][0] if s else 9999)
            self.assertLessEqual(H['K'][t][c], H['U'][t][c])
        for l in H['loss']:
            for i in range(0, len(l['c']), 3):
                self.assertLess(l['c'][i + 1], l['c'][i + 2])
                self.assertGreater(l['c'][i + 1], H['U'][l['t'][0]][l['c'][i]] - 1 if l['t'][0] != 2 else -9999)

    def test_count_matches(self):
        J = go(seed=3)
        q = len(W.Y) - 1
        for k in ('iron', 'steam', 'electric'):
            n = sum(any(a <= W.Y[q] < b for a, b in O.spans(d)) for d in rows(J, k))
            self.assertEqual(J['tc']['count'][KI[k]][q * 3], E.num(n))


if __name__ == '__main__':
    unittest.main()

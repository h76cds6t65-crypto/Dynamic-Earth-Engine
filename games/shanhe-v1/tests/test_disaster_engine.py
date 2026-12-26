import hashlib
import json
import os
import random
import unittest

from src import disaster_engine_candidate as G
from src import disaster_rules_candidate as X
try:
    from tests.disaster_fixture import CONFIGS, mini
except ImportError:
    from disaster_fixture import CONFIGS, mini

W = G.World(mini())
CALM = CONFIGS[2]['dial']


def go(**c):
    return G.run(W, c)


def names(J, k=None):
    return [(e['y'], e['k'], e['c']) for e in J['ev'] if (k is None or G.KK[e['k']] == k) and e['f'] < 0]


class Same(unittest.TestCase):
    def test_same_input_same_output(self):
        random.seed(1)
        s = random.getstate()
        self.assertEqual(go(seed=5), G.run(mini(), {'seed': 5}))
        self.assertEqual(random.getstate(), s)

    def test_seed_matters(self):
        self.assertNotEqual(go(seed=5)['ev'], go(seed=6)['ev'])

    def test_vectors(self):
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'disaster_vectors.json')
        with open(f, encoding='utf-8') as g:
            want = json.load(g)
        for c, h in zip(CONFIGS, want):
            t = json.dumps(G.run(W, c), ensure_ascii=False, separators=(',', ':'))
            self.assertEqual(hashlib.sha256(t.encode()).hexdigest(), h, c)


class Dial(unittest.TestCase):
    def test_all_zero_means_no_disaster(self):
        J = go(dial=CALM)
        self.assertEqual(J['ev'], [])
        self.assertEqual(J['mv'], '')

    def test_more_keeps_the_old_ones(self):
        """次數調高，原本的地震都還在，只是多了新的。"""
        a, b = ({(y, e['key']) for r in [G.Run(W, dict(dial=dict(CALM, quake=q)))] for y in range(0, 300) for e in r.draw(y)} for q in (1000, 3000))
        self.assertTrue(a)
        self.assertTrue(a < b)
        self.assertGreater(len(b), 2 * len(a))

    def test_other_kinds_do_not_move(self):
        a, b = go(off=['chain', 'state']), go(off=['chain', 'state'], dial=dict(storm=0))
        self.assertEqual([v[0] for v in names(a, 'erupt')], [v[0] for v in names(b, 'erupt')])
        self.assertEqual(names(b, 'storm'), [])

    def test_bad_numbers(self):
        for d in ({'quake': -1}, {'quake': 99999}, {'nope': 1}, {'quake': 1.5}):
            with self.assertRaises(ValueError):
                go(dial=d)

    def test_weak_houses_kill_more(self):
        c = [{'y': 50, 'k': 'quake', 'c': 7, 'mag': 82}]
        a, b = (go(dial=dict(CALM, house=h), add=c)['ev'][0]['d'] for h in (500, 2000))
        self.assertGreater(b, 3 * a)

    def test_earlier_guards_save_people(self):
        c = [{'y': 480, 'k': 'storm', 'c': 11, 'wind': 150}]
        a, b = (go(dial=dict(CALM, ahead=h), add=c)['ev'][0]['d'] for h in (0, 200))
        self.assertLess(b * 4, a)


class Place(unittest.TestCase):
    def test_happens_where_it_was_put(self):
        J = go(dial=CALM, add=[{'y': 50, 'k': 'quake', 'c': 7, 'mag': 78}])
        e = J['ev'][0]
        self.assertEqual((e['y'], e['c'], e['p']), (50, 7, 'mine'))
        self.assertGreater(e['d'], 0)

    def test_no_river_no_breach(self):
        for e in go(dial=dict(CALM, flood=5000))['ev']:
            if G.KK[e['k']] == 'flood':
                self.assertIn(e['c'], range(12, 18))

    def test_chain_has_a_cause(self):
        J = go(add=CONFIGS[6]['add'])
        for i, e in enumerate(J['ev']):
            if e['f'] >= 0:
                self.assertLess(e['f'], i)
                self.assertTrue(X.leads(G.KK[e['k']], G.KK[J['ev'][e['f']]['k']]), e)
        self.assertTrue(any(e['f'] >= 0 for e in J['ev']))
        self.assertFalse(any(e['f'] >= 0 for e in go(off=['chain'], add=CONFIGS[6]['add'])['ev']))


class Effect(unittest.TestCase):
    big = [{'y': 120, 'k': 'drought', 'c': 9, 'size': 3, 'years': 4}, {'y': 121, 'k': 'plague', 'c': 0, 'fresh': 1}]

    def test_people_and_trade_fall_then_come_back(self):
        R = G.Run(W, dict(dial=CALM, off=['state'], add=self.big))
        low = {}
        for y in R.steps(10):
            low[y] = (sum(R.now(c) for c in range(W.n)), sum(R.tr(c) for c in range(W.n)))
        self.assertLess(low[130][0], 0.9 * low[110][0])
        self.assertLess(low[130][1], 0.9 * low[110][1])
        self.assertGreater(low[190][1], 0.95 * low[110][1])
        self.assertGreater(low[190][1] / low[110][1], low[190][0] / low[110][0])
        self.assertGreater(low[400][0], 0.97 * low[110][0])

    def test_state_loses_trust(self):
        R = G.Run(W, dict(dial=CALM, add=self.big))
        o = {}
        for y in R.steps(5):
            o[y] = (R.R[1]['order'], R.R[1]['pot'])
        self.assertLess(o[125][0], o[115][0] - 100)

    def test_relief_costs_money_and_saves_lives(self):
        f = lambda r: next(e['d'] for e in go(dial=dict(CALM, relief=r), add=self.big[:1])['ev'])
        self.assertLess(f(1000), f(0))

    def test_disasters_shorten_dynasties(self):
        a = [G.run(W, dict(seed=s, dial=CALM))['stat']['life'] for s in range(8)]
        b = [G.run(W, dict(seed=s, dial=dict(drought=3000, plague=4000)))['stat']['life'] for s in range(8)]
        self.assertGreater(sum(v[0] for v in b), sum(v[0] for v in a))

    def test_state_off(self):
        J = go(off=['state'], add=self.big)
        self.assertEqual(J['lo'], [])

    def test_lost_places_belong_to_somebody(self):
        for c, a, b, r, ref in go(dial=dict(drought=4000, plague=4000, tough=300))['lo']:
            self.assertLess(a, b)
            self.assertIn(r, (1, 2))
            self.assertNotEqual(ref, -1)

    def test_books_balance(self):
        R = G.Run(W, CONFIGS[3])
        R.run()
        L = [dict(kind=e['k'], year=e['y'], ref=e['ref'], hit=[(h[0], h[1], h[2], h[3], h[1] - h[2] - h[3]) for h in e['hit']], **({'from': e['frm']} if 'frm' in e else {})) for e in R.LOG]
        self.assertTrue(L)
        self.assertEqual(X.audit(L), [])


if __name__ == '__main__':
    unittest.main()

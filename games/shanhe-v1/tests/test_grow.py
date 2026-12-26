"""長大、成家年齡、典妻、搶親、現代。用法：python3 -m unittest tests.test_grow"""
import copy, unittest
from src import valley_candidate as V, life_candidate as L
from src import saga_candidate as S
from src import wed_candidate as W, grow_candidate as R
ALL = [(so, era, c) for so in S.B['order'] for era in S.B['cls'][so] for c in S.B['cls'][so][era]]; ERAS = ['stone', 'iron', 'song', 'clean', 'now']
def O(seed, so='farm', era='song', cls='tenant', sex='f', die=1): return dict(seed=seed, so=so, era=era, cls=cls, sex=sex, die=die)
def grow(o, age, by='c'):
    """照慣例長到 age 歲；沒活到就換種子。"""
    for j in range(60):
        g = S.genesis({**o, 'seed': f"{o['seed']}.{j}"})
        for _ in range(400):
            if g['lab']: S.do(g, 'labauto', {})
            elif g['over']: break
            elif S.yr(g, g['who']) >= age: return g
            elif g['wd']: S.do(g, 'wedauto', dict(by=by))
            else: S.do(g, 'pass', dict(by=by))
    raise AssertionError('長不大')
def avg(l): return sum(l) / len(l)
def spouse(s, y=26):
    """讓這個人和一個大人成家。"""
    w = s['who']; s['ev'] = []; i = S.bring(s, S.mate(s, s['p'][w]['sx'], y, 'tt')); W.link(s, w, i, way='plain', live='his'); return i
def baby(s, y=5):
    w = s['who']; a = s['p'][w]; o = a['sp']; k = S.person(s, 'f', s['t'] - 4 * y, a['dna']); s['p'][k].update(ma=w if a['sx'] == 'f' else o, pa=o if a['sx'] == 'f' else w, nd=1, nm='小試'); return k

class Content(unittest.TestCase):
    def test_every_home_has_a_way_to_grow(self):
        self.assertEqual(64, len(ALL))
        for so, era, c in ALL:
            w = R.X['way'][so][era][c]; self.assertTrue(w['n'] and w['by'] and len(w["tx"]) >= 8)
            for sx in 'mf':
                for b in w[sx]: self.assertTrue(all(0 <= n <= 11 for n in b) and sum(b) <= 12, (so, era, c, sx))
    def test_class_changes_the_day(self):
        g = lambda so, e, c, sx, b: R.X['way'][so][e][c][sx][b]
        self.assertGreater(g('farm', 'song', 'lord', 'm', 2)[1], g('farm', 'song', 'owner', 'm', 2)[1]); self.assertEqual(0, g('farm', 'song', 'tenant', 'm', 2)[1]); self.assertGreater(g('town', 'song', 'official', 'm', 2)[1], g('town', 'song', 'official', 'f', 2)[1])
        for so in S.B['order']:  # 時代越晚，十到十二歲的孩子讀書越久
            mid = dict(forage='common', tribe='common', farm='owner', herd='common', town='artisan')[so]; l = [sum(g(so, e, mid, sx, 2)[1] for sx in 'mf') for e in ERAS if e in S.B['cls'][so]]; self.assertEqual(l, sorted(l), so); self.assertGreater(l[-1], l[0])
        for so, era, c in ALL:
            if era == 'stone' or so == 'forage' and era != 'now': self.assertTrue(all(b[1] == 0 for sx in 'mf' for b in g(so, era, c, sx, slice(None))))
    def test_eras_do_not_leak(self):
        old = {k for k, e in S.EV.items() if 'now' not in e.get('era', ['now'])}; new = {k for k, e in S.EV.items() if e.get('era') == ['now']}; self.assertGreater(len(new), 40)
        for j, (so, era, c) in enumerate(ALL):
            s = S.auto(O(f'lk{j}', so, era, c, '')); did = {l[3]['e'] for l in s['log'] if l[1] == 'did'}; self.assertFalse(did & (old if era == 'now' else new), (so, era))
    def test_growth_rites_cover_childhood(self):
        for so, era, c in ALL:
            for sx in 'fm':
                n = [k for k, e in S.EV.items() if e['kind'] == 'rite' and 12 <= e['at'][0] <= 72 and all(v in e.get(q, [v]) for q, v in (('so', so), ('era', era), ('cls', c))) and e.get('sex', sx) == sx]; self.assertGreaterEqual(len(n), 5, (so, era, c, sx, n))

class Grow(unittest.TestCase):
    def test_hours(self):
        s = grow(O('hr', 'farm', 'song', 'tenant', 'm'), 10); w = s['who']; s['flag'] = {}; s['aim'] = 'food'; a = R.hours(s, w); self.assertEqual(12, sum(a)); s['aim'] = 'play'; b = R.hours(s, w); self.assertEqual(12, sum(b)); self.assertGreater(b[3], a[3]); self.assertLess(b[0], a[0])
        s['aim'] = 'lore'; self.assertEqual(0, R.hours(s, w)[1]); s['flag'] = dict(school=1); self.assertGreaterEqual(R.hours(s, w)[1], 4); s['flag'] = dict(school=1, noschool=1); self.assertEqual(0, R.hours(s, w)[1]); s['flag'] = dict(job=1); self.assertGreaterEqual(R.hours(s, w)[0], 7)
        for so, era, c in ALL:
            q = copy.deepcopy(s); q.update(so=so, era=era, cls=c)
            for f in ({}, dict(school=1), dict(noschool=1), dict(job=1)):
                for k in ('food', 'craft', 'lore', 'care', 'play'): q['flag'] = f; q['aim'] = k; h = R.hours(q, w); self.assertTrue(sum(h) == 12 and min(h) >= 0, (so, era, c, f, k, h))
    def test_food_and_work_change_height(self):
        s = grow(O('ht', 'farm', 'song', 'owner', 'f'), 6); w = s['who']; a, b, c = (copy.deepcopy(s) for _ in range(3)); a['p'][w]['gr'] = 80; b['p'][w]['gr'] = 25; c['p'][w]['gr'] = 80; c['flag']['job'] = 1
        for q in (a, b, c): q['t'] += 4; R.year(q)
        self.assertGreater(a['p'][w]['ht'], b['p'][w]['ht']); self.assertGreater(a['p'][w]['ht'], c['p'][w]['ht'])
    def test_rich_children_are_taller_and_now_is_tallest(self):
        def ht(era, c): return avg([s['p'][s['who']]['ht'] for s in (grow(O(f'th{j}', 'farm', era, c, 'm'), 18) for j in range(16))])
        lord, ten, now = ht('song', 'lord'), ht('song', 'tenant'), ht('now', 'owner'); self.assertTrue(40 < lord - ten < 160, (lord, ten)); self.assertGreater(now, ten + 40)
    def test_words(self):
        def zi(so, era, c, sx='m'): return avg([s['p'][s['who']]['zi'] for s in (grow(O(f'zi{j}', so, era, c, sx), 18) for j in range(6))])
        a = zi('town', 'song', 'official'); b = zi('farm', 'song', 'owner'); self.assertTrue(a > 1500 > b, (a, b)); self.assertEqual(0, zi('farm', 'song', 'tenant')); self.assertEqual(0, zi('farm', 'stone', 'owner')); self.assertGreater(zi('farm', 'now', 'tenant', 'f'), 2500)
    def test_height_never_shrinks_while_growing(self):
        for j, (so, era, c) in enumerate(ALL[::4]):
            s = S.auto(O(f'sh{j}', so, era, c, ''))
            for a in s['p'].values(): h = [n % 10000 for n in a['hh']]; y = [n // 10000 for n in a['hh']]; self.assertEqual(h, sorted(h)); self.assertEqual(y, sorted(set(y))); self.assertTrue(not y or y[-1] <= 18)
    def test_children_now_do_not_work(self):
        s = grow(O('nw', 'town', 'now', 'artisan', 'm'), 9); self.assertLessEqual(S.works(s, s['who']), 15); q = grow(O('nw', 'farm', 'song', 'tenant', 'm'), 12); self.assertGreater(S.works(q, q['who']), 20)

class Age(unittest.TestCase):
    def test_marriage_moves_later_with_technology(self):
        for so in S.B['order']:
            for sx in 'fm':
                l = []
                for era in [e for e in ERAS if e in S.B['cls'][so]]: l.append(avg([S.ripe(dict(so=so, era=era, cls=c), sx) for c in S.B['cls'][so][era]]))
                self.assertEqual(l, sorted(l), (so, sx)); self.assertGreaterEqual(l[0], 18); self.assertGreaterEqual(l[-1], l[0] + 3)
    def test_nobody_under_eighteen(self):
        for so, era, c in ALL:
            for sx in 'fm': self.assertGreaterEqual(S.ripe(dict(so=so, era=era, cls=c), sx), 18)
        for j, (so, era, c) in enumerate(ALL):
            s = S.auto(O(f'u{j}', so, era, c, ''), 'csr'[j % 3])
            for a in s['p'].values():
                for t, k, d in a['hist']:
                    if k in ('wed', 'wedout', 'bore', 'father', 'pawn', 'part'): self.assertGreaterEqual(t - a['b'], 72, (so, era, c, k))
    def test_mean_ages(self):
        def mean(era, sx, n=26):
            l = []
            for j in range(n):
                s = S.auto(O(f'mn{j}', 'town', era, 'artisan', sx)); a = s['p'][s['past'][0]['p']]; h = next((h for h in a['hist'] if h[1] == 'wed'), None)
                if h: l.append((h[0] - a['b']) / 4)
            return avg(l)
        a, b = mean('song', 'f', 60), mean('now', 'f'); self.assertTrue(18 <= a < 21, a); self.assertTrue(26 < b < 33, b); self.assertGreater(b, a + 6)
    def test_small_families_now(self):
        def kids(era): return avg([s['past'][0]['kids'] for s in (S.auto(O(f'fm{j}', 'town', era, 'artisan', 'f')) for j in range(50)) if s['past'][0]['q'] > 180])
        a, b = kids('song'), kids('now'); self.assertGreater(a, 5); self.assertLess(b, 2.4)

class Hard(unittest.TestCase):
    def test_pawn_from_his_side(self):
        s = grow(O('pm', 'farm', 'song', 'tenant', 'm'), 24); s['flag'] = {}; s['cls'] = 'tenant'
        if not s['p'][s['who']]['sp']: spouse(s)
        baby(s); w = s['who']; f = s['p'][w]['sp']; s['goods'] = 1; s['luck'] = 0; e = S.EV['pawn_m']; self.assertTrue(S.fits(s, e) and all(S.test(s, c) for c in e['if'])); k = {o['k'] for o in e['opts']}; self.assertIn('no', k); self.assertTrue(all(z[0] != 'pawn' for z in next(o for o in e['opts'] if o['k'] == 'no')['e']))
        S.apply(s, [['pawn', 3]], '', 'x'); self.assertEqual('away', s['p'][f]['at']); self.assertFalse(S.fertile(s, f)); W.year(s); W.year(s); self.assertEqual('away', s['p'][f]['at']); W.year(s); self.assertEqual('home', s['p'][f]['at']); self.assertEqual(1, s['flag']['pawnb']); self.assertNotIn('pawn', s['flag']); S.check(s)
    def test_pawn_from_her_side(self):
        s = grow(O('pf', 'town', 'clean', 'labor', 'f'), 24); s['flag'] = {}
        if not s['p'][s['who']]['sp']: spouse(s)
        w = s['who']; self.assertGreater(S.works(s, w), 0); S.apply(s, [['pawn', 3]], '', 'x'); self.assertEqual('home', s['p'][w]['at']); self.assertEqual(0, S.works(s, w)); self.assertFalse(S.fertile(s, w)); S.apply(s, [['flag', 'pawn', 0]], '', 'y'); self.assertGreater(S.works(s, w), 0); W.year(s); self.assertNotIn('pawnb', s['flag'])
    def test_seized_widow_can_go_home(self):
        s = grow(O('sz', 'farm', 'song', 'owner', 'f'), 24); w = s['who']
        if not s['p'][w]['sp']: spouse(s)
        k = baby(s); S.kill(s, s['p'][w]['sp'], 'gut'); e = S.EV['seize_f']; self.assertTrue(all(S.test(s, c) for c in e['if'])); S.apply(s, [['seize']], '', 'q'); m = W.cur(s); self.assertEqual('seize', m['way']); self.assertLess(m['lv'], 20); self.assertEqual('away', s['p'][k]['at']); self.assertTrue(all(S.test(s, c) for c in S.EV['seized']['if'])); S.check(s)
        q = copy.deepcopy(s); S.apply(s, [['unseize']], '', 'r'); self.assertEqual('', s['p'][w]['sp']); self.assertEqual('home', s['p'][k]['at']); S.check(s); S.apply(q, [['kidsin']], '', 'r'); self.assertEqual('home', q['p'][k]['at']); self.assertTrue(q['p'][w]['sp'])
    def test_adults_only(self):
        for k in ('pawn_m', 'pawn_f', 'pawn_in', 'pawn_out', 'pawn_back', 'seize_f', 'seized', 'seize_m'): self.assertGreaterEqual(S.EV[k]['age'][0], 20); self.assertTrue(set(S.EV[k]['era']) <= {'iron', 'song', 'clean'})
        self.assertIn('kidsin', [z[0] for o in S.EV['seized']['opts'] for z in o['e']])

class Now(unittest.TestCase):
    def test_birth_now_is_safe(self):
        d = {}
        for era in ('song', 'now'):
            n = dead = mom = cs = 0
            for j in range(260):
                s = S.genesis(O(f'bn{j}', 'town', era, 'artisan', '')); x = s['lab']['x']; S.do(s, 'labauto', {}); n += 1; dead += x['dead']; mom += x['mom'] == 'dead'; cs += any(l[1] == 'csec' for l in x['log'])
            d[era] = (dead / n, mom, cs / n)
        self.assertGreater(d['song'][0], d['now'][0] * 2); self.assertEqual(0, d['song'][2]); self.assertTrue(.04 < d['now'][2] < .5, d); self.assertLessEqual(d['now'][1], 1)
    def test_valley_keeps_four_eras(self): self.assertEqual([0, 0, 0, 0, 1], [e.get('saga', 0) for e in L.T['eras']])
    def test_most_children_grow_up_now(self):
        dead = 0
        for j in range(150): s = S.auto(O(f'mg{j}', 'town', 'now', 'labor', '')); dead += s['past'][0]['q'] < 60
        self.assertLess(dead, 14)
if __name__ == '__main__': unittest.main()

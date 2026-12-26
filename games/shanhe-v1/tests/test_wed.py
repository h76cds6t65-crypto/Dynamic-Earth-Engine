"""一輩子的婚姻：規則測試。python3 -m unittest tests.test_wed"""
import copy, json, unittest
from src import saga_candidate as S, valley_candidate as V
from tests.test_saga import O, ALL, run, reach
W, X = S.W, S.W.X
def wed(o, way=None, sex='m', by='c', want=None):
    """找到自己的婚事正在進行的一局；want 是想停在哪一步。"""
    for j in range(200):
        g = S.Life({**o, 'seed': f"{o['seed']}~{j}", 'sex': sex})
        for _ in range(130):
            s = g.s
            if s['lab']: g.send('labauto')
            elif s['wd']:
                if s['wd']['me'] and (not way or s['wd']['way'] == way) and (not want or W.step(s) == want): return g
                g.send('wed', dict(k=W.prefer(s, by))) if s['wd']['me'] and want else g.send('wedauto', dict(by=by))
            elif s['over']: break
            else: g.send('pass', dict(by=by))
    raise AssertionError((o, way, want))
def go(g, by='c'):
    ks = []
    while g.s['wd']: ks.append(W.step(g.s)); g.send('wed', dict(k=W.prefer(g.s, by)))
    return ks
def until(o, sex, f, by='c', n=160):
    """一直過到 f 成立。"""
    for j in range(n):
        g = S.Life({**o, 'seed': f"{o['seed']}^{j}", 'sex': sex})
        for _ in range(150):
            if g.s['who'] and f(g.s): return g
            if g.s['lab']: g.send('labauto')
            elif g.s['wd']: g.send('wedauto', dict(by=by))
            elif g.s['over']: break
            else: g.send('pass', dict(by=by))
    raise AssertionError('沒遇到')

class Content(unittest.TestCase):
    def test_every_home_has_a_way(self):
        self.assertEqual(64, len(ALL)); self.assertEqual(19, len(X['way'])); used = set()
        for so, era, c in ALL: used.add(X['map'][so][era][c])
        self.assertEqual({k for k in X['way']} - used, {'again'} | ({'civil'} - used))
    def test_steps_differ_by_class(self):
        n = lambda era, c: len(X['way'][X['map']['farm'][era][c]]['steps'])
        self.assertEqual((14, 5, 2), (n('iron', 'lord'), n('iron', 'tenant'), n('iron', 'bond'))); self.assertGreater(n('song', 'lord'), n('song', 'tenant')); self.assertNotEqual(X['map']['farm']['song']['lord'], X['map']['farm']['song']['tenant'])
        self.assertIn('lord', X['way'][X['map']['farm']['iron']['tenant']]['steps']); self.assertNotIn('lord', X['way']['rites']['steps'])  # 佃農要先問主家
    def test_steps_are_usable(self):
        for k, w in X['way'].items():
            for st in w['steps'] + w['sub']: self.assertIn(st, X['step'], k)
            for c in w['price'].values(): self.assertGreaterEqual(c, 0)
        for k, p in X['step'].items():
            if k != 'pick': self.assertGreaterEqual(len(p['opts']), 2, k); self.assertEqual(len({o['k'] for o in p['opts']}), len(p['opts']), k)
            for o in p['opts']: self.assertTrue(o['t'], k); self.assertEqual('p' in o, 'ok' in o and 'no' in o, (k, o['k']))
    def test_what_is_left_out(self):
        """沒有做的事：童養媳、指腹為婚、典妻、賣妻、搶親。"""
        t = json.dumps([X, S.EV], ensure_ascii=False)
        for w in ('童養媳', '指腹', '典妻', '搶婚', '搶親', '冥婚'): self.assertNotIn(w, t)
    def test_married_life_is_for_grown_ups(self):
        for k in ('mil', 'mil_m', 'dowuse', 'homev', 'noson_m', 'noson_f', 'conc2', 'sent', 'sent_m', 'hehe', 'apart_f', 'apart_t', 'apart_h', 'serving', 'served', 'zhui', 'rich_w', 'ginger', 'oldlove', 'kidwed', 'widow_m', 'widow_f', 'widow_h'): self.assertGreaterEqual(S.EV[k]['age'][0], 18, k)

class Way(unittest.TestCase):
    def test_every_way_can_finish(self):
        done = set()
        for so, era, c in ALL:
            for sex in 'fm':
                ok = 0
                for j in range(90):
                    s = S.genesis(O(f'wf{j}', so, era, c, sex)); way = ''
                    for _ in range(120):
                        if s['lab']: S.do(s, 'labauto', {})
                        elif s['over'] or s['who'] and s['p'][s['who']]['sp']: break
                        elif s['wd']: way = s['wd']['way']; S.do(s, 'wedauto', dict(by='c'))
                        else: S.do(s, 'pass', dict(by='c'))
                    if s['who'] and s['p'][s['who']]['sp']: ok = 1; done.add(way); S.check(s); break
                self.assertTrue(ok, (so, era, c, sex))
        self.assertGreaterEqual(len(done), 14, done)
    def test_landlord_and_tenant(self):
        a = go(wed(O('lt', 'farm', 'iron', 'lord'), 'rites')); b = go(wed(O('lt', 'farm', 'iron', 'tenant'), 'lease'))
        self.assertTrue({'omen8', 'deposit', 'up', 'bow', 'cup', 'back'} <= set(X['way']['rites']['steps'])); self.assertEqual('pick', a[0]); self.assertIn('lord', b); self.assertNotIn('omen8', b)
    def test_bond_pair_is_chosen_by_the_master(self):
        g = wed(O('bd', 'farm', 'iron', 'bond'), 'given'); self.assertEqual('told', W.step(g.s)); self.assertEqual(1, len(g.s['wd']['c'])); go(g); m = W.cur(g.s); self.assertEqual(('master', 0), (m['live'], m['bp']))
    def test_nothing_else_until_it_is_decided(self):
        g = wed(O('bl', 'farm', 'song', 'owner')); a = V.digest(g.s)
        for op, x in (('pass', dict(by='c')), ('aim', dict(k='work')), ('wed', dict(k='nope')), ('seek', {}), ('wedauto', dict(by='z'))):
            with self.assertRaises(V.Rejected): g.send(op, x)
        self.assertEqual(a, V.digest(g.s))
    def test_grown_only(self):
        for j, (so, era, c) in enumerate(ALL * 2):
            g = S.genesis(O(f'gw{j}', so, era, c))
            for _ in range(240):
                if g['lab']: S.do(g, 'labauto', {})
                elif g['wd']: self.assertGreaterEqual(S.yr(g, g['wd']['p']), 18); self.assertTrue(all(z['y'] >= 18 for z in g['wd']['c'])); S.do(g, 'wedauto', dict(by='csr'[j % 3]))
                elif g['over']: break
                else: S.do(g, 'pass', dict(by='csr'[j % 3]))
            for a, m in g['mr'].items(): self.assertGreaterEqual(m['t'] - g['p'][a]['b'], 72)
    def test_seek(self):
        g = until(O('sk', 'farm', 'iron', 'owner'), 'm', lambda s: S.may(s) and not s['ev']); g.send('seek', {}); self.assertEqual(1, g.s['wd']['me'])
        with self.assertRaises(V.Rejected): S.Life(O('sk2')).send('seek', {})
    def test_save_in_the_middle(self):
        g = wed(O('sm', 'farm', 'song', 'lord'), 'rites', want='price'); h = S.Life.load(json.loads(json.dumps(g.save()))); self.assertEqual(V.digest(g.s), V.digest(h.s)); go(g); go(h); self.assertEqual(V.digest(g.s), V.digest(h.s))
    def test_asking_around_finds_the_truth(self):
        n = [0, 0]
        for j in range(90):
            g = wed(O(f'dg{j}', 'farm', 'song', 'owner'))
            if g.s['wd']['way'] == 'given': continue  # 中間淪為奴婢的，由主人配
            g.send('wed', dict(k='dig')); n[g.s['wd']['tru']] += 1; self.assertEqual(1, g.s['wd']['dig']); self.assertNotIn('dig', [o['k'] for o in W.opts(g.s)])
        self.assertTrue(.3 < n[1] / sum(n) < .85, n)
    def test_bad_match_can_be_dropped(self):
        g = wed(O('dr', 'farm', 'iron', 'lord'), 'rites', want='look'); q = g.s['wd']['q']; g.send('wed', dict(k='cloth')); self.assertTrue(not g.s['wd'] or q in g.s['wd']['off'] and g.s['wd']['n'] == 0)

class Money(unittest.TestCase):
    def at(self, so='farm', era='iron', c='tenant', sex='m', goods=None):
        g = wed(O('mn', so, era, c), sex=sex, want='price'); g = copy.deepcopy(g)
        if goods is not None: g.s['goods'] = goods
        return g
    def test_pay_in_full(self):
        g = self.at(c='owner', goods=200); n = g.s['wd']['ask']; self.assertGreater(n, 0); S.do(g.s, 'wed', dict(k='pay')); self.assertEqual(200 - n, g.s['goods']); self.assertEqual(n, g.s['wd']['paid'])
    def test_poor_need_another_way(self):
        g = self.at(goods=0); k = {o['k'] for o in W.opts(g.s)}; self.assertNotIn('pay', k); self.assertTrue({'kin', 'loan', 'quit'} <= k); S.do(g.s, 'wed', dict(k='loan')); self.assertGreater(g.s['flag']['debt'], 0)
    def test_half_now_is_owed_later(self):
        g = self.at(goods=10); g.s['wd']['ask'] = 15; S.do(g.s, 'wed', dict(k='part')); self.assertEqual((8, 7), (g.s['wd']['paid'], g.s['wd']['owe'])); go2 = g.s
        while go2['wd']: S.do(go2, 'wed', dict(k=W.prefer(go2, 'c')))
        self.assertEqual(7, W.cur(go2)['owe']) if go2['p'][go2['who']]['sp'] else None
    def test_man_marries_in(self):
        for j in range(30):
            g = wed(O(f'up{j}', 'farm', 'iron', 'tenant'), want='price'); s = copy.deepcopy(g.s); s['goods'] = 0; s['wd']['c'][s['wd']['q']]['bro'] = 0; self.assertIn('join', [o['k'] for o in W.opts(s)]); S.do(s, 'wed', dict(k='join'))
            if s['wd']: self.assertEqual('enter', W.step(s)); S.do(s, 'wed', dict(k=W.prefer(s, 'c')))
            if s['who'] and s['p'][s['who']]['sp']: self.assertEqual('hers', W.cur(s)['live']); self.assertTrue(s['nat']); S.check(s); return
        self.fail('no uxorilocal wedding')
    def test_work_instead_of_gifts(self):
        g = wed(O('hr', 'herd', 'iron', 'hand'), want='price'); s = copy.deepcopy(g.s); s['goods'] = 0; S.do(s, 'wed', dict(k='work')); self.assertGreaterEqual(s['wd']['sv'], 1)
    def test_dear_grain_makes_cheap_brides(self):
        g = self.at(c='owner'); s = g.s; c = s['wd']['c'][s['wd']['q']]; v = []
        for l in range(4): s['luck'] = l; v.append(W.price(s, c))
        self.assertEqual(sorted(v), v); self.assertLess(v[0], v[3])
    def test_dowry_is_hers(self):
        g = self.at(c='owner', sex='f'); s = g.s; S.do(s, 'wed', dict(k='all')); self.assertGreaterEqual(s['wd']['dw'], s['wd']['ask'])
        while s['wd']: S.do(s, 'wed', dict(k=W.prefer(s, 'c')))
        if s['p'][s['who']]['sp']:
            dw = W.cur(s)['dw']; self.assertGreater(dw, 0); a = S.cl(s); W.part(s, 'her'); self.assertEqual({}, s['nat']); self.assertEqual(S.cl(s)['goods'] * 3 // 10 + dw, s['goods']); S.check(s)

class Married(unittest.TestCase):
    def test_three_reasons_not_to_be_sent_away(self):
        g = until(O('sf', 'farm', 'iron', 'owner'), 'f', lambda s: s['p'][s['who']]['sp'] and s['nat']); s = g.s; m = W.cur(s); m['mourn'] = 0; self.assertIn(W.safe(s), ('', 'none')); m['mourn'] = 1; self.assertEqual('mourn', W.safe(s)); m['mourn'] = 0; s['cls'] = 'lord'; m['c0'] = 'tenant'; self.assertEqual('poor', W.safe(s))
    def test_affection_moves_both_ways(self):
        v = []
        for j in range(120):
            s = run(O(f'lv{j}', 'farm', 'iron', 'owner', 'm'), lambda s: s['who'] and W.cur(s) and s['t'] - W.cur(s)['t'] >= 40)
            if s['who'] and W.cur(s): v.append(W.cur(s)['lv'])
        self.assertGreater(len(v), 10); self.assertLess(min(v), 45); self.assertGreater(max(v), 65); self.assertGreater(100, max(v))
    def test_foragers_part_easily(self):
        n = {}
        for so in ('forage', 'farm'):
            a = b = 0
            for j in range(120):
                s = run(O(f'pt{j}', so, 'iron', 'common' if so == 'forage' else 'owner')); p = s['past'][0]; h = s['p'][p['p']]['hist']; a += any(x[1] == 'wed' for x in h); b += any(x[1] == 'part' for x in h)
            n[so] = b / a
        self.assertGreater(n['forage'], .25); self.assertLess(n['farm'], .15)
    def test_concubines_only_in_rich_houses(self):
        for so, era, c in ALL:
            if c in W.RICH: continue
            for j in range(4): self.assertFalse(any(a.get('co') for a in run(O(f'cc{j}', so, era, c, 'm'), by='r')['p'].values()) and c not in ('owner', 'artisan'), (so, era, c))
        g, e = reach(O('cq', 'town', 'song', 'merchant', 'm'), 'noson_m'); self.assertIn('conc', [o['k'] for o in S.EV['noson_m']['opts']])
    def test_levirate_is_a_choice(self):
        g, e = reach(O('le', 'herd', 'iron', 'common', 'f'), 'widow_h'); k = [o['k'] for o in S.opts(g.s, e)]; self.assertGreaterEqual(len(k), 3); s = g.s; W.levir(s, 'x'); self.assertTrue(s['p'][s['who']]['sp']); self.assertEqual('levir', W.cur(s)['way']); self.assertGreaterEqual(S.yr(s, s['p'][s['who']]['sp']), 18); S.check(s)
    def test_widow_keeps_or_goes(self):
        g, e = reach(O('wq', 'farm', 'song', 'tenant', 'f'), 'widow_f'); self.assertGreaterEqual(len(S.opts(g.s, e)), 3); s = copy.deepcopy(g.s); W.zhao(s, 'z'); self.assertEqual(('door', 'hers'), (W.cur(s)['way'], W.cur(s)['live'])); S.check(s)
    def test_service_ends(self):
        g, e = reach(O('sv', 'herd', 'iron', 'common', 'm'), 'served'); m = W.cur(g.s); self.assertEqual((1, 0), (m['due'], m['sv'])); s = g.s; q = s['goods']; W.svend(s, 'go'); self.assertEqual('his', m['live']); self.assertGreater(s['goods'], q); S.check(s)
    def test_cautious_landlords_marry_too(self):
        n = 0
        for j in range(40): s = run(O(f'cl{j}', 'farm', 'iron', 'lord', 'm'), by='s'); n += any(x[1] == 'wed' for x in s['p'][s['past'][0]['p']]['hist'])
        self.assertGreater(n, 8)
    def test_children_marry_too(self):
        g, e = reach(O('kw', 'farm', 'song', 'owner', 'm'), 'kidwed'); g.send('choose', dict(i=e['i'], k=S.opts(g.s, e)[0]['k'])); s = g.s; self.assertTrue(s['wd'] and not s['wd']['me']); p = s['wd']['p']; self.assertIn(p, S.kids(s, s['who'])); self.assertGreaterEqual(S.yr(s, p), 18); self.assertLess(len(s['wd']['steps']), len(X['way'][s['wd']['way']]['steps']) + 1); g.send('wedauto', {}); S.check(g.s)
    def test_dead_children_get_no_wedding(self):
        g, e = reach(O('dk', 'farm', 'song', 'owner', 'm'), 'kidwed'); s = copy.deepcopy(g.s); S.kill(s, e['x'], 'pox'); self.assertNotIn(e['i'], [z['i'] for z in s['ev']]); S.check(s)
    def test_same_life_both_languages_needs_same_data(self): self.assertEqual({'schema', 'note', 'map', 'way', 'step', 'hid'}, set(X))

class Rates(unittest.TestCase):
    def test_poor_men_marry_late_or_never(self):
        n = {}
        for c in ('lord', 'tenant'):
            a = []; nev = al = 0
            for j in range(260):
                s = run(O(f'pr{j}', 'farm', 'song', c, 'm')); p = s['past'][0]; h = [x for x in s['p'][p['p']]['hist'] if x[1] == 'wed']
                if h: a.append((h[0][0] - s['p'][p['p']]['b']) / 4)
                if p['q'] >= 180: al += 1; nev += not h
            n[c] = (sum(a) / len(a), nev / al)
        self.assertGreater(n['tenant'][0], n['lord'][0] + 1); self.assertGreater(n['tenant'][1], n['lord'][1] + .03)
if __name__ == '__main__': unittest.main()

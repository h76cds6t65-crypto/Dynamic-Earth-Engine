"""河谷玩法候選的測試。在資料夾根目錄執行 python3 -m unittest tests.test_valley -v"""
import copy, json, pathlib, re, shutil, subprocess, unittest
from src import genome_candidate as G, valley_candidate as V
from tests import fuzz_valley as F
ROOT = pathlib.Path(__file__).resolve().parent.parent
def go(g, op, **a):
    try: return g.send(op, a)
    except V.Rejected as e: return str(e)
def events(g, want):
    for i, x in sorted(g.s['ev'].items()):
        for k in want.get(x['e'], []):
            if not isinstance(go(g, 'choose', id=i, k=k), str): break
def idle(who='observer', seed='river-valley-1'):
    g = V.Game(seed, who)
    while g.s['t'] < V.END: g.send('step')
    return g

class Genome(unittest.TestCase):
    def test_round_trip_and_tamper(self):
        for i in range(200):
            g = G.founder('t', i, V.W['pool']); c = G.encode(g); self.assertEqual(G.decode(c), g); self.assertEqual(len(c), 165)
        with self.assertRaises(ValueError): G.decode(c[:-1] + ('0' if c[-1] != '0' else '1'))
    def test_same_birth_same_child(self):
        a, b = G.founder('t', 1, {}), G.founder('t', 2, {}); self.assertEqual(G.child('w', 'b', a, b), G.child('w', 'b', a, b)); self.assertNotEqual(G.child('w', 'b', a, b), G.child('w', 'c', a, b))
    def test_recessive_quarter(self):
        i = [x[0] for x in G.LOCI].index('M01'); base = G.founder('t', 1, {}); car = tuple((0, 1) if j == i else p for j, p in enumerate(base))
        n = sum(G.express(G.child('q', k, car, car))['M01'] for k in range(12000)) / 12000; self.assertAlmostEqual(n, .25, delta=.015)
    def test_every_allele_from_a_parent(self):
        a, b = G.founder('t', 1, {}), G.founder('t', 2, {}); d = [abs(x - min(p, key=lambda z: abs(z - x))) for k in range(300) for c, m, f in zip(G.child('p', k, a, b), a, b) for x, p in ((c[0], m), (c[1], f))]
        self.assertLessEqual(max(d), 16); self.assertLess(sum(z > 0 for z in d) / len(d), .001)
    def test_family_line(self):
        s = V.genesis(); g = {p: G.decode(s['people'][p]['dna']) for p in ('shen-po', 'shen-he', 'shen-miao')}; near = lambda c, p: sum(min(abs(x[0] - z) for z in y) <= 16 for x, y in zip(g[c], g[p]))
        self.assertEqual(near('shen-he', 'shen-po'), 48); self.assertEqual(near('shen-miao', 'shen-he'), 48)
    def test_looks_do_not_change_outcome(self):
        """只換外貌基因，一整年的帳目與結局不變。"""
        g0 = V.Game('river-valley-1', 'shen-he'); g = list(V.genome('river-valley-1', 'shen-he')); g = tuple((255 - a, 255 - b) if i < 30 else (a, b) for i, (a, b) in enumerate(g)); g1 = V.Game('river-valley-1', 'shen-he', looks={'shen-he': G.encode(g)})
        self.assertNotEqual(g0.s['people']['shen-he']['dna'], g1.s['people']['shen-he']['dna'])
        while g0.s['t'] < V.END: g0.send('step'); g1.send('step')
        for k in ('acc', 'vill', 'flags', 'projects', 'rel'): self.assertEqual(g0.s[k], g1.s[k], k)

class World(unittest.TestCase):
    def test_nobody_helps(self):
        s = idle().s; self.assertEqual(s['t'], 36); self.assertGreaterEqual(V.flag(s, 'deaths'), 5); self.assertGreater(V.flag(s, 'short_B'), 150)
    def test_rejected_command_changes_nothing(self):
        g = V.Game('x', 'shen-he'); d = V.digest(g.s)
        for op, a in (('project', dict(v='A', kind='canal')), ('policy', dict(kind='EXPAND', v='A', ex='alice', lv=3)), ('evac', {}), ('sign', dict(who='shen-miao')), ('nope', {}), ('sell_home', dict(q=1000))):
            with self.assertRaises(V.Rejected): g.send(op, a)
        self.assertEqual(V.digest(g.s), d); self.assertEqual(g.cmds, [])
    def test_save_load_and_tamper(self):
        _, g = F.make(200, 7); d = json.loads(json.dumps(g.save())); self.assertEqual(V.digest(V.Game.load(d).s), d['digest']); g.save()['cmds'].append(['step', {}]); self.assertEqual(len(g.cmds), len(d['cmds']))
        d['cmds'] = d['cmds'][:-1]
        with self.assertRaises(V.Rejected): V.Game.load(d)
    def test_role_switch_keeps_world(self):
        g = V.Game('river-valley-1', 'ye-lan'); g.send('policy', dict(kind='MAINTAIN', v='A', ex='alice', lv=3)); g.send('step'); a = copy.deepcopy({k: g.s[k] for k in ('acc', 'vill', 'rel', 'contracts', 'policies', 't')}); g.send('switch', dict(to='shen-he')); g.send('switch', dict(to='ye-lan'))
        self.assertEqual(a, {k: g.s[k] for k in a}); g.send('switch', dict(to='shen-he'))
        with self.assertRaises(V.Rejected): g.send('stop', dict(id='A-MAINTAIN'))
        self.assertNotIn('book-cash', V.view(g.s, 'shen-he')['facts'])
    def test_hidden_facts_never_reach_the_view(self):
        """改動角色不知道的事，他的畫面一個字都不能變。"""
        for seed in range(6):
            _, g = F.make(90, 100 + seed); s = g.s
            for who in ('shen-he', 'lu-yuan', 'ye-lan', 'observer'):
                before = V.canonical(V.view(s, who)); z = copy.deepcopy(s); z['floodAt'] += 1; z['acc']['stash']['grain'] += 5
                if who != 'bob': z['acc']['B']['cash'] += 9; z['acc']['B']['grain'] += 9; z['vill']['B']['health'] = max(5, z['vill']['B']['health'] - 1) if V.W['people'].get(who, {}).get('home') != 'B' else z['vill']['B']['health']
                if who != 'ye-lan': z['acc']['A']['cash'] += 7; z['acc']['A']['mat'] += 3
                if who != 'observer' and not V.knows(s, who, 'book-grain'): z['acc']['A']['grain'] += 4; z['book']['A']['grain'] -= 4
                for f in z['facts']:
                    if who in V.W['people'] and not V.knows(s, who, f): z['facts'][f] = []
                self.assertEqual(before, V.canonical(V.view(z, who)), (seed, who))
    def test_events_always_have_a_free_choice(self):
        for k, e in V.EV['events'].items(): self.assertTrue(any('need' not in o for o in e['opts']), k)

class Delegation(unittest.TestCase):
    def chief(self, kind, ex, lv, n=12, seed='river-valley-1', **kw):
        g = V.Game(seed, 'ye-lan'); g.send('policy', dict(kind=kind, v='A', ex=ex, lv=lv, **kw))
        for _ in range(n): g.send('step')
        return g
    def test_decisions_ignore_what_nobody_knows(self):
        """負責人與委託人都不知道的事改了，決定與原因碼一個字都不能變。"""
        n = pact = 0; codes = set()
        for kind in V.W['policies']:
            for ex in ('alice', 'zhou-mu', 'lu-yuan', 'xu-zhiwei', 'he-an'):
                g = V.Game('b', 'ye-lan'); g.send('pact_offer', dict(share=50, help=1))
                if isinstance(go(g, 'policy', kind=kind, v='A', ex=ex, lv=min(3, V.W['policies'][kind]['max'])), str): continue
                while g.s['t'] < V.END:
                    s = g.s
                    for i, p in s['policies'].items():
                        who = (ex, 'ye-lan'); z = copy.deepcopy(s); z['floodAt'] += 1; z['acc']['stash']['grain'] += 5; z['acc']['B']['grain'] += 400; z['acc']['B']['cash'] += 9; z['acc']['lu']['grain'] += 30
                        if not any(V.knows(s, w, 'private-canal') for w in who): z['flags']['private'] = 6
                        if not any(V.knows(s, w, 'book-grain') for w in who): z['acc']['A']['grain'] += 4; z['book']['A']['grain'] -= 4
                        n += 1; pact += kind == 'WATER_SHARE' and s['pact']['st'] == 'ON'; a = V.decide(s, p); codes.add(a[1]); self.assertEqual(a, V.decide(z, z['policies'][i]), (kind, ex, s['t']))
                    g.send('step')
        self.assertGreater(n, 800); self.assertGreater(pact, 60); self.assertGreaterEqual(len(codes), 6)
    def test_never_signs_for_you(self):
        self.assertFalse({'pact_offer', 'pact_answer', 'choose', 'evac', 'disclose', 'lend', 'place'} & set(V.POLICY_OPS)); g = V.Game('x', 'ye-lan')
        with self.assertRaises(V.Rejected): V.do(g.s, 'ye-lan', 'disclose', dict(v='A'), via='A-REVIEW')
        self.assertEqual(V.W['policies']['EVACUATE']['max'], 2)
        with self.assertRaises(V.Rejected): g.send('policy', dict(kind='REVIEW', v='A', ex='shen-miao', lv=3))
    def test_every_cycle_has_one_reason(self):
        g = self.chief('EXPAND', 'zhou-mu', 3, 20); self.assertEqual([z[0] for z in g.s['plog']], list(range(20))); tx = json.loads((ROOT / 'content/valley/text.zh-Hant.json').read_text('utf-8'))['reason']; self.assertTrue({z[2] for z in g.s['plog']} <= set(tx))
    def test_budget_and_reserve(self):
        g = self.chief('EXPAND', 'zhou-mu', 3, 24)
        for i in range(0, 24, 4): self.assertLessEqual(sum(V.W['projects'][z[4]['kind']]['mat'] for z in g.s['plog'][i:i + 4] if z[2] == 'OK'), 40)
        self.assertGreaterEqual(g.s['acc']['A']['mat'], 0)
    def test_draft_waits_for_a_nod(self):
        g = self.chief('EXPAND', 'zhou-mu', 2, 1); self.assertEqual(len(g.s['drafts']), 1); self.assertFalse(V.active(g.s, 'A')); i = next(iter(g.s['drafts'])); g.send('draft_ok', dict(id=i)); self.assertTrue(V.active(g.s, 'A')); self.assertEqual(g.s['slots'], 3)
    def test_forecast_blocks_a_bad_sale(self):
        g = V.Game('river-valley-1', 'ye-lan'); g.send('pact_offer', dict(share=30, help=0)); g.send('policy', dict(kind='SELL_SURPLUS', v='A', ex='alice', lv=3, goal=dict(floor=2))); g.send('step'); g.send('gate', dict(q=12))
        for _ in range(6): g.send('step')
        c = [z[2] for z in g.s['plog']]; self.assertEqual(c[:3], ['NEED_HISTORY'] * 3); self.assertIn('FORECAST_SHORT', c); self.assertNotIn('OK', c)
    def test_who_you_pick_matters(self):
        a, b = self.chief('EXPAND', 'zhou-mu', 4), self.chief('EXPAND', 'lu-yuan', 4); k = lambda g: [z[4]['kind'] for z in g.s['plog'] if z[2] == 'OK']; self.assertEqual(k(a)[0], 'canal'); self.assertEqual(set(k(b)), {'farm'})
    def test_missing_grain_is_somewhere(self):
        g = self.chief('MAINTAIN', 'lu-yuan', 3, 20); self.assertGreater(g.s['acc']['stash']['grain'], 0); q = g.s['acc']['stash']['grain']; seen = V.view(g.s, 'ye-lan')['vill']['A']['grain']; true = g.s['acc']['A']['grain']; self.assertGreaterEqual(seen, true + q)
        for i in sorted(g.s['ev']): go(g, 'choose', id=i, k=V.EV['events'][g.s['ev'][i]['e']]['opts'][-1]['k'])
        g.send('audit', dict(v='A')); self.assertEqual(g.s['acc']['stash']['grain'], 0); self.assertEqual(g.s['acc']['A']['grain'], true + q); self.assertIn('stash', V.view(g.s, 'ye-lan')['facts'])
        self.assertEqual(self.chief('MAINTAIN', 'alice', 3, 20).s['acc']['stash']['grain'], 0)
    def test_no_lifetime_limit(self):
        g = self.chief('WATER_SHARE', 'zhou-mu', 3, 18); [g.send('policy', dict(kind=k, v='A', ex=e, lv=3)) for k, e in (('EXPAND', 'zhou-mu'), ('MAINTAIN', 'alice'))]
        while g.s['t'] < V.END: g.send('step')
        self.assertGreater(len(g.s['plog']), 32 + 20)

class Lives(unittest.TestCase):
    """三個身分都能靠合法手段達成全部目標；同一粒種子，結局不同。"""
    def test_a_farmer_without_power_saves_the_lowland(self):
        for seed in ('river-valley-1', 'b', 'c'):
            g = V.Game(seed, 'shen-he')
            while g.s['t'] < V.END:
                t = g.s['t']; events(g, dict(EV02=['less'], EV04=['school', 'craft'], EV16=['file'], EV18=['stay'], EV24=['talk']))
                if t == 0: go(g, 'talk', to='shen-po'); go(g, 'talk', to='ye-lan')
                if t == 1: go(g, 'tell', to='ye-lan', fact='old-record'); go(g, 'petition', kind='canal')
                if t in (2, 3, 4):
                    for p in ('ye-lan', 'alice', 'zhou-mu', 'xu-zhiwei'): go(g, 'sign', who=p)
                if t == 7: go(g, 'tell', to='bob', fact='old-record')
                if t > 7:
                    for i in V.active(g.s, 'A'): go(g, 'volunteer', project=i)
                    go(g, 'rest')
                go(g, 'tend'); g.send('step')
            self.assertEqual([x['ok'] for x in V.goals(g.s, 'shen-he')], [1] * 4, seed); self.assertEqual(V.flag(g.s, 'deaths'), 0); self.assertLess(V.flag(g.s, 'short_B'), V.flag(idle(seed=seed).s, 'short_B'))
    def test_a_chief_who_delegates(self):
        for seed in ('river-valley-1', 'b', 'c'):
            g = V.Game(seed, 'ye-lan')
            while g.s['t'] < V.END:
                t = g.s['t']; events(g, dict(EV01=['swap', 'lend'], EV03=['both'], EV05=['ask'], EV15=['pay'], EV20=['join'], EV24=['talk']))
                if t == 0: go(g, 'pact_offer', share=50, help=1); go(g, 'project', v='A', kind='canal'); go(g, 'focus', v='A', mode='build')
                if t == 1: go(g, 'audit', v='A'); go(g, 'policy', kind='WATER_SHARE', v='A', ex='zhou-mu', lv=3); go(g, 'policy', kind='EXPAND', v='A', ex='zhou-mu', lv=3)
                if t == 2: go(g, 'disclose', v='A'); go(g, 'talk', to='xu-zhiwei'); go(g, 'talk', to='xu-zhiwei')
                if t == 4: go(g, 'tell', to='bob', fact='old-record')
                if t == 25: go(g, 'policy', kind='WATER_SHARE', v='A', ex='zhou-mu', lv=3)
                go(g, 'rest'); g.send('step')
            self.assertEqual([x['ok'] for x in V.goals(g.s, 'ye-lan')], [1] * 4, seed)
    def test_a_merchant_repays(self):
        g = V.Game('river-valley-1', 'lu-yuan')
        while g.s['t'] < V.END:
            t = g.s['t']; events(g, dict(EV07=['split'], EV06=['pay', 'later'], EV08=['sorry'], EV24=['talk'])); L = g.s['acc']['lu']
            for i, c in sorted(g.s['contracts'].items()):
                if c['st'] == 'ACCEPT' and c['seller'] == 'lu': go(g, 'dispatch', id=i)
            if t % 3 == 1 and L['grain'] >= 30: go(g, 'offer', buyer='B', q=30, price=18)
            if g.s['acc']['lu']['cash'] > 40: go(g, 'repay', q=15)
            if g.s['acc']['lu']['grain'] < 30 and t < 30: go(g, 'imp', q=40)
            if t % 4 == 3: go(g, 'rest')
            while g.s['slots'] and not isinstance(go(g, 'haul'), str): pass
            g.send('step')
        self.assertEqual([x['ok'] for x in V.goals(g.s, 'lu-yuan')], [1] * 3)

class Hearts(unittest.TestCase):
    """壓力、關係與謀劃。"""
    def warm(self, g, p, close=80, trust=80):
        me = g.s['ctrl']; g.s['rel'][p + '>' + me] = [close, trust]; g.s['rel'][me + '>' + p] = [close, trust]
    def test_minors_are_never_in_romance_or_intrigue(self):
        for me in ('shen-he', 'lu-yuan', 'ye-lan'):
            g = V.Game('x', me); self.warm(g, 'shen-miao'); A = V.acts(g.s, me, 'shen-miao')
            for k, a in V.BD['acts'].items():
                if a['group'] in ('感情', '權謀', '職務'):
                    self.assertEqual(A[k]['no'], 'UNDERAGE', k); self.assertNotIn('pct', A[k]); r = go(g, 'plot', to='shen-miao', k=k) if a.get('scheme') else go(g, k, to='shen-miao', office='storeA'); self.assertIn(r, ('UNDERAGE', 'BAD_ARGS', 'NO_AUTHORITY'), k)
            self.assertNotIn('shen-miao', V.BD['likes'])
        for seed in range(12):
            _, g = F.make(200, 900 + seed); self.assertFalse([k for k in g.s['ties'] if 'shen-miao' in k and g.s['ties'][k] in ('lover', 'spouse')])
    def test_marriage_needs_both_sides(self):
        g = V.Game('x', 'ye-lan'); self.warm(g, 'bob', 100, 100); self.warm(g, 'alice', 100, 100)
        self.assertEqual(go(g, 'propose', to='bob'), 'TAKEN'); A = V.acts(g.s, 'ye-lan', 'alice')['propose']; self.assertEqual(A['pct'], 5); go(g, 'propose', to='alice'); self.assertEqual(V.spouse(g.s, 'ye-lan'), '')
        g = V.Game('x', 'shen-he'); self.warm(g, 'shen-po', 100, 100); self.assertEqual(V.acts(g.s, 'shen-he', 'shen-po')['court']['no'], 'KIN')
    def test_courtship_to_wedding(self):
        won = 0
        for i in range(12):
            g = V.Game(f'w{i}', 'shen-he'); self.warm(g, 'he-an', 90, 90); g.send('plot', dict(to='he-an', k='court'))
            while g.s['schemes'] and g.s['t'] < 12: events(g, {}); g.send('step')
            if V.tie(g.s, 'shen-he', 'he-an') == 'lover': go(g, 'propose', to='he-an')
            if V.spouse(g.s, 'shen-he') == 'he-an': won += 1; self.assertEqual(V.acts(g.s, 'shen-he', 'xu-zhiwei')['court']['no'], 'TAKEN')
        self.assertGreater(won, 5)
    def test_who_shares_the_weight(self):
        """朋友與伴侶讓人每旬輕鬆一點，仇人讓人更累。兩個核心一起寫反過，互相比對抓不到，所以直接測方向。"""
        def turn(kind):
            g = V.Game('w', 'shen-he'); g.s['people']['shen-he']['load'] = 300
            if kind: V.set_tie(g.s, 'shen-he', 'he-an', kind)
            V.minds(g.s); return g.s['people']['shen-he']['load']
        n = turn(''); self.assertEqual(turn('friend'), n - 2); self.assertEqual(turn('spouse'), n - 8); self.assertEqual(turn('rival'), n + 6)
    def test_acting_against_nature_costs(self):
        g = V.Game('x', 'shen-he'); g.s['facts']['book-cash'] = ['shen-he', 'ye-lan']; self.assertEqual(V.nature(g.s, 'shen-he', V.BD['acts']['blackmail']['ax']), [['care', 70], ['faith', 70]]); a = g.s['people']['shen-he']['load']; g.send('blackmail', dict(to='ye-lan')); self.assertEqual(g.s['people']['shen-he']['load'], a + 140 + 18)
        g = V.Game('x', 'lu-yuan'); self.assertEqual(V.nature(g.s, 'lu-yuan', V.BD['acts']['oust']['ax']), [['gain', -24]])
    def test_three_breaks_in_order(self):
        for load, ev in ((420, 'EV31'), (720, 'EV32'), (920, 'EV24')):
            g = V.Game('x', 'shen-he'); g.s['people']['shen-he']['load'] = load; g.send('step'); self.assertIn(ev, [x['e'] for x in g.s['ev'].values()])
            i = next(i for i, x in g.s['ev'].items() if x['e'] == ev); n = len(g.s['people']['shen-he']['hab']); g.send('choose', dict(id=i, k=V.EV['events'][ev]['opts'][0]['k'])); self.assertLess(g.s['people']['shen-he']['load'], load); self.assertEqual(len(g.s['people']['shen-he']['hab']) - n, int(ev != 'EV24'))
            g.send('step'); self.assertNotIn(ev, [x['e'] for x in g.s['ev'].values()])
    def test_habits_relieve_and_cost(self):
        for h, H in V.BD['habits'].items():
            g = V.Game('x', 'shen-he'); g.s['people']['shen-he'].update(load=600, hab=[h]); t = V.totals(g.s); g.send('cope', dict(habit=h)); self.assertEqual(g.s['people']['shen-he']['load'], 600 + H['load'] + 18, h); self.assertEqual(V.totals(g.s), t)
        with self.assertRaises(V.Rejected): g.send('cope', dict(habit='diary'))
    def test_blackmail_gives_a_reusable_hook(self):
        for i in range(20):
            g = V.Game(f'b{i}', 'lu-yuan'); g.s['facts']['book-cash'] = ['lu-yuan', 'ye-lan']
            if g.send('blackmail', dict(to='ye-lan'))['ok']: break
        self.assertEqual(V.hook(g.s, 'lu-yuan', 'ye-lan')[0], 2); c = g.s['acc']['lu']['cash']; g.send('favor', dict(to='ye-lan', want='loan')); self.assertEqual(g.s['acc']['lu']['cash'], c + 10); self.assertEqual(go(g, 'favor', to='ye-lan', want='loan'), 'TOO_SOON'); self.assertLess(V.rel(g.s, 'ye-lan', 'lu-yuan')[1], 20)
    def test_scolding_stops_the_hand_in_the_till(self):
        a = b = 0
        for i in range(12):
            for scold in (0, 1):
                g = V.Game(f's{i}', 'ye-lan'); g.send('policy', dict(kind='MAINTAIN', v='A', ex='lu-yuan', lv=3)); scold and g.send('scold', dict(to='lu-yuan'))
                for _ in range(3): g.send('step')
                if scold: b += g.s['acc']['stash']['grain']
                else: a += g.s['acc']['stash']['grain']
        self.assertGreater(a, 0); self.assertEqual(b, 0)
    def test_a_farmer_can_take_the_chair(self):
        """聯合眾人把首長換掉，位子、公庫與委託跟著換人。"""
        done = 0
        for i in range(30):
            g = V.Game(f'o{i}', 'shen-he')
            for p in ('alice', 'zhou-mu', 'lu-yuan'): self.warm(g, p, 90, 95)
            for p in ('alice', 'zhou-mu', 'lu-yuan', 'shen-po'): g.s['rel'][p + '>ye-lan'] = [10, 10]
            g.s['facts']['book-cash'] = ['shen-he', 'ye-lan']; g.send('plot', dict(to='ye-lan', k='oust'))
            while g.s['schemes'] and g.s['t'] < 10: events(g, {}); g.send('step')
            if V.holder(g.s, 'A') == 'shen-he': done += 1; g.send('gate', dict(q=20)); self.assertEqual(V.owner(g.s, 'A'), 'shen-he')
        self.assertGreater(done, 3)
    def test_shown_odds_hide_what_you_cannot_know(self):
        """還不熟的人，他的個性與心意不會從成功率裡洩漏出來。"""
        for who in ('shen-he', 'lu-yuan', 'ye-lan'):
            g = V.Game('x', who)
            for p in sorted(g.s['people']):
                if p == who or V.rel(g.s, who, p)[0] >= 20: continue
                a = V.canonical(V.acts(g.s, who, p)); z = copy.deepcopy(g.s); z['people'][p]['temper'] = [-x for x in z['people'][p]['temper']]; z['people'][p]['load'] = 650; self.assertEqual(a, V.canonical(V.acts(z, who, p)), (who, p))
    def test_others_act_on_their_own(self):
        kinds = set()
        for i in range(10):
            g = idle(seed=f'n{i}'); kinds |= {z['k'] for z in g.s['log']} & {'npc-break', 'visited'}; kinds |= set(g.s['ties'].values())
        self.assertTrue({'friend', 'visited'} <= kinds, kinds)

class Clients(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), '需要 Node.js')
    def test_javascript_core_is_identical(self):
        runs = [F.make(220, 500 + i)[0] for i in range(24)]; r = subprocess.run(['node', str(ROOT / 'tests/check_core.js')], input=json.dumps(runs), capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    def test_guides_point_at_real_places(self):
        ui = (ROOT / 'web/ui.js').read_text('utf-8') + (ROOT / 'web/map.js').read_text('utf-8') + (ROOT / 'web/desk.js').read_text('utf-8') + (ROOT / 'web/folk.js').read_text('utf-8'); L = json.loads((ROOT / 'content/valley/guides.json').read_text('utf-8'))['lessons']; ids = {l['id'] for l in L}
        dyn = {'nav.': 'nav.${i}', 'top.': 'top.${i}', 'preg.': 'preg.${op}', 'act.': 'act.${k}', 'person.act.': '', 'person.tell.': 'person.tell.${f}', 'person.': 'person.${p}', 'build.': 'build.${id}', 'policy.new.': 'policy.new.${x}', 'policy.ex.': 'policy.ex.${p}', 'policy.lv.': 'policy.lv.${i + 1}', 'home.petition.': "'home.petition.' + k2"}
        for l in L:
            self.assertLessEqual(len(l['steps']), 12); self.assertTrue(set(l.get('after', [])) <= ids)
            for st in l['steps']:
                self.assertLessEqual(len(st['say']), 40); self.assertLessEqual(len(st['why']), 60)
                for a in [st['anchor'], *st.get('if_missing', [])]: self.assertTrue(f"'{a}'" in ui or f'"{a}"' in ui or any(a.startswith(k) and v and v in ui for k, v in dyn.items()), a)
if __name__ == '__main__': unittest.main()

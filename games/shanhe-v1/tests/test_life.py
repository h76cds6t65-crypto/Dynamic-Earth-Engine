"""人的來處與離開：懷孕、生產、難產、過世、新生兒、創建人物。直接測方向與界線，不只比對兩個核心。"""
import copy, json, pathlib, unittest
from src import valley_candidate as V, life_candidate as L, genome_candidate as G
from tests import fuzz_valley as F
DNA = lambda k: G.encode(G.founder('t', k, V.W['pool']))
def made(**k):
    m = dict(name='林川', sex='f', age=27, home='A', job='farmer', likes='m', dna=DNA('a'), temper=[0] * 8, skill=[30] * 8, path=['loved', 'school', 'heal'], born=dict(year='fair', kind='easy', by='gran', place='home', se=0), wish=['child', 'fed'],
             mate=dict(name='阿河', sex='m', age=29, job='craft', dna=DNA('b'), temper=[0, 0, 40, 0, 0, 0, 0, 0], skill=[25] * 8, preg=23)); m.update(k); return m
def game(seed='x', era=None, **k): return V.Game(seed, 'me', (), None, made(**k), era)
SAFE = dict(k='iron', die=0)  # 只測成長時，用「不會有人因生產過世」的開局，免得測到一半人不在
def go(g, op, **a):
    try: g.send(op, a); return ''
    except V.Rejected as e: return str(e)
def quiet(g):
    for i in sorted(g.s['ev']): g.send('choose', dict(id=i, k=V.pick(g.s, i)))
def until_labor(g, n=12):
    while not g.s['labor'] and n: quiet(g); g.send('step'); n -= 1
    return next(iter(g.s['labor']), '')
def deliver(g, how='auto', name='小河'):
    i = until_labor(g)
    while g.s['labor'][i]['x']['st'] != 'name': g.send('labor', dict(id=i, k=how(g.s['labor'][i]['x']) if callable(how) else how))
    return g.send('labor', dict(id=i, k='name', name=name))['child']
def lab(n, care=60, k=27, nut=90, act=None, pos='ok', **q):
    out = []
    for i in range(n):
        g, m = G.express(G.founder('d', f'c{i}', V.W['pool'])), G.express(G.founder('d', f'm{i}', V.W['pool'])); x = L.lab_new(f'k{i}', g, m, 'mf'[i % 2], k, nut, pos, q.get('par', 0), 55, 250, 28, care, 1, 0)
        while x['st'] != 'name': L.lab_act(x, act(x) if act else L.lab_auto(x))
        out.append(x)
    return out
avg = lambda l, k: sum(x[k] for x in l) / len(l)


class Birth(unittest.TestCase):
    def test_a_child_is_one_new_person(self):
        g = game(); p0 = V.pop(g.s['vill']['A']); n0 = len(g.s['people']); c = deliver(g); s = g.s; q = s['people'][c]
        self.assertEqual(len(s['people']), n0 + 1); self.assertGreaterEqual(V.pop(s['vill']['A']), p0 + 1); self.assertEqual((s['who'][c]['mother'], s['who'][c]['father'], s['who'][c]['name']), ('me', 'mate', '小河')); self.assertEqual(q['age'], 0); self.assertEqual(q['born']['syn'], 0)
        self.assertFalse([i for i in s['preg'] if s['preg'][i]['m'] == 'me']); self.assertEqual(s['flags']['me_child'], 1); self.assertEqual(q['born']['w'], q['baby']['wl'][0]); V.check(s)
    def test_genes_come_from_both_parents(self):
        for seed in 'abcdef':
            g = game(seed); c = deliver(g); a, b, k = (G.decode(g.s['people'][p]['dna']) for p in ('me', 'mate', c)); off = sum(1 for i in range(G.N) if k[i][0] not in a[i] or k[i][1] not in b[i]); self.assertLessEqual(off, 1)
    def test_nobody_can_peek(self):
        """生出來以前，男女和長相都不能從畫面讀到。"""
        g = game(mate=dict(made()['mate'], preg=15)); a = V.canonical(V.view(g.s, 'me')); i = next(i for i in g.s['preg'] if g.s['preg'][i]['m'] == 'me'); P = g.s['preg'][i]; P['sex'] = 'f' if P['sex'] == 'm' else 'm'; P['dna'] = DNA('other'); P['pos'] = 'breech'; self.assertEqual(V.canonical(V.view(g.s, 'me')), a)
        self.assertNotIn(P['dna'], a)
    def test_time_waits_for_the_birth(self):
        g = game(); i = until_labor(g); self.assertEqual(go(g, 'step'), 'IN_LABOR'); self.assertEqual(go(g, 'labor', id=i, k='push'), 'BAD_ARGS'); self.assertEqual(go(g, 'labor', id=i, k='name', name='早了'), 'BAD_ARGS')
        while g.s['labor'][i]['x']['st'] != 'name': g.send('labor', dict(id=i, k='auto'))
        for bad in ('', ' 小雨', '123', 'x' * 9, 5, None): self.assertEqual(go(g, 'labor', id=i, k='name', name=bad), 'BAD_NAME')
        g.send('labor', dict(id=i, k='name', name='小雨')); self.assertEqual(go(g, 'labor', id=i, k='name', name='再一次'), 'STALE'); self.assertEqual(g.s['slots'], 0); g.send('step'); self.assertLessEqual(g.s['slots'], 2)
    def test_same_rules_for_everyone(self):
        """把決定交給接生的人，結果和非玩家自己生完全一樣。"""
        a = V.Game('y', 'observer', (), None, made()); b = V.Game('y', 'me', (), None, made()); n = 0
        while not [w for w in a.s['who'].values() if w.get('mother') == 'me']: a.send('step'); n += 1
        c = next(c for c, w in a.s['who'].items() if w.get('mother') == 'me'); self.assertEqual(a.s['people'][c]['born']['log'][0][1], 'begin'); d = deliver(b); self.assertEqual(b.s['people'][d]['dna'], a.s['people'][c]['dna'])
    def test_hunger_and_early_birth_make_small_babies(self):
        self.assertGreater(avg(lab(80, nut=95), 'w'), avg(lab(80, nut=40), 'w') + 250); self.assertGreater(avg(lab(80), 'w'), avg(lab(80, k=23), 'w') + 800); self.assertGreater(avg(lab(80, k=27), 'c5'), avg(lab(80, k=22), 'c5'))
    def test_steady_hands_matter(self):
        good, none = lab(200, care=74), lab(200, care=8); self.assertLess(sum(x['mom'] != 'ok' for x in good), sum(x['mom'] != 'ok' for x in none) / 3); self.assertGreater(avg(good, 'c5'), avg(none, 'c5') + 1); self.assertLess(avg(lab(80, par=1), 'hrs'), avg(lab(80), 'hrs') - 3)
    def test_harmful_customs_really_harm(self):
        def swap(st, k): return lambda x: k if x['st'] == st and k in L.lab_opts(x) else L.lab_best(x)
        base = lab(120, act=L.lab_best); self.assertGreater(avg(lab(120, act=swap('push', 'press')), 'bleed'), avg(base, 'bleed') + 15); self.assertGreater(avg(lab(120, act=swap('after', 'pull')), 'bleed'), avg(base, 'bleed') + 25)
        self.assertLess(avg(lab(120, act=swap('first', 'wash')), 'b'), avg(base, 'b') - 15); self.assertLess(avg(lab(120, act=lambda x: 'early' if x['st'] == 'open' and x['r'] < 2 else L.lab_best(x)), 'baby'), avg(base, 'baby'))
    def test_it_always_ends(self):
        for act in ('lie', 'wait', 'early', 'rest', 'press'):
            for x in lab(20, care=0, act=lambda x: act if act in L.lab_opts(x) else L.lab_opts(x)[-1]): self.assertLess(x['n'], 24); self.assertIn(x['mom'], ('ok', 'weak', 'crit', 'dead')); self.assertLessEqual(x['hrs'], 75)
    def test_everyone_was_born(self):
        s = V.genesis()
        for p, q in s['people'].items(): b = q['born']; self.assertEqual(b['syn'], 1, p); self.assertTrue(1100 <= b['w'] <= 5200 and 1 <= q['vig'] <= 95)
        self.assertEqual(V.digest(V.genesis()), V.digest(s))


class Carrying(unittest.TestCase):
    def test_a_child_needs_two_willing_adults(self):
        g = game(mate=dict(made()['mate'], preg=0)); self.assertEqual(go(g, 'family', to='shen-miao'), 'NOT_CLOSE'); self.assertEqual(go(g, 'family', to='bob'), 'NOT_CLOSE')
        h = game(likes='f', mate=dict(made()['mate'], sex='f', preg=0)); self.assertEqual(go(h, 'family', to='mate'), 'NO_PAIR'); o = game(age=46, mate=dict(made()['mate'], preg=0)); self.assertEqual(go(o, 'family', to='mate'), 'TOO_OLD'); yes = 0
        for i in range(40): k = game(f'q{i}', mate=dict(made()['mate'], preg=0)); k.send('family', dict(to='mate')); yes += bool(k.s['try'])
        self.assertTrue(10 < yes < 40); V.set_tie(g.s, 'me', 'shen-miao', 'spouse'); self.assertEqual(L.pair(g.s, 'me', 'shen-miao'), 'UNDERAGE')
    def test_work_and_rest_show_up_in_strain(self):
        def run(op):
            g = game(mate=dict(made()['mate'], preg=8)); i = next(i for i in g.s['preg'] if g.s['preg'][i]['m'] == 'me')
            for _ in range(5):
                quiet(g)
                if op == 'tend': go(g, 'tend')
                else: go(g, 'ease', id=i, on=1)
                g.send('step')
            return g.s['preg'][i]['strain']
        self.assertGreater(run('tend'), run('ease') + 15)
    def test_a_check_up_narrows_the_guess(self):
        for seed in 'abcdefgh':
            g = game(seed, mate=dict(made()['mate'], preg=15)); i = next(i for i in g.s['preg'] if g.s['preg'][i]['m'] == 'me'); self.assertEqual(V.view(g.s, 'me')['preg'][i]['sure'], 0)
            for _ in range(2): self.assertEqual(go(g, 'prenatal', id=i), ''); quiet(g); g.send('step'); quiet(g); g.send('step')
            v = V.view(g.s, 'me')['preg'][i]; self.assertEqual(v['sure'], 1); self.assertEqual(v['g'], L.weeks(g.s['t'] - g.s['preg'][i]['t0']))
    def test_only_those_who_know_see_it(self):
        s = V.genesis(); self.assertEqual([p['m'] for p in V.view(s, 'he-an')['preg'].values()], ['luo-zhi']); self.assertEqual(V.view(s, 'shen-he')['preg'], {})


class Growing(unittest.TestCase):
    def babies(self, **plan):
        w = []; load = []
        for seed in 'abcdefgh':
            g = game(seed, SAFE, home='A'); c = deliver(g); g.send('care_plan', dict(to=c, **plan)); g.s['people']['me']['load'] = 200
            for _ in range(6): quiet(g); g.s['people']['me']['load'] = min(300, g.s['people']['me']['load']); a = g.s['people']['me']['load']; g.send('step'); load.append(g.s['people']['me']['load'] - a)
            w.append(g.s['people'][c]['baby']['w'])
        return sum(w) / len(w), sum(load) / len(load)
    def test_feeding_and_nights(self):
        a, b, c = self.babies(feed='milk', night='turns'), self.babies(feed='gruel', night='turns'), self.babies(feed='milk', night='mother'); self.assertGreater(a[0], b[0] + 250); self.assertGreater(c[1], a[1] + 2)
    def test_first_smile_is_for_someone(self):
        g = game(); c = deliver(g); t = g.s['t']
        while g.s['t'] < V.END: quiet(g); go(g, 'hold', to=c); g.send('step')
        L_ = {z[1]: z for z in g.s['people'][c]['life']}; self.assertEqual(L_['smile'][2]['who'], 'me'); self.assertTrue(4 <= L_['smile'][0] - t <= 9); self.assertLess(L_['gaze'][0], L_['smile'][0]); self.assertLess(L_['smile'][0], L_['roll'][0])
    def test_a_baby_is_not_a_player(self):
        g = game(); c = deliver(g)
        for op, a in (('talk', dict(to=c)), ('gift', dict(to=c)), ('plot', dict(to=c, k='probe')), ('sign', dict(who=c)), ('switch', dict(to=c))): self.assertIn(go(g, op, **a), ('TOO_YOUNG', 'BAD_ARGS', 'NO_SLOT'))
        self.assertEqual(V.acts(g.s, 'me', c), {}); self.assertEqual(g.s['people'][c]['load'], 0); v = V.view(g.s, 'me')['people'][c]; self.assertNotIn('temper', v); self.assertIn('baby', v); self.assertNotIn('baby', V.view(g.s, 'xu-zhiwei')['people'][c])
    def test_the_village_has_its_own_birth(self):
        """不管玩家在不在，羅芷的孩子都會來。"""
        for seed in 'abcdef':
            g = V.Game(seed, 'observer')
            while g.s['t'] < V.END: g.send('step')
            self.assertTrue([z for z in g.s['log'] if z['k'] in ('birth', 'stillborn', 'miscarry') and 'luo-zhi' in z['d'].values() or z['k'] == 'dead' and z['d']['who'] == 'luo-zhi'])


MIX = (74, 52, 52, 30, 30, 30, 8)
def births(era, n, care=MIX, tag='r', kit=None, die=1, act=None):
    """n 次生產，接生的人有好有壞，照各時代手邊有的東西。"""
    ei = L.EK.index(era); E = L.T['eras'][ei]; out = []
    for i in range(n):
        g, m = P_[i % len(P_)]; k = f'{tag}|{i}'; z = L.rr(k, 1000, 'pos'); c = care[i % len(care)] if type(care) is tuple else care; par = L.rr(k, 4, 'par')
        x = L.lab_new(k, g, m, 'mf'[i % 2], [27, 27, 28, 26, 25, 23][L.rr(k, 6, 'k')], 88, 'ok' if z < 846 else 'back' if z < 956 else 'breech' if z < 992 else 'trans', par, 58, 280, 20 + L.rr(k, 20, 'age'), c, int(c > 10), 0, ei, L.bag(E, c) if kit is None else kit, die, int(L.rr(k, 1000, 'tox') < (24 if par else 58)))
        while x['st'] != 'name': L.lab_act(x, (act and act(x)) or L.lab_auto(x))
        out.append(x)
    return out
P_ = [(G.express(G.founder('d', f'c{i}', V.W['pool'])), G.express(G.founder('d', f'm{i}', V.W['pool']))) for i in range(60)]
died = lambda l: sum(x['mom'] == 'dead' for x in l) * 1000 / len(l)
def force(g, **x):
    """把正在進行的生產直接推到某個狀態。只用在測結算，不用來測機率。"""
    i = until_labor(g); g.s['labor'][i]['x'].update(x); return i


class Dying(unittest.TestCase):
    def test_rates_fall_in_the_historical_range(self):
        """母親死亡要從原因裡長出來，落在史料的範圍，而且越懂得消毒與止血越低。產後熱另計。"""
        r = {e: births(e, 5000) for e in ('stone', 'iron', 'clean')}; d = {e: died(l) + sum(x['fever'] for x in l if x['mom'] != 'dead') * L.T['eras'][L.EK.index(e)]['fever'] / 100 / len(l) for e, l in r.items()}
        self.assertTrue(8 <= d['iron'] <= 20, d); self.assertGreater(d['stone'], d['iron']); self.assertLess(d['clean'] * 1.8, d['iron'])
        still = sum(x['dead'] for x in r['iron']) * 1000 / 5000; self.assertTrue(20 <= still <= 60, still)
    def test_alone_is_the_most_dangerous(self): self.assertGreater(died(births('iron', 2500, 8)), died(births('iron', 2500, 74)) * 1.8)
    def test_every_death_has_a_cause(self):
        l = births('stone', 4000, 8); self.assertEqual({x['mwhy'] for x in l if x['mom'] == 'dead'}, {'blood', 'worn', 'fit'}); self.assertTrue(all(x['why'] in ('still', 'breath') for x in l if x['dead']))
    def test_bad_old_ways_kill(self):
        pull = lambda x: 'pull' if x['st'] == 'after' else None; press = lambda x: 'press' if x['st'] == 'push' and not x['dead'] and 'press' in L.lab_opts(x) else None
        base = births('iron', 1500, 52); self.assertGreater(died(births('iron', 1500, 52, act=pull)), died(base) * 3); self.assertGreater(sum(x['dead'] for x in births('iron', 1500, 52, act=press)), sum(x['dead'] for x in base))
    def test_the_cord_decides_tetanus(self):
        t = {k: sum(x['tet'] for x in births(e, 1500, 52, kit=('moxa', 'boil'), act=lambda x: k if x['st'] == 'cut' else None)) for k, e in (('shard', 'iron'), ('knife', 'iron'), ('bite', 'iron'), ('burn', 'song'), ('boil', 'clean'))}
        self.assertTrue(t['shard'] >= t['knife'] > t['bite'] > t['burn'] >= t['boil'], t)
    def test_tools_belong_to_their_time(self):
        def seen(e): return {k for x in births(e, 400, 74, kit=tuple(L.T['tools']), act=lambda x: (KO.update(L.lab_opts(x)), None)[1]) for k in KO}
        KO = set(); iron = seen('iron'); self.assertFalse(iron & {'burn', 'boil', 'flint'}); KO = set(); self.assertIn('burn', seen('song')); KO = set(); stone = seen('stone'); self.assertFalse(stone & {'knife', 'burn', 'boil', 'lower'})
        for e in L.T['eras']: self.assertFalse('forceps' in e['tools'] and e['k'] != 'clean')
    def test_prepare(self):
        g = game(era=dict(k='iron', die=1), mate=dict(made()['mate'], preg=12)); i = next(k for k, p in g.s['preg'].items() if p['m'] == 'me'); self.assertEqual(go(g, 'prepare', id=i, k='forceps'), 'BAD_ARGS'); c = g.s['acc']['me']['cash']
        self.assertEqual(go(g, 'prepare', id=i, k='rope'), ''); self.assertEqual(g.s['acc']['me']['cash'], c - 1); self.assertEqual(go(g, 'prepare', id=i, k='rope'), 'STALE'); self.assertEqual(go(g, 'prepare', id=i, k='straw'), ''); self.assertEqual(go(g, 'prepare', id=i, k='cloth'), 'TOO_SOON')
        j = until_labor(g, 24); self.assertTrue({'rope', 'straw'} <= set(g.s['labor'][j]['x']['kit'])) if j else None
    def test_rope_helps_when_stuck(self):
        f = lambda k: sum(x['hard'] for x in births('iron', 2500, 52, kit=('rope',), act=lambda x: k if x['st'] == 'push' and x['hard'] else None)); self.assertLess(f('rope'), f('push'))
    def test_mercy(self):
        """開局選了不會過世，就真的一個都不會。"""
        l = births('stone', 1500, 8, die=0); self.assertFalse([x for x in l if x['mom'] == 'dead' or x['dead']])
        for s in 'abcdefgh':
            g = V.Game(s, 'observer', (), None, made(), dict(k='stone', die=0))
            while g.s['t'] < V.END: g.send('step')
            self.assertEqual(g.s['gone'], {})
    def test_a_mother_dies_and_the_world_goes_on(self):
        g = game(); i = force(g, st='after', r=0, bleed=91, soft=1, held=1, b=70, c1=8, c5=9, dead=0, die=1); n = V.pop(g.s['vill']['A']); go(g, 'labor', id=i, k='wait'); x = g.s['labor'][i]['x']; self.assertEqual((x['mom'], x['mwhy'], x['st']), ('dead', 'blood', 'name'))
        c = g.send('labor', dict(id=i, k='name', name=''))['child']; s = g.s; self.assertNotIn('me', s['people']); self.assertIn(c, s['people']); self.assertTrue(s['who'][c]['name']); self.assertEqual(V.pop(s['vill']['A']), n); V.check(s)
        self.assertEqual((s['ctrl'], s['over'], s['gone']['me']['why'], s['gone']['me']['by']), ('observer', 'me', 'blood', 'mate')); self.assertIn('mate', V.view(s, 'observer')['heirs']); self.assertGreaterEqual(s['people']['mate']['load'], 300); self.assertEqual(s['mourn']['mate']['who'], 'me')
        self.assertEqual(go(g, 'switch', to='mate'), ''); s = g.s; v = V.view(s, 'mate'); self.assertEqual(v['acc']['me'], s['acc']['me']); self.assertTrue(v['goals']); self.assertGreater(s['slots'], 0); self.assertEqual(L.guard(s, c), 'mate')
        self.assertEqual(go(g, 'care_plan', to=c, feed='milk'), 'NO_MILK'); w = s['people']['mate']['load']; self.assertEqual(go(g, 'bury', id='me', k='full'), ''); s = g.s; self.assertLess(s['people']['mate']['load'], w); self.assertEqual(go(g, 'bury', id='me', k='plain'), 'STALE')
        while g.s['t'] < V.END: quiet(g); g.send('step'); V.check(g.s); V.view(g.s, g.s['ctrl'])
    def test_milk_matters_when_mother_is_gone(self):
        s = V.genesis('m', 'observer', None, made(), None); g = game('m1', era=SAFE); c = deliver(g); s = g.s; s['era']['die'] = 1; self.assertGreater(L.risk_of(s, c, 8, 'gruel')[0], L.risk_of(s, c, 8, 'milk')[0] * 2)
    def test_stillbirth_is_private_and_can_be_named(self):
        for nm in ('', '小安'):
            g = game(); i = force(g, st='name', r=0, dead=1, why='still', mom='ok', c1=0, c5=0); w = g.s['people']['me']['load']; n = V.pop(g.s['vill']['A']); c = g.send('labor', dict(id=i, k='name', name=nm))['child']; s = g.s; self.assertNotIn(c, s['people']); self.assertEqual(s['who'][c]['name'], nm); self.assertEqual(V.pop(s['vill']['A']), n); V.check(s)
            self.assertIn(c, V.view(s, 'me')['gone']); self.assertNotIn(c, V.view(s, 'zhou-mu')['gone']); self.assertGreater(s['people']['me']['load'], w + 120); self.assertNotIn('me_child', s['flags'])
        self.assertEqual(go(game(), 'bury', id='none', k='plain'), 'BAD_ARGS')
    def test_offices_and_delegation_survive_a_death(self):
        s = V.genesis('o', 'ye-lan'); g = V.Game('o', 'ye-lan'); s = g.s; o = next(k for k in s['offices'] if s['offices'][k] == 'zhou-mu'); g.send('policy', dict(v='A', kind='EXPAND', ex='zhou-mu', lv=2, goal={})) if 'EXPAND' in V.W['policies'] else None
        L.pass_on(s, 'zhou-mu', 'ill'); self.assertNotEqual(s['offices'][o], 'zhou-mu'); self.assertIn(s['offices'][o], s['people'])
        for z in s['policies'].values(): self.assertEqual((z['lv'], z['code']), (0, 'EXECUTOR_GONE'))
        self.assertFalse([k for k in s['ties'] if 'zhou-mu' in k.split('|')]); V.check(s)
        while g.s['t'] < V.END: quiet(g); g.send('step')
    def test_anyone_can_die_without_breaking_the_world(self):
        """規則不會讓男人死於生產，但結構上任何一個人不在，世界都要照走。"""
        for p in V.W['people']:
            g = V.Game('z' + p, 'observer'); L.pass_on(g.s, p, 'ill')
            while g.s['t'] < V.END: g.send('step'); V.check(g.s)
            V.view(g.s, 'observer')
    def test_grief_fades(self):
        g = game(era=SAFE); L.pass_on(g.s, 'mate', 'ill'); s = g.s; a = V.burden(s, 'me'); self.assertGreaterEqual(a, 12); L.rest_in(s, 'mate', 'full', 'me'); self.assertLess(V.burden(s, 'me'), a)
        for _ in range(13): s['t'] += 1
        L.farewells(s); self.assertNotIn('me', s['mourn'])
    def test_fever_after_birth(self):
        w = []
        for care in (0, 1):
            n = 0
            for k in range(400):
                g = V.Game('f', 'observer') if not k else g; s = copy.deepcopy(g.s); s['seed'] = f'f{k}'; s['bed']['luo-zhi'] = dict(t=s['t'] - 1, risk=0, crit=0, fever=1, cared=s['t'] if care else -1); s['people']['bob']['home'] = 'A'; L.childbed(s); n += 'luo-zhi' in s['gone']
            w.append(n)
        self.assertGreater(w[0], w[1] + 10); self.assertTrue(60 <= w[0] <= 180, w)
    def test_tetanus_has_no_cure(self):
        g = game(era=SAFE); c = deliver(g); s = g.s; s['people'][c]['baby']['tet'] = 2; self.assertEqual(go(g, 'visit', to=c) if s['slots'] else 'NO_CURE', 'NO_CURE'); self.assertEqual(V.view(s, 'me')['people'][c]['baby']['tet'], 1)
    def test_the_dead_are_not_actors(self):
        g = game(era=SAFE); L.pass_on(g.s, 'mate', 'ill')
        for op, a in (('talk', dict(to='mate')), ('gift', dict(to='mate')), ('family', dict(to='mate')), ('sign', dict(who='mate'))): self.assertNotEqual(go(g, op, **a), '')
        self.assertEqual(go(g, 'switch', to='mate'), 'BAD_ARGS'); self.assertNotIn('mate', V.view(g.s, 'me')['people'])
    def test_past_births_respect_who_is_alive(self):
        for s in range(40):
            w = V.genesis(f'p{s}', 'observer', None, None, dict(k='stone', die=1))
            for p, c in V.W['people'].items():
                if c.get('mother') in w['people']: self.assertNotEqual(w['people'][p]['born']['mom'], 'dead', p)
    def test_losses_in_pregnancy_have_reasons(self):
        n = []
        for bad in (0, 1):
            k = 0
            for j in range(600):
                g = B0 if j or bad else V.Game('pp', 'observer'); B0 = g; s = copy.deepcopy(g.s); s['seed'] = f'q{j}'; i, P = next((i, p) for i, p in s['preg'].items() if p['m'] == 'luo-zhi'); P.update(strain=90 if bad else 5, n=10 if bad else 40, q=20); k += L.lose(s, i, 8)
            n.append(k)
        self.assertGreater(n[1], n[0] * 1.6)


class Making(unittest.TestCase):
    def test_bad_people_are_refused(self):
        bad = [dict(age=17), dict(name=''), dict(name='a1'), dict(sex='x'), dict(home='C'), dict(job='king'), dict(dna='DEE1-X'), dict(temper=[0] * 7), dict(temper=[101] + [0] * 7), dict(skill=[-1] + [0] * 7), dict(skill=[1.5] + [0] * 7), dict(path=['gran']), dict(path=['gran', 'gran', 'wood']), dict(wish=[]), dict(wish=['child', 'child']), dict(born={}), dict(likes='f')]
        for b in bad:
            with self.assertRaises(V.Rejected, msg=str(b)): game(**b)
        for b in (dict(age=16), dict(sex='f'), dict(preg=24), dict(preg=-1)):
            with self.assertRaises(V.Rejected, msg=str(b)): game(mate=dict(made()['mate'], **b))
    def test_childhood_leaves_marks(self):
        g = game(); q = g.s['people']['me']; self.assertEqual(q['skill'][V.SKILL['care']], 30 + 16); self.assertEqual(q['skill'][V.SKILL['study']], 40); self.assertGreater(q['temper'][V.AX['social']], 0); self.assertGreater(game(path=['loved', 'school', 'heal']).s['people']['me']['vig'], game(path=['hunger', 'school', 'heal']).s['people']['me']['vig'])
    def test_their_own_birth_counts(self):
        a, b = game(), game(born=dict(year='hunger', kind='early', by='alone', place='field', se=1)); self.assertGreater(a.s['people']['me']['born']['w'], b.s['people']['me']['born']['w'] + 700); self.assertGreater(a.s['people']['me']['vig'], b.s['people']['me']['vig'])
    def test_a_year_and_a_save(self):
        for home, job in (('A', 'farmer'), ('B', 'craft'), ('A', 'boat'), ('B', 'nurse'), ('A', 'teach')):
            g = game(home=home, job=job, mate=None); 
            while g.s['t'] < V.END: quiet(g); go(g, 'tend'); go(g, 'haul'); g.send('step')
            self.assertEqual(V.digest(V.Game.load(json.loads(json.dumps(g.save()))).s), V.digest(g.s)); self.assertEqual(len(V.view(g.s, 'me')['goals']), 2); self.assertEqual(V.flag(g.s, 'me_hungry'), 0, job)
    def test_texts_cover_everything(self):
        x = L.T; tx = json.loads((V.BASE / 'text.zh-Hant.json').read_text('utf-8')); log = set()
        for i in range(60): log |= {z[1] for z in lab(1, care=[8, 40, 74][i % 3], pos=['ok', 'back', 'breech'][i % 3], act=lambda q: L.lab_opts(q)[L.rr(str(i), len(L.lab_opts(q)), q['n'])])[0]['log']}
        self.assertTrue(log <= set(x['lines'])); self.assertEqual({k for k in x['acts'] if k not in x['lines'] and 'cut-' + k not in x['lines']}, {'feel', 'lower'})
        for c in ('TOO_YOUNG', 'IN_LABOR', 'NO_PAIR', 'TOO_OLD', 'NO_HELPER', 'NO_ELDER', 'BAD_NAME', 'MADE', 'NO_CURE', 'NO_MILK', 'EXECUTOR_GONE'): self.assertIn(c, tx['error'])
        for c in ('preg', 'preg-told', 'preg-seen', 'quick', 'sick', 'plan', 'labor', 'birth', 'mile', 'baby-ill', 'baby-well', 'family', 'family-no', 'prenatal', 'nourish', 'hold', 'miscarry', 'no-move', 'swell', 'prepare', 'stillborn', 'dead', 'buried', 'fever', 'fever-well', 'tended', 'baby-tet', 'ex-gone'): self.assertIn(c, tx['log'])
        for e in x['eras']: self.assertTrue(set(e['tools']) <= set(x['tools']) and set(e['cuts']) <= set(x['cut']) and all(set(b) <= set(e['tools']) for b in e['bag'].values()), e['k'])
        self.assertIn('birth', tx['mem'])


if __name__ == '__main__': unittest.main()

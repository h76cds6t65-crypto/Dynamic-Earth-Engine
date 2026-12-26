"""一輩子：規則測試。python3 -m unittest tests.test_saga"""
import copy, json, pathlib, unittest
from src import saga_candidate as S, valley_candidate as V, life_candidate as L
O = lambda seed='u1', so='tribe', era='iron', cls='common', sex='', die=1: dict(seed=seed, so=so, era=era, cls=cls, sex=sex, die=die)
ALL = [(so, era, c) for so in S.B['order'] for era in S.B['cls'][so] for c in S.B['cls'][so][era]]
def run(o, stop=None, by='c', n=300):
    s = S.genesis(o)
    for _ in range(n):
        if stop and stop(s): break
        if s['lab']: S.do(s, 'labauto', {})
        elif s['over']: break
        elif s['wd']: S.do(s, 'wedauto', dict(by=by))
        else: S.do(s, 'pass', dict(by=by))
    return s
def born(o):  # 一定活著出生
    for j in range(60):
        g = S.Life({**o, 'seed': f"{o['seed']}.{j}"}); g.send('labauto')
        if not g.s['over']: return g
def play(g, to, by='c'):
    while not g.s['over'] and S.qa(g.s, g.s['who']) < to: g.send('labauto') if g.s['lab'] else g.send('wedauto', dict(by=by)) if g.s['wd'] else g.send('pass', dict(by=by))
    return g
def reach(o, k):
    """找到遇到 k 這件事的一局。"""
    for j in range(260):
        g = S.Life({**o, 'seed': f"{o['seed']}/{j}"})
        for _ in range(90):
            if any(e['k'] == k for e in g.s['ev']): return g, next(e for e in g.s['ev'] if e['k'] == k)
            if g.s['lab']: g.send('labauto')
            elif g.s['over']: break
            elif g.s['wd']: g.send('wedauto')
            else: g.send('pass', dict(by='c'))
    raise AssertionError(k)

class Data(unittest.TestCase):
    def test_worlds(self):
        self.assertNotIn('town', [so for so in S.B['order'] if 'stone' in S.B['cls'][so]]); self.assertEqual(['common'], list(S.B['cls']['forage']['iron'])); self.assertEqual(len(ALL), sum(len(c) for e in S.B['cls'].values() for c in e.values()))
        for so in S.B['order']: self.assertNotIn('bond', S.B['cls'][so].get('clean', {}))  # 消毒之後沒有奴婢
    def test_events_are_usable(self):
        for k, e in S.EV.items():
            for o in e['opts']: self.assertTrue(o['t'], k); [self.assertGreaterEqual(len(z), 1) for z in o['e']]
            for so in e.get('so', []): self.assertTrue(any(x in S.B['cls'][so] for x in e.get('era', S.B['cls'][so])), k)
            for c in e.get('cls', []): self.assertTrue(any(c in S.B['cls'][so][x] for so in e.get('so', S.B['order']) for x in S.B['cls'][so] if x in e.get('era', [x])), (k, c))
            self.assertIn(e['src'], 'hmg')
    def test_no_children_in_grown_matters(self):
        """成家、生孩子、吵架這些事，十八歲以前不會出現。"""
        for k in ('want', 'quarrel', 'widow', 'kidsick', 'kidgone', 'found'): self.assertGreaterEqual(S.EV[k]['age'][0], 18, k)
    def test_hazard_shape(self):
        for so, q in S.B['haz'].items():
            for era, t in q.items(): self.assertGreater(t[0], t[3]); self.assertTrue(t[3] > t[11] or era == 'now'); self.assertGreater(t[70], t[40]); self.assertEqual(101, len(t))
        for so in ('farm', 'town', 'tribe', 'herd'): self.assertLess(S.B['haz'][so]['clean'][0], S.B['haz'][so]['iron'][0])

class Play(unittest.TestCase):
    def test_replay_and_save(self):
        g = play(born(O('sv')), 60); d = json.loads(json.dumps(g.save())); h = S.Life.load(d); self.assertEqual(V.digest(g.s), V.digest(h.s)); d['digest'] = 'x'
        with self.assertRaises(V.Rejected): S.Life.load(d)
    def test_reject_changes_nothing(self):
        g = born(O('rj')); a = V.digest(g.s)
        for op, x in (('choose', dict(i=99, k='a')), ('aim', dict(k='work')), ('follow', dict(to='next')), ('lab', dict(k='push')), ('zz', {}), ('pass', dict(by='q')), ('name', dict(nm='阿寶'))):
            with self.assertRaises(V.Rejected): g.send(op, x)
        self.assertEqual(a, V.digest(g.s))
    def test_bad_start(self):
        for o in (O(so='farm', era='bronze'), O(so='town', era='stone', cls='labor'), O(cls='king'), O(sex='x'), O(seed=''), O(die=2), None, dict(seed='a')):
            with self.assertRaises(V.Rejected): S.Life(o)
    def test_must_decide_first(self):
        g, e = reach(O('md'), 'name_t')
        with self.assertRaises(V.Rejected): g.send('pass')
        g.send('choose', dict(i=e['i'], k='line')); self.assertEqual(1, g.s['p'][g.s['who']]['nd'])
    def test_time(self):
        g = born(O('tm')); q = []
        for _ in range(7):
            if g.s['over']: break
            q.append(S.qa(g.s, g.s['who'])); g.send('pass', dict(by='c'))
        self.assertEqual([0, 1, 2, 3, 4, 8, 12][:len(q)], q)
    def test_every_world_runs(self):
        for so, era, c in ALL:
            s = run(O('w', so, era, c)); S.check(s); self.assertTrue(s['over'], (so, era, c)); self.assertTrue(s['past'])

class Life(unittest.TestCase):
    def test_nobody_under_18_marries_or_bears(self):
        for j, (so, era, c) in enumerate(ALL * 2):
            s = run(O(f'ad{j}', so, era, c))
            for p, a in s['p'].items():
                for t, k, d in a['hist']:
                    if k in ('wed', 'wedout', 'bore', 'father'): self.assertGreaterEqual(t - a['b'], 72, (so, era, c, p, k))
    def test_brow_mark_is_for_those_who_lived(self):
        g, e = reach(O('bm'), 'brow'); w = g.s['who']; self.assertGreaterEqual(S.qa(g.s, w), 18); self.assertEqual([], g.s['p'][w]['mk']); g.send('choose', dict(i=e['i'], k='feast')); self.assertEqual(['brow'], g.s['p'][w]['mk'])
    def test_marks_only_in_tribe(self):
        for so, era, c in ALL:
            if so == 'tribe': continue
            for j in range(3): self.assertFalse(any(k in ('brow', 'chin', 'cheek') for a in run(O(f'mk{j}', so, era, c))['p'].values() for k in a['mk']))
    def test_adult_mark_needs_skill(self):
        g, e = reach(O('am', sex='m'), 'adult_m'); a = g.s['p'][g.s['who']]; self.assertGreaterEqual(max(a['sk']['food'], a['sk']['fight']), 42); g.send('choose', dict(i=e['i'], k='ink')); self.assertIn('chin', g.s['p'][g.s['who']]['mk'])
        g, e = reach(O('af', sex='f'), 'adult_f'); self.assertGreaterEqual(g.s['p'][g.s['who']]['sk']['craft'], 42); g.send('choose', dict(i=e['i'], k='ink')); self.assertIn('cheek', g.s['p'][g.s['who']]['mk'])
    def test_ban_in_the_clean_era(self):
        g, e = reach(O('bn', era='clean'), 'brow_c'); self.assertNotIn('brow', S.EV['brow_c']['era']); self.assertEqual({'night', 'wine', 'coal'}, {o['k'] for o in S.opts(g.s, e)}); g.send('choose', dict(i=e['i'], k='wine')); self.assertEqual([], g.s['p'][g.s['who']]['mk'])
    def test_grown_ups_decide_for_children(self):
        g = born(O('gd')); self.assertEqual(0, S.view(g.s)['self'])
        for j in range(40):
            g = play(born(O(f'gd{j}')), 64)
            if not g.s['over']: self.assertEqual(1, S.view(g.s)['self']); return
    def test_who_attends_changes_the_risk(self):
        n = {k: [0, 0] for k in ('skill', 'old', 'near', 'alone')}
        for so, era, c in ALL:
            if era == 'clean': continue
            for j in range(26):
                s = S.genesis(O(f'by{j}', so, era, c)); by, m = s['lab']['by'], s['lab']['m']; S.do(s, 'labauto', {}); n[by][0] += 1; n[by][1] += s['p'][m]['at'] == 'dead' or bool(s['p'][s['who']]['at'] == 'dead')
        self.assertTrue(all(a > 20 for a, _ in n.values()), n); self.assertGreater(n['alone'][1] * n['skill'][0], n['skill'][1] * n['alone'][0] * 12 // 10, n)
    def test_mother_matters(self):
        g = born(O('mm', 'farm', 'iron', 'owner')); s = g.s; w = s['who']; a = sum(S.causes(s, w, 0).values()); s2 = copy.deepcopy(s); S.kill(s2, s2['p'][w]['ma'], 'lung'); self.assertGreater(sum(S.causes(s2, w, 0).values()), a * 13 // 10)
    def test_breast_milk_protects(self):
        g = born(O('bf', 'farm', 'iron', 'owner')); s = g.s; a = S.causes(s, s['who'], 1)['gut']; s['p'][s['who']]['wn'] = 1; self.assertGreater(S.causes(s, s['who'], 1)['gut'], a)
    def test_hunger_kills_slowly(self):
        s = born(O('hg', 'farm', 'iron', 'tenant')).s; w = s['who']; a = sum(S.causes(s, w, 0).values()); s['p'][w]['gr'] = 25; self.assertGreater(sum(S.causes(s, w, 0).values()), a)
    def test_no_infant_death_when_off(self):
        for j, (so, era, c) in enumerate(ALL):
            s = S.genesis(O(f'nd{j}', so, era, c, die=0))
            for _ in range(8):
                if s['lab']: S.do(s, 'labauto', {})
                elif not s['over'] and S.qa(s, s['who']) < 4: S.do(s, 'pass', dict(by='c'))
            self.assertTrue(not s['over'] or s['past'][0]['q'] >= 4)
    def test_exam_is_for_song_men(self):
        for j in range(60):
            s = run(O(f'ex{j}', 'farm', 'song', 'lord', 'f')); self.assertFalse(any(l[1] == 'did' and l[3]['e'] == 'exam' for l in s['log']))
        g, e = reach(O('ex', 'farm', 'song', 'lord', 'm'), 'exam'); self.assertLess(S.odds(g.s, next(o for o in S.EV['exam']['opts'] if o['k'] == 'sit')), 35)
    def test_bride_moves(self):
        for j in range(80):
            s = run(O(f'bv{j}', 'farm', 'iron', 'owner', 'f'), lambda s: s['who'] and s['p'][s['who']]['sp'])
            if s['who'] and s['p'][s['who']]['sp']: a = s['p'][s['who']]; self.assertFalse(S.here(s, a['ma']) and a['ma']); self.assertFalse(S.here(s, a['pa'])); return
        self.fail('no wedding')
    def test_carry_on(self):
        n = 0
        for j in range(30):
            g = S.Life(O(f'co{j}', 'farm', 'iron', 'tenant'))
            for _ in range(160):
                if g.s['end']: break
                if g.s['lab']: g.send('labauto')
                elif g.s['wd']: g.send('wedauto')
                elif g.s['over']:
                    h = S.heirs(g.s)
                    if not h: break
                    old = g.s['who']; k = 'next' if 'next' in h and n % 2 else h[0]; g.send('follow', dict(to=k)); n += 1; self.assertTrue(g.s['lab'] or g.s['who'] != old or g.s['end'] or g.s['over'])
                else: g.send('pass', dict(by='c'))
            S.check(g.s)
        self.assertGreater(n, 40)
    def test_family_only_grows_by_known_ways(self):
        s = run(O('fk', 'town', 'song', 'artisan')); ks = {l[1] for l in s['log']}; self.assertTrue(ks <= {'begin', 'did', 'born', 'stillborn', 'dead', 'wed', 'wedout', 'joined', 'pregnant', 'hungry', 'bad', 'famine', 'pox', 'fell', 'rose', 'stepma', 'guard', 'foster', 'fever', 'follow', 'nonext', 'debt', 'wdgo', 'wdid', 'wdback', 'wdend', 'truth', 'parted', 'sentoff', 'gohome', 'conc', 'adopt'}, ks)
    def test_policies_differ(self):
        f = lambda by: sum(len([l for l in run(O(f'pl{j}'), by=by)['log'] if l[1] == 'did' and l[3]['o'] in ('up', 'cover', 'talk', 'fight')]) for j in range(25)); self.assertNotEqual([f('c')], [f('s')])

class Estate(unittest.TestCase):
    """家裡誰當家：hr 是新規則，沒打開就遇不到。"""
    O = dict(so='farm', era='song', cls='owner', sex='m', die=1, rt=1)
    def test_only_when_asked(self):
        n = [e for e in json.loads((pathlib.Path(S.__file__).parent.parent / 'content/saga/events.json').read_text('utf-8'))['list'] if e.get('hr')]; self.assertEqual(5, len(n)); self.assertTrue(all(e['k'].startswith('estate') for e in n))
        for i in range(3): g = play(born({**self.O, 'seed': f'es{i}'}), 220); self.assertNotIn('hr', g.s); self.assertNotIn('estate', json.dumps(g.s, ensure_ascii=False))
    def test_most_grown_ups_meet_it_and_replay_matches(self):
        hit = tot = 0
        for i in range(20):
            g = born({**self.O, 'seed': f'er{i}', 'hr': 1}); seen = 0
            while not g.s['over'] and S.qa(g.s, g.s['who']) < 220:
                seen |= any(e['k'].startswith('estate') for e in g.s['ev']); g.send('labauto') if g.s['lab'] else g.send('wedauto', dict(by='c')) if g.s['wd'] else g.send('pass', dict(by='c'))
            if g.s['over']: continue
            tot += 1; hit += bool(seen or 'estate' in json.dumps(g.s, ensure_ascii=False)); self.assertEqual(V.digest(S.Life.load(g.save()).s), V.digest(g.s))
        self.assertGreater(tot, 3); self.assertGreater(hit * 2, tot)
class Rates(unittest.TestCase):
    def test_close_to_history(self):
        """抽樣小，只擋住明顯走樣；完整比對用 node tests/lives.js。"""
        for so, c in (('forage', 'common'), ('farm', 'owner')):
            n = 500; imr, u15, _ = S.B['aim'][so]['iron']; b = y1 = y15 = 0
            for j in range(n):
                p = run(O(f'rt{j}', so, 'iron', c))['past'][0]
                if p['why'] == 'still' and p['q'] == 0: continue
                b += 1; y1 += p['q'] < 4; y15 += p['q'] < 60
            self.assertAlmostEqual(imr / 1000, y1 / b, delta=.065); self.assertAlmostEqual(u15 / 1000, y15 / b, delta=.075)
if __name__ == '__main__': unittest.main()

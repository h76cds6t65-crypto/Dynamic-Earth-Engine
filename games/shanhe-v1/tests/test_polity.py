"""社會結構與政府。python3 -m unittest tests.test_polity"""
import copy, re, pathlib, unittest
from src import polity_candidate as P, valley_candidate as V
from tests.polity_bot import go, PATHS
B = P.B; ORD = B['order']
def new(form, seed='t1', role='head', **x): return P.Polity(dict(seed=seed, form=form, role=role, **x))
def run(form, seed, years, role='see'):
    s = new(form, seed, role).s
    for _ in range(years * 4): P.quarter(s)
    return s
def by(s, k): return next(n for n in s['n'] if n['k'] == k)
def code(f):
    try: f(); return ''
    except V.Rejected as e: return str(e)
class Shape(unittest.TestCase):
    def test_simple_societies_have_few_seats_and_complex_ones_many(self):
        n = {k: len(new(k).s['n']) for k in ORD}; f = {k: len(P.fns(new(k).s)) for k in ORD}; self.assertLess(n['band'], n['tribe']); self.assertLess(n['tribe'], n['dynasty']); self.assertLess(n['dynasty'], n['nation']); self.assertLess(f['band'], f['tribe']); self.assertLess(f['tribe'], f['dynasty']); self.assertLess(f['dynasty'], f['nation'])
    def test_rules_for_changing_are_different(self): self.assertEqual(7, len({B['form'][k]['rule'] for k in ORD}))
    def test_start_is_workable(self):
        for k in ORD: s = new(k).s; self.assertTrue(all(P.rate(s, f) >= 55 for f in s['cap']), (k, s['cap'], s['dem']))
    def test_growing_societies_split_into_more_seats(self):
        for k in ('tribe', 'kingdom', 'nation'): d = [len([n for n in s['n'] if not n['sh']]) - len(B['form'][k]['o']) for s in (run(k, f'g{i}', 70) for i in range(6)) if s['form'] == k]; self.assertGreater(sum(d) / max(1, len(d)), 1, (k, d))
class Emperor(unittest.TestCase):
    def setUp(self): self.g = new('dynasty', 'e1')
    def test_one_word_is_enough_but_the_work_stays(self):
        g = self.g; n = by(g.s, 'chief'); d = dict(g.s['dem']); g.send('do', dict(op='cut', n=n['i'])); s = g.s; self.assertFalse(any(q['k'] == 'chief' for q in s['n'])); self.assertEqual({'edict', 'post'}, set(s['n'][0]['fn'])); self.assertLess(s['cap']['post'], s['dem']['post']); self.assertGreaterEqual(s['dem']['post'], d['post']); self.assertTrue(all(q['up'] == 0 for q in s['n'][1:]))
        for _ in range(10):
            if g.s['cr']: break
            g.send('tick')
        self.assertGreater(g.s['bk']['post'], 40); self.assertGreater(len(P.kids(g.s, 0)), B['form']['dynasty']['span'])
    def test_someone_without_a_title_steps_in(self):
        g = self.g; g.send('do', dict(op='cut', n=by(g.s, 'chief')['i'])); k = 0
        while k < 40 and not any(n['sh'] for n in g.s['n']):
            k += 1; g.send('face', dict(k='night' if g.s['cr']['k'] == 'jam' else B['cr'][g.s['cr']['k']]['opt'][0]['k'])) if g.s['cr'] else g.send('tick')
        self.assertTrue(any(n['sh'] and 'edict' in n['fn'] for n in g.s['n']))
    def test_a_suspicious_ruler_cuts_without_any_crisis(self):
        w = 0
        for i in range(30):
            s = new('dynasty', f'w{i}', 'see').s
            for _ in range(160):
                P.quarter(s)
                if any(z[1] == 'whim' for z in s['log']): z = next(z for z in s['log'] if z[1] == 'whim'); w += not any(q[1] == 'cr' and z[0] - 8 < q[0] <= z[0] for q in s['log']); break
        self.assertGreater(w, 8)
    def test_the_edict_is_not_the_same_as_the_deed(self): g = self.g; g.send('do', dict(op='add', fn=['trade'], up=0, how='exam')); n = g.s['n'][-1]; self.assertEqual(20, n['real']); r = P.rate(g.s, 'trade'); [g.send('tick') for _ in range(5) if not g.s['cr']]; self.assertGreater(P.rate(g.s, 'trade'), r)
class Asking(unittest.TestCase):
    def ops(self, s):
        h = next(x for x in ('exam', 'skill', 'pick', 'vote', 'lot', 'clan') if x in P.F(s)['hows']); return [dict(op='add', fn=[n['fn'][-1]], up=max(0, n['up']), how=h, **{'from': n['i']}) for n in s['n'][1:] if len(n['fn']) > 1 and not n['fix']]
    def test_few_agree_before_a_crisis_and_many_after(self):
        for k in ('band', 'tribe', 'nomad', 'city', 'kingdom', 'nation'):
            a, b = [], []
            for i in range(10):
                s = run(k, f'v{i}', 2); s.update(win=0, wf=[]); a += [P.plan(s, o)['vote']['ok'] for o in self.ops(s)] if s['form'] == k else []
                for _ in range(200):
                    P.quarter(s)
                    if s['win'] == 8: break
                b += [P.plan(s, o)['vote']['ok'] for o in self.ops(s)] if s['form'] == k else []
            self.assertLess(sum(a) / len(a), .5, k); self.assertGreater(sum(b) / len(b), sum(a) / len(a) + .25, k)
    def test_a_vote_needs_enough_people_present(self):
        g = new('nation'); s = g.s; v = P.ask(s, dict(op='staff', n=3, d=20), 80, {}); self.assertEqual(1, v['ok']); s['legit'] = 0; old = B['voter']['bill']
        try: B['voter']['bill'] = [['a', 60]]; v = P.ask(s, dict(op='staff', n=3, d=20), 70, {}); self.assertGreater(v['yes'], v['no']); self.assertLess(v['yes'] + v['no'], 50); self.assertEqual((0, 'NO_QUORUM'), (v['ok'], v['why']))
        finally: B['voter']['bill'] = old
    def test_talking_to_people_moves_them(self):
        g = new('tribe'); a = dict(op='staff', n=by(g.s, 'priest')['i'], d=20); q = P.plan(g.s, a)['vote']['l'][0]; g.send('lobby', dict(v=q[0])); self.assertGreater(P.plan(g.s, a)['vote']['l'][0][3], q[3]); self.assertEqual('ONCE', code(lambda: g.send('lobby', dict(v=q[0]))))
    def test_without_the_votes_nothing_changes(self):
        g = new('tribe'); d = V.digest(g.s); n = by(g.s, 'clan1')['i']; self.assertEqual('NO_VOTE', code(lambda: g.send('do', dict(op='cut', n=n)))); self.assertEqual(d, V.digest(g.s))
    def test_only_the_head_may_order(self):
        g = new('dynasty', role='seat', seat='gong'); self.assertEqual('NO_AUTHORITY', code(lambda: g.send('do', dict(op='staff', n=1, d=20)))); g.send('urge', dict(op='staff', n=6, d=20)); self.assertEqual('ONCE', code(lambda: g.send('urge', dict(op='staff', n=6, d=20)))); self.assertEqual('NO_AUTHORITY', code(lambda: new('dynasty', role='see').send('do', dict(op='staff', n=1, d=20))))
    def test_courts_and_parliament_cannot_be_cut(self): g = new('nation'); self.assertTrue(all(code(lambda: g.send('do', dict(op='cut', n=by(g.s, k)['i']))) == 'FIXED' for k in ('parl', 'court', 'audit')))
    def test_merging_into_someone_below_makes_no_circle(self): g = new('dynasty'); s = g.s; g.send('do', dict(op='under', n=by(s, 'zhou')['i'], up=by(s, 'gong')['i'])); g.send('do', dict(op='merge', a=by(g.s, 'zhou')['i'], b=by(g.s, 'chief')['i'])); self.assertEqual(0, by(g.s, 'zhou')['up']); P.check(g.s)
    def test_looking_first_changes_nothing(self): s = new('kingdom').s; d = V.digest(s); P.plan(s, dict(op='cut', n=1)); P.view(s); P.fix(s, 'share'); self.assertEqual(d, V.digest(s))
class Life(unittest.TestCase):
    def test_changes_come_after_trouble(self):
        a = b = 0
        for k in ('tribe', 'nomad', 'city', 'kingdom', 'dynasty', 'nation'):
            for i in range(6):
                L = run(k, f'c{i}', 60)['log']; cr = [z[0] for z in L if z[1] == 'cr']
                for z in L:
                    if z[1] in ('add', 'merge', 'give', 'staff+', 'seat', 'own'): ok = any(0 <= z[0] - t <= 9 for t in cr); a += ok; b += not ok
        self.assertGreater(a, 100); self.assertGreater(a / (a + b), .95)
    def test_everyone_in_a_seat_is_an_adult_even_when_the_heir_is_a_child(self):
        reg = 0
        for k in ('nomad', 'kingdom', 'dynasty'):
            for i in range(8):
                s = new(k, f'a{i}', 'see').s
                for _ in range(240): P.quarter(s); reg += s['reg'] > 0; self.assertTrue(all(P.age(s, n['h']) >= 18 for n in s['n']))
        self.assertGreater(reg, 20)
    def test_nobody_is_paid_with_money_that_is_not_there(self):
        for k in ('dynasty', 'nation', 'kingdom'):
            for i in range(5):
                s = new(k, f'm{i}', 'see').s
                for _ in range(200): c = s['cash']; P.quarter(s); d, got, p, out = s['bud']; self.assertLessEqual(out, p); self.assertLessEqual(out, max(c, 0) + got + 400); self.assertGreaterEqual(s['cash'], 0)
        s = new('nation').s; s.update(cash=0); f = P.rate; s['cap'] = {k: 0 for k in s['cap']}; P.ledger(s); self.assertEqual(s['bud'][1], s['bud'][3]); self.assertLess(s['bud'][3], s['bud'][2]); del f
    def test_a_new_seat_does_not_make_new_people(self): g = new('dynasty'); n = g.s['ppl']; g.send('do', dict(op='add', fn=['health'], up=0, how='exam')); g.send('do', dict(op='cut', n=1)); self.assertEqual(n, g.s['ppl'])
    def test_things_can_fall_apart_into_simpler_ones(self): l = [run('dynasty', f'z{i}', 120)['form'] for i in range(14)]; self.assertIn('dynasty', l); self.assertTrue(set(l) & {'kingdom', 'tribe'})
class Paths(unittest.TestCase):
    def test_no_single_road(self):
        for a, b in PATHS: self.assertTrue(any(any(z[1] == 'form' for z in go(a, b, f'g{i}').s['log']) for i in range(3)), (a, b))
        self.assertGreaterEqual(len(B['next']['tribe']), 3)
    def test_conditions_come_first(self):
        for k in ORD:
            for t in B['next'].get(k, {}): g = new(k); self.assertEqual('NOT_READY', code(lambda: g.send('do', dict(op='form', to=t))), (k, t))
    def test_replay(self):
        for k in ORD:
            g = new(k, 'r1')
            for i in range(60): g.send('face', dict(k=B['cr'][g.s['cr']['k']]['opt'][i % 3]['k'])) if g.s['cr'] and g.s['role'] == 'head' else g.send('tick', dict(n=3))
            self.assertEqual(g.s, P.Polity.load(copy.deepcopy(g.save())).s)
    def test_the_trip_counts_once(self):
        g = new('dynasty', 'e5')
        while not (g.s['cr'] and g.s['cr']['k'] == 'flood'): g.send('face', dict(k=B['cr'][g.s['cr']['k']]['opt'][0]['k'])) if g.s['cr'] else g.send('tick')
        self.assertEqual('BAD_ARGS', code(lambda: g.send('feed', dict(k='front', q=90)))); l = g.s['legit']; g.send('feed', dict(k='flood', q=90)); self.assertGreater(g.s['legit'], l); self.assertEqual('USED', code(lambda: g.send('feed', dict(k='flood', q=90))))
class Words(unittest.TestCase):
    def test_every_code_has_words(self):
        t = pathlib.Path(P.__file__).read_text('utf-8'); self.assertEqual(set(), set(re.findall(r"note\(s, '([a-z0-9+-]+)'", t)) - set(B['say'])); self.assertEqual(set(), set(re.findall(r"need\([^\n]*?'([A-Z_]{4,})'\)", t)) - set(B['code']) - {'SAVE_MISMATCH'}); self.assertEqual(set(), set(re.findall(r"\['([A-Z_]+)', (?:dict|a|\{)", t)) - set(B['why']))
        for k in ORD:
            f = B['form'][k]; self.assertEqual(set(), (set(f['fn']) | set(f['grow'])) - set(B['off'][k])); self.assertEqual(set(), set(B['cs'][k]) - set(B['cr'])); self.assertTrue(all(set(n['fn']) <= set(f['fn']) and n['how'] in list(f['hows']) + ['all', 'birth', 'age'] for n in f['o'])); self.assertEqual(set(f['fn']), {x for n in f['o'] for x in n['fn']})
    def test_no_real_rulers(self): t = str(B); self.assertFalse(any(x in t for x in ('朱元璋', '胡惟庸', '鐵木真', '成吉思汗', '合撒兒', '安祿山', '拿破崙', '伯里克利', '俾斯麥')))

class Heirs(unittest.TestCase):
    """死後的交接：hr 是新規則，沒打開就跟以前一字不差。"""
    def test_off_means_exactly_as_before(self):
        for k in ORD: g = new(k, 'hr0'); self.assertNotIn('hr', g.s); self.assertEqual('BAD_OP' if code(lambda: g.send('crown', dict(op='oath'))) == 'BAD_OP' else 'NOT_HERE', code(lambda: g.send('crown', dict(op='oath'))))
    def test_only_born_seats_have_a_family(self):
        for k in ORD:
            s = new(k, 'hr1', hr=1).s
            if s['n'][0]['how'] != 'birth': self.assertEqual([], s['hr']['l'])
        self.assertTrue(any(new('dynasty', f'hf{i}', hr=1).s['hr']['l'] for i in range(4)))
    def grown(self, form='dynasty', n=2):
        for i in range(60):
            g = new(form, f'hg{i}', hr=1); l = [c for c in g.s['hr']['l'] if P.yr9(g.s, c) >= 16]
            if len(l) >= n: return g, l
        self.fail('找不到有兩個成年兒子的一家')
    def test_naming_someone_moves_people_toward_him(self):
        g, l = self.grown(); c = l[-1]; a = P.claim(g.s, c); g.send('crown', dict(op='name', k=c['k'])); q = next(x for x in g.s['hr']['l'] if x['k'] == c['k']); self.assertGreater(P.claim(g.s, q), a); self.assertEqual(g.s['hr']['nm'], c['k'])
        for _ in range(5): g.send('tick')
        self.assertIn(code(lambda: g.send('crown', dict(op='name', k=c['k']))), ('SAME_HEIR', 'NO_KIN', 'NOT_HERE'))
    def test_a_close_race_turns_into_a_fight(self):
        """兩個人差不多、弟弟野心大、朝廷沒人信：多半要吵；差很多就不會。"""
        g, l = self.grown(); s = g.s; s['hr']['l'] = l[:2]
        for c in l[:2]: c.update(amb=95, sup=50, abl=60, aw=0)
        s['legit'] = 5; near = P.strife(s)[0]; a, b = P.line9(s); a['sup'], b['sup'], b['amb'], s['legit'] = 100, 0, 41, 100; far = P.strife(s)[0]; self.assertGreater(near, 0); self.assertLess(far, 0)
    def test_every_way_out_of_the_fight_ends_it(self):
        seen = set()
        for i in range(400):
            g = new('dynasty', f'hx{i}', hr=1); s = g.s
            for _ in range(160):
                if s['cr'] or s.get('end'): break
                P.quarter(s)
            if not s['cr'] or s['cr']['k'] != 'heir': continue
            k = 1 + len(seen) % 3; P.claimx(s, k, 2); self.assertEqual({}, s['hr']['x']); self.assertTrue(s['n'][0]['h']['nm']); seen.add((k, i))
            if len(seen) > 5: break
        self.assertGreater(len(seen), 2)
    def test_a_child_gets_someone_to_hold_the_seat(self):
        g, l = self.grown(n=1); s = g.s; kid = dict(l[0], b=s['t'] - 7 * 4, rel='son'); s['hr']['l'] = [kid]; n = s['n'][0]; P.heir9(s, n, n['h'], False); self.assertGreater(s['reg'], 30); self.assertEqual(s['hr']['kid']['k'], kid['k']); self.assertNotEqual(n['h']['k'], kid['k'])
    def test_replay_is_the_same(self):
        g, l = self.grown(); g.send('crown', dict(op='teach', k=l[0]['k']))
        for _ in range(12): code(lambda: g.send('tick'))
        self.assertEqual(V.digest(P.Polity.load(g.save()).s), V.digest(g.s))
if __name__ == '__main__': unittest.main()

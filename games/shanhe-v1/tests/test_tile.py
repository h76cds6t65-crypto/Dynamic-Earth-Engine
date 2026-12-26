"""天下：點一格走進一樣大的場景，離開只留紀錄。用法：python3 -m unittest tests.test_tile"""
import copy, json, unittest
from src import tile_candidate as T, valley_candidate as V
B = T.B; KINDS = ['feast', 'rite', 'fleet', 'battle']
def W(seed='u', side=1000000, me=None): return T.Realm(dict(seed=seed, side=side, **({'me': me} if me else {})))
def cue(g, k):
    for _ in range(60):
        q = next((c for c in g.s['cue'] if c['k'] == k and c['d0'] <= g.s['day'] <= c['d1']), None)
        if q: return q
        g.send('day', dict(n=1))
    raise AssertionError('等不到 ' + k)
def go_in(g, k, al='see'): q = cue(g, k); g.send('enter', {'at': q['at'], 'cue': q['i'], 'as': al}); return q
def run(g, n):
    while n > 0 and not g.s['on'].get('end'): m = min(60, n); g.send('run', dict(n=m)); n -= m
def until(g, ph):
    while T.phase(g.s['on'])['k'] != ph: g.send('run', dict(n=1))
class Same(unittest.TestCase):
    """這塊地和場景是同一塊：一樣大、一樣高、接得起來。"""
    def test_scene_is_exactly_one_tile(self):
        for S in B['sides']:
            g = W(side=S); f = T.frame(g.s, 'r5c6'); t = T.tile(g.s, 'r5c6'); self.assertEqual(S, f['side_mm']); self.assertEqual([6 * S, 5 * S], f['origin_mm']); self.assertEqual((6 * S, 5 * S, S), (t['x0'], t['y0'], t['side']))
            g.send('enter', dict(at='r5c6')); m = g.s['on']['me']; self.assertTrue(0 <= m['x'] < S and 0 <= m['y'] < S)
            for x, y in ((S, 0), (0, S), (-1, 5), (S + 5, S + 5)):
                with self.assertRaises(V.Rejected) as e: g.send('go', dict(x=x, y=y))
                self.assertEqual('EDGE', str(e.exception))
    def test_frame_round_trip_is_exact(self):
        g = W(); n = 0
        for k in ('r0c0', 'r5c6', 'r11c17'):
            f = T.frame(g.s, k)
            for p in ((0, 0, 0), (999999, 1, -12345), (123456, 654321, 640000)): e = T.to_engine(f, *p); self.assertEqual(p, tuple(T.from_engine(f, e))); self.assertEqual(-(f['origin_mm'][1] + p[1]), e[1]); n += 1
        self.assertEqual(9, n)
    def test_neighbours_meet_without_a_step(self):
        for S in (500000, 5000000):
            L = T.L(W(side=S).s); worst = 0
            for r in range(1, 11):
                for i in range(12):
                    y = r * S + i * S // 12
                    for c in (3, 8, 12): X = c * S; worst = max(worst, abs(L.height(X - 1, y) - L.height(X, y)))
            self.assertLess(worst, 90, S)  # 兩格交界處，相鄰一公釐的高度差不到九公分
    def test_same_seed_same_land(self):
        a, b, c = T.Land('u', 1000000), T.Land('u', 1000000), T.Land('v', 1000000); P = [(i * 991777 % 18000000, i * 733331 % 12000000) for i in range(300)]
        self.assertEqual([a.height(*p) for p in P], [b.height(*p) for p in P]); self.assertNotEqual([a.height(*p) for p in P], [c.height(*p) for p in P])
    def test_every_tile_can_be_entered(self):
        g = W('all'); n = 0
        for r in range(B['rows']):
            for c in range(B['cols']): g.send('enter', dict(at=f'r{r}c{c}')); m = g.s['on']['me']; L = T.L(g.s); wet = L.depth(c * 1000000 + m['x'], r * 1000000 + m['y']) >= 500; self.assertEqual(wet, bool(m['b'])); g.send('leave', {}); n += 1
        self.assertEqual(216, n); self.assertEqual({}, g.s['on'])
    def test_bad_tile_ids(self):
        g = W()
        for k, code in (('r12c0', 'OUTSIDE'), ('r0c18', 'OUTSIDE'), ('r01c2', 'BAD_ARGS'), ('x', 'BAD_ARGS'), (5, 'BAD_ARGS')):
            with self.assertRaises(V.Rejected) as e: g.send('enter', dict(at=k))
            self.assertEqual(code, str(e.exception))
class Gone(unittest.TestCase):
    """離開以後場景不見，只剩紀錄。"""
    def test_nothing_of_the_scene_is_left(self):
        for k in KINDS:
            g = W('gone'); go_in(g, k, 'lead' if B['kind'][k].get('lead') else 'see'); run(g, 100); big = len(json.dumps(g.s['on'])); self.assertTrue(g.live['cmds']); z = g.send('leave', {}); self.assertEqual({}, g.s['on']); self.assertIsNone(g.live); t = json.dumps(g.save()); self.assertNotIn('"gr"', t); self.assertNotIn('"run"', t); self.assertLess(len(json.dumps(z)), 1400, k); self.assertGreater(big, 0); self.assertEqual(z, g.s['log'][-1])
    def test_save_holds_receipts_only_and_replays(self):
        g = W('rep')
        for k in KINDS: go_in(g, k); run(g, 200); g.send('leave', {})
        self.assertEqual(set(), {r[0] for r in g.rows} - {'day', 'settle'}); h = T.Realm.load(json.loads(json.dumps(g.save()))); self.assertEqual(V.digest(g.s), V.digest(h.s))
    def test_reload_inside_comes_back_inside(self):
        g = W('mid'); go_in(g, 'battle', 'lead'); until(g, 'fight'); run(g, 77); g.send('order', dict(g=0, k='hold')); h = T.Realm.load(json.loads(json.dumps(g.save()))); self.assertEqual(g.s['on'], h.s['on']); self.assertEqual(g.send('leave', {}), h.send('leave', {}))
    def test_same_result_cannot_be_counted_twice(self):
        g = W('twice'); go_in(g, 'battle'); z = g.send('leave', {}); s = copy.deepcopy(g.s)
        with self.assertRaises(V.Rejected) as e: T.settle(s, copy.deepcopy(z), 0)
        self.assertEqual('STALE', str(e.exception))
    def test_forged_result_is_refused(self):
        g = W('forge'); q = cue(g, 'battle'); z = T.alone(g.s, q); a = next(iter(z['acc'].values())); a['ppl'][1] += 5
        with self.assertRaises(V.Rejected) as e: T.settle(copy.deepcopy(g.s), z, 0)
        self.assertEqual('UNBALANCED', str(e.exception))
class Books(unittest.TestCase):
    """人和東西一個都不會憑空多出來或不見。"""
    def test_accounts_balance_every_second(self):
        for k in KINDS:
            g = W('bal' + k); go_in(g, k)
            while not g.s['on'].get('end'): self.assertTrue(all(v == 0 for v in T.audit(g.s).values())); g.send('run', dict(n=7))
            z = g.send('leave', {}); self.assertTrue(all(v == 0 for v in T.audit(g.s).values()))
            for a in z['acc'].values(): self.assertEqual(a['ppl'][0], a['ppl'][1] + a['ppl'][2] + a['ppl'][3])
    def test_ninety_days_on_every_size(self):
        for S in B['sides']:
            g = W('long', S)
            for _ in range(3): g.send('day', dict(n=30))
            self.assertLessEqual(set(KINDS), {z['k'] for z in g.s['log']}); self.assertLessEqual({z['k'] for z in g.s['log']}, set(KINDS) | set(B['big'])); self.assertTrue(all(v == 0 for v in T.audit(g.s).values()))
    def test_marks_fade_but_graves_stay(self):
        g = W('mark'); q = go_in(g, 'feast'); g.send('leave', {}); self.assertEqual({'ash', 'trample'}, {m['k'] for m in g.s['mk'][q['at']]}); b = go_in(g, 'battle'); g.send('leave', {}); g.send('day', dict(n=30)); g.send('day', dict(n=30)); self.assertFalse([m for m in g.s['mk'].get(q['at'], []) if m['d'] < 20 and m['u']]); self.assertIn('grave', {m['k'] for m in g.s['mk'][b['at']]})
class People(unittest.TestCase):
    """誰可以去、誰可以決定。"""
    def test_under_eighteen(self):
        for y in (4, 12, 17):
            g = W('kid', me=dict(nm='小禾', sx='f', y=y))
            for k in ('fleet', 'battle'):
                q = cue(g, k)
                with self.assertRaises(V.Rejected) as e: g.send('enter', {'at': q['at'], 'cue': q['i']})
                self.assertEqual('UNDERAGE', str(e.exception))
            q = cue(g, 'rite')
            with self.assertRaises(V.Rejected) as e: g.send('enter', {'at': q['at'], 'cue': q['i'], 'as': 'lead'})
            self.assertEqual('UNDERAGE', str(e.exception)); g.send('enter', {'at': q['at'], 'cue': q['i']}); g.send('leave', {})
    def test_no_children_in_battle_or_at_sea(self):
        g = W('nokid')
        for k in ('fleet', 'battle'): go_in(g, k); self.assertFalse({'kid', 'elder'} & {q['k'] for q in g.s['on']['gr']}); g.send('leave', {})
    def test_watching_is_not_leading(self):
        g = W('see'); go_in(g, 'battle')
        for op, a in (('pick', dict(k='line')), ('order', dict(g=0, k='hold'))):
            with self.assertRaises(V.Rejected) as e: g.send(op, a)
            self.assertEqual('NO_AUTHORITY', str(e.exception))
        g.send('leave', {}); go_in(g, 'feast')
        with self.assertRaises(V.Rejected) as e: g.send('order', dict(g=0, k='hold'))
        self.assertEqual('NO_AUTHORITY', str(e.exception))
    def test_cannot_command_the_other_side(self):
        g = W('foe'); go_in(g, 'battle', 'lead'); i = next(i for i, q in enumerate(g.s['on']['gr']) if q['sd'] == 1)
        with self.assertRaises(V.Rejected) as e: g.send('order', dict(g=i, k='hold'))
        self.assertEqual('NO_AUTHORITY', str(e.exception))
    def test_too_few_people(self):
        g = W('few'); q = cue(g, 'feast'); p = g.s['pool'][q['a']]
        for n, small in ((40, 1), (400, 0)): s = copy.deepcopy(g.s); s['pool'][q['a']]['ppl'] = n; self.assertEqual(small, T.alone(s, q).get('small', 0))
        s = copy.deepcopy(g.s); s['pool'][q['a']]['ppl'] = 9; self.assertIsNone(T.alone(s, q)); self.assertGreater(p['ppl'], 40)
        with self.assertRaises(V.Rejected) as e: T.enter(s, {'at': q['at'], 'cue': q['i']})
        self.assertEqual('LACK_PEOPLE', str(e.exception))
class Play(unittest.TestCase):
    def test_sending_others_uses_the_same_rules(self):
        """你站在旁邊什麼都不做，結果和交給別人辦完全一樣。"""
        for k in KINDS:
            a, b = W('sameA'), W('sameA'); q = cue(a, k); cue(b, k); a.send('send', dict(cue=q['i'])); z = a.s['log'][-1]; go_in(b, k); run(b, 2000); w = b.send('leave', {})
            for f in ('acc', 'act', 'mk', 'sec'): self.assertEqual(z[f], w[f], (k, f))
    def test_leaving_early_is_finished_by_others(self):
        g = W('early'); go_in(g, 'battle'); run(g, 20); z = g.send('leave', {}); self.assertEqual(1, z['early']); self.assertIn('win', z); self.assertGreater(z['sec'], 400)
    def test_choices_matter(self):
        for k, ph, a, b, f in (('rite', 'offer', 'ox', 'rice', lambda z: sum(q['goods'][2] for q in z['acc'].values())), ('feast', 'eat', 'poor', 'old', lambda z: sum(q['food'][2] for q in z['acc'].values())), ('fleet', 'cloud', 'drop', 'reef', lambda z: z['acc']['fleet']['cargo'][2])):
            r = []
            for c in (a, b): g = W('pick'); go_in(g, k, 'lead' if B['kind'][k].get('lead') else 'see'); until(g, ph); g.send('pick', dict(k=c)); r.append(f(g.send('leave', {})))
            self.assertGreater(r[0], r[1], k)
    def test_battle_is_fair(self):
        w = [0, 0, 0]
        for i in range(60): g = W(f'fair{i}'); w[T.alone(g.s, cue(g, 'battle'))['win']] += 1
        self.assertGreater(min(w[0], w[1]) * 100, max(w[0], w[1]) * 45, w)
    def test_praying_for_rain_does_not_change_the_wind(self):
        a, b = W('rain'), W('rain')
        for g, c in ((a, 'rain'), (b, 'thank')): go_in(g, 'rite', 'lead'); until(g, 'read'); w = dict(g.s['on']['wind']); g.send('pick', dict(k=c)); self.assertEqual(w, g.s['on']['wind']); g.send('leave', {})
        self.assertEqual(a.s['day'], b.s['day']); self.assertEqual(a.s['cue'], b.s['cue'])
    def test_things_found_are_remembered(self):
        g = W('find'); k = 'r4c4'; g.send('enter', dict(at=k)); x = g.s['on']; n, px, py = x['sp'][0]
        for _ in range(8):
            g.send('go', dict(x=px, y=py, run=1)); run(g, 400)
            if g.s['on']['got']: break
        z = g.send('leave', {}); self.assertEqual(z['got'], g.s['kn'].get(k, []))
    def test_text_is_complete(self):
        for k, K in B['kind'].items():
            for p in K['ph']: self.assertTrue(p['name'] and p['tx']); self.assertTrue(not p.get('opt') or [o for o in p['opt'] if o[3] == 'c'], (k, p['k']))
        used = {l.split("'")[0] for l in open(T.__file__, encoding='utf-8').read().split("tell(x, '")[1:]} - {'open', 'ph', 'block', 'pick', 'auto'}; self.assertEqual(set(), used - set(B['say']))
if __name__ == '__main__': unittest.main()

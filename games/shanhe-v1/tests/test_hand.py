"""親手操縱：一秒二十拍的移動、揮、擋、騎馬、拿東西。用法：python3 -m unittest tests.test_hand"""
import copy, json, pathlib, unittest
from src import tile_candidate as T, valley_candidate as V
K = T.K9; ATK, GRD, USE, DASH, JUMP = K.ATK, K.GRD, K.USE, K.DASH, K.JUMP
def W(seed='hb1', side=1000000, **o): return T.Realm(dict(seed=seed, side=side, **o))
def cue(g, k):
    for _ in range(60):
        q = next((c for c in g.s['cue'] if c['k'] == k and c['d0'] <= g.s['day'] <= c['d1']), None)
        if q: return q
        g.send('day')
def walk(seed='hb1'): g = W(seed); g.send('enter', dict(at=T.cid(*T.L(g.s).place['farm1']['k']))); g.send('hand', {}); return g
def war(seed='hb1', al='lead'):
    g = W(seed); q = cue(g, 'battle'); g.send('enter', {'at': q['at'], 'cue': q['i'], 'as': al})
    while T.phase(g.s['on'])['k'] != 'fight': g.send('run', dict(n=5))
    g.send('hand', {}); return g
def put(g, A=0, M=0, ya=None, pi=0, b=0, n=1):
    h = g.s['on']['h']
    for _ in range(n): g.send('run', dict(n=1, i=[[20, A, M, h['ya'] if ya is None else ya, pi, b]]))
def beats(g, l): assert sum(q[0] for q in l) == 20; g.send('run', dict(n=1, i=l))
class Moves(unittest.TestCase):
    def test_no_input_no_hand(self):
        g = walk(); m = dict(g.s['on']['me']); g.send('hand', dict(on=0))
        with self.assertRaises(V.Rejected): put(g)
        self.assertEqual((m['x'], m['y']), (g.s['on']['me']['x'], g.s['on']['me']['y']))
    def test_beats_must_add_up_and_stay_in_range(self):
        g = walk(); d = V.digest(g.s)
        for i in ([[19, 0, 0, 0, 0, 0]], [[21, 0, 0, 0, 0, 0]], [[20, 4096, 0, 0, 0, 0]], [[20, 0, 101, 0, 0, 0]], [[20, 0, 0, -1, 0, 0]], [[20, 0, 0, 0, 1025, 0]], [[20, 0, 0, 0, 0]], [], 'x', [[20.0, 0, 0, 0, 0, 0]], [[True] + [0] * 5]):
            with self.assertRaises(V.Rejected): g.send('run', dict(n=1, i=i))
        with self.assertRaises(V.Rejected): g.send('run', dict(n=2, i=[[20, 0, 0, 0, 0, 0]]))
        self.assertEqual(d, V.digest(g.s))
    def test_walk_run_and_stamina(self):
        g = walk(); a = dict(g.s['on']['me']); put(g, 0, 100, n=3); b = dict(g.s['on']['me']); d1 = b['y'] - a['y']; self.assertTrue(5000 < d1 < 12000, d1); st = g.s['on']['h']['st']; put(g, 2048, 100, b=DASH, n=3); d2 = b['y'] - g.s['on']['me']['y']; self.assertGreater(d2, d1); self.assertLess(g.s['on']['h']['st'], st); put(g, n=6); self.assertEqual(1000, g.s['on']['h']['st'])
    def test_stays_inside_the_tile(self):
        g = walk()
        for A in (0, 1024, 2048, 3072): put(g, A, 100, b=DASH, n=3)
        s = g.s['on']['me']; self.assertTrue(0 <= s['x'] < g.s['side'] and 0 <= s['y'] < g.s['side'])
    def test_jump_goes_up_and_lands(self):
        g = walk(); beats(g, [[1, 0, 0, 0, 0, JUMP], [4, 0, 0, 0, 0, 0], [15, 0, 0, 0, 0, 0]]); e = [q[1] for q in g.s['on']['h']['ev']]; self.assertIn('jump', e); self.assertEqual(0, g.s['on']['h']['z']) if 'land' in e else put(g); self.assertEqual(0, g.s['on']['h']['z'])
    def test_horse_is_faster_and_can_be_left(self):
        g = walk(); x = lambda: g.s['on']; o = lambda: x()['h']['hs']; self.assertTrue(o()); a = K.ang(o()['x'] - x()['me']['x'], o()['y'] - x()['me']['y'])
        for _ in range(8):
            if T.hyp(o()['x'] - x()['me']['x'], o()['y'] - x()['me']['y']) < 2200: break
            put(g, a, 60, ya=a)
        put(g, ya=a); beats(g, [[1, 0, 0, a, 0, USE], [19, 0, 0, a, 0, 0]]); self.assertEqual(1, x()['h']['hs']['on']); p = (x()['me']['x'], x()['me']['y']); put(g, 0, 100, b=DASH, n=5); self.assertGreater(T.hyp(x()['me']['x'] - p[0], x()['me']['y'] - p[1]), 22000); put(g, n=4); beats(g, [[1, 0, 0, 0, 0, USE], [19, 0, 0, 0, 0, 0]]); self.assertEqual(0, x()['h']['hs']['on'])
    def test_ship_keeps_you_on_deck(self):
        g = W(); q = cue(g, 'fleet'); g.send('enter', {'at': q['at'], 'cue': q['i'], 'as': 'see'}); g.send('hand', {}); h = lambda: g.s['on']['h']; self.assertEqual(1, h()['dk'])
        for A in (0, 1024, 2048, 3072, 512): put(g, A, 100, n=8); self.assertTrue(-6100 <= h()['dx'] <= 9500 and abs(h()['dy']) <= 2300); s = g.s['on']['gr'][g.s['on']['me']['on']]; self.assertLess(T.hyp(s['x'] - g.s['on']['me']['x'], s['y'] - g.s['on']['me']['y']), 6000)
class Arms(unittest.TestCase):
    def swing(self, g, d): ya = g.s['on']['h']['ya']; beats(g, [[11, 0, 0, ya, 0, ATK | d << 4], [9, 0, 0, ya, 0, 0]]); return g.s['on']['h']['ev']
    def test_swing_needs_time_and_tires(self):
        g = war(); s = copy.deepcopy(g.s); X = s['on']; h = X['h']; self.assertEqual(1000, h['st']); seen = []; low = 1000
        for b in range(30): K.beat(s, X, [0, 0, h['ya'], 0, ATK if b < 12 else 0]); seen.append(h['a']); low = min(low, h['st'])
        self.assertLess(low, 1000); self.assertGreaterEqual(seen.count('u'), 6); self.assertLess(seen.index('u'), seen.index('h')); self.assertLess(seen.index('h'), seen.index('b'))
    def test_only_a_matching_guard_stops_a_blow(self):
        """同一個對手、同一刀：擋對方向沒事，擋錯方向會受傷。"""
        g = war(); x = lambda: g.s['on']; h = lambda: x()['h']; put(g, b=2 << 7); g0 = None
        e = min((q for q in x()['gr'] if q['sd'] == 1 and T.up(q)), key=lambda q: T.hyp(q['x'] - x()['me']['x'], q['y'] - x()['me']['y'])); x()['me']['x'], x()['me']['y'] = e['x'] - K.span(e) - 9000, e['y']
        for _ in range(60):
            f = next((f for f in h()['fo'] if f['a'] == 'u'), None)
            if f: g0 = copy.deepcopy(g.s); break
            put(g, ya=K.ang(e['x'] - x()['me']['x'], e['y'] - x()['me']['y']))
        self.assertIsNotNone(g0); out = {}
        for name, k in (('right', 0), ('wrong', 1)):
            s = copy.deepcopy(g0); X = s['on']; H = X['h']; f = next(f for f in H['fo'] if f['a'] == 'u'); hp = H['hp']; ev = []
            for _ in range(30):
                f = next((q for q in H['fo'] if q['i'] == f['i']), f); ya = K.ang(f['x'] - X['me']['x'], f['y'] - X['me']['y']); n = len(H['ev']); K.beat(s, X, [0, 0, ya, 0, GRD | (f['d'] ^ k) << 4]); ev += [q[1] for q in H['ev'][n:]]
                if 'block' in ev or 'hurt' in ev: break
            out[name] = (hp - H['hp'], ev)
        self.assertIn('block', out['right'][1]); self.assertEqual(0, out['right'][0]); self.assertIn('hurt', out['wrong'][1]); self.assertGreater(out['wrong'][0], 0)
    def test_down_is_carried_off_not_killed(self):
        g = war(); x = lambda: g.s['on']; x()['h']['hp'] = 1; e = next(q for q in x()['gr'] if q['sd'] == 1 and T.up(q)); x()['me']['x'], x()['me']['y'] = e['x'] - K.span(e) - 6000, e['y']
        for _ in range(80):
            if x()['h']['dn'] or x()['end']: break
            put(g, ya=K.ang(e['x'] - x()['me']['x'], e['y'] - x()['me']['y']))
        self.assertEqual(1, x()['h']['dn']); g.send('hand', dict(on=0))
        with self.assertRaises(V.Rejected): g.send('hand', {})
        while not x()['end']: g.send('run', dict(n=60))
        g.send('leave'); self.assertNotIn('dead', g.s['me']); self.assertGreater(g.s['me']['st'], 0)
    def test_kills_come_out_of_the_enemy_group(self):
        from tests.bots import K as _; g = war('hb2'); x = lambda: g.s['on']; n0 = sum(q['n'] for q in x()['gr'] if q['sd'] == 1); h = lambda: x()['h']; km = 0; e = next(q for q in x()['gr'] if q['sd'] == 1 and q['k'] == 'foot'); x()['me']['x'], x()['me']['y'] = e['x'] - K.span(e) - 7000, e['y']; put(g, b=2 << 7)
        for _ in range(140):
            if h()['km'] or h()['dn'] or x()['end']: break
            s = copy.deepcopy(g.s); X = s['on']; l = []
            for b in range(20):
                H, m = X['h'], X['me']; f = min((f for f in H['fo'] if f['a'] != 'f'), key=lambda f: T.hyp(f['x'] - m['x'], f['y'] - m['y']), default=None); ya, bits, M = H['ya'], 0, 0
                if f:
                    d = T.hyp(f['x'] - m['x'], f['y'] - m['y']); ya = K.ang(f['x'] - m['x'], f['y'] - m['y'])
                    if f['a'] in ('u', 'h'): bits = GRD | f['d'] << 4
                    elif d > K.W[H['it']]['r'] - 300: M = 100
                    elif H['a'] == '' or H['a'] == 'u' and H['n'] < K.W[H['it']]['up']: bits = ATK | (b // 5 % 4) << 4
                q = [ya, M, ya, 0, bits]; K.beat(s, X, q); l.append([1] + q)
            g.send('run', dict(n=1, i=l))
        self.assertGreaterEqual(h()['km'], 1); self.assertLessEqual(sum(q['n'] for q in x()['gr'] if q['sd'] == 1), n0 - h()['km'])
    def test_nobody_gets_hurt_outside_battle(self):
        g = walk(); x = lambda: g.s['on']; n = [q['n'] for q in x()['gr']]
        for d in range(4):
            for q in self.swing(g, d): self.assertNotIn(q[1], ('cut', 'fell', 'hurt'))
        self.assertEqual(n, [q['n'] for q in x()['gr']]); self.assertEqual([], x()['h']['fo'])
    def test_children_are_never_on_a_battlefield(self):
        g = T.Realm(dict(seed='kid', side=1000000, me=dict(nm='小禾', sx='f', y=17))); q = cue(g, 'battle')
        with self.assertRaises(V.Rejected) as e: g.send('enter', {'at': q['at'], 'cue': q['i'], 'as': 'see'})
        self.assertEqual('UNDERAGE', str(e.exception))
class Saves(unittest.TestCase):
    def test_replay_gives_the_same_world(self):
        g = walk('rp'); [put(g, A, 100, ya=A, b=b) for A, b in ((0, 0), (700, DASH), (1500, JUMP), (3000, ATK | 1 << 4), (3000, 0), (900, GRD))]; r = T.Realm.load(g.save()); self.assertEqual(V.digest(g.s), V.digest(r.s)); put(g, 5, 100); put(r, 5, 100); self.assertEqual(V.digest(g.s), V.digest(r.s)); g.send('leave'); r.send('leave'); self.assertEqual(V.digest(g.s), V.digest(r.s)); self.assertNotIn('h', g.s['on'])
    def test_saves_from_the_last_version_still_load(self):
        """0.10 版存的檔：一份在地圖上，一份人還在祭祀的場景裡。讀得回來，也能接著自己走。"""
        for f in ('save', 'inside'):
            d = json.loads((pathlib.Path(__file__).parent / f'data/tile_v10_{f}.json').read_text('utf-8')); g = T.Realm.load(d); self.assertEqual(d['digest'], V.digest(g.s))
            if f == 'inside': g.send('hand', {}); put(g, 0, 100); g.send('leave')
            g.send('day'); self.assertEqual(V.digest(g.s), V.digest(T.Realm.load(g.save()).s))
    def test_old_worlds_do_not_change(self):
        """沒有親手操縱、沒有職業的地圖，狀態裡不多任何東西。"""
        g = W('old'); q = cue(g, 'feast'); g.send('enter', {'at': q['at'], 'cue': q['i'], 'as': 'see'}); g.send('run', dict(n=60)); self.assertNotIn('h', g.s['on']); self.assertNotIn('w', g.s); self.assertNotIn('era', g.s); g.send('leave'); g.send('day', dict(n=10)); self.assertNotIn('w', g.s)
if __name__ == '__main__': unittest.main()

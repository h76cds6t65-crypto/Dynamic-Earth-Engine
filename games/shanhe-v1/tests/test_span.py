"""跨地塊的大事：一件事同時占好幾格。python3 -m unittest tests.test_span"""
import copy, unittest
from src import span_candidate as P, tile_candidate as T, valley_candidate as V
B = T.B; BIG = tuple(B['big'])
def world(k, seed='s1', side=1000000, al='lead', y=24, via=None):
    g = T.Realm(dict(seed=seed, side=side, me=dict(y=y)))
    for _ in range(9):
        q = next(c for c in g.s['cue'] if c['k'] == k)
        if q['d0'] <= g.s['day']: break
        g.send('day')
    g.send('begin', {'cue': q['i'], 'as': al, **({'via': via} if via else {})}); return g
def play(g, pick=None, till=None):
    n = 0
    while g.s['big'] and n < 400 and not (till and till(g.s['big'])):
        b = g.s['big']; n += 1
        if b['ask'] and b['al'] == 'lead': g.send('opt', dict(k=(pick or {}).get(b['ask']) or next(o[0] for o in P.opts(b, b['ask']) if o[3] == 'c'))); continue
        g.send('pass', dict(m=10, halt=1))
    return g
class Cells(unittest.TestCase):
    def test_every_kind_covers_several_tiles_that_touch(self):
        for k in BIG:
            g = world(k); c = [T.rc(z) for z in g.s['big']['cells']]; self.assertGreaterEqual(len(c), 3, k); self.assertEqual(len(set(c)), len(c))
            seen, todo = {c[0]}, [c[0]]
            while todo: r, q = todo.pop(); n = [z for z in c if z not in seen and max(abs(z[0] - r), abs(z[1] - q)) <= 1]; seen |= set(n); todo += n
            self.assertEqual(len(seen), len(c), k)
    def test_ships_stay_on_deep_water_and_people_on_land(self):
        for i in range(6):
            g = world('voyage', f'w{i}'); L = T.L(g.s); self.assertTrue(all(L.kind[T.rc(k)]['t'] in ('sea', 'ocean', 'coast') for k in g.s['big']['cells'])); D = P.lens(g.s['big']['path']); self.assertTrue(all(L.depth(*P.at(g.s['big']['path'], D, D[-1] * j // 40)[:2]) > 0 for j in range(41)))
            g = world('pilgrim', f'w{i}'); L = T.L(g.s); self.assertFalse(any(L.kind[T.rc(k)]['t'] in ('sea', 'ocean') for k in g.s['big']['cells']))
    def test_own_route_changes_the_tiles_and_bad_routes_are_refused(self):
        g = world('voyage', 'a'); base = g.s['big']['cells']; L = T.L(g.s); far = next(k for k in sorted(L.mid) if P.nav(L, k) and T.cid(*k) not in base and L.mid[k] < -30000); h = world('voyage', 'a', via=[T.cid(*far)]); self.assertIn(T.cid(*far), h.s['big']['cells']); self.assertNotEqual(base, h.s['big']['cells']); land = L.place['farm1']['k']
        with self.assertRaises(V.Rejected) as e: world('voyage', 'a', via=[T.cid(*land)])
        self.assertEqual('NO_WATER', str(e.exception))
    def test_one_big_event_at_a_time(self):
        g = world('voyage'); q = next(c for c in g.s['cue'] if c['k'] in BIG and c['i'] != g.s['big']['i'])
        with self.assertRaises(V.Rejected) as e: g.send('begin', {'cue': q['i']})
        self.assertEqual('BUSY', str(e.exception))
class Clock(unittest.TestCase):
    def test_step_size_does_not_matter(self):
        for k in BIG:
            a, b = world(k, al='see'), world(k, al='see'); m = 25 if k == 'front' else 90; a.send('pass', dict(m=m)); [b.send('pass', dict(m=1)) for _ in range(m)]; self.assertEqual(V.digest(a.s), V.digest(b.s), k); self.assertEqual(V.digest(a.save()['rows']), V.digest(b.save()['rows']))
    def test_a_second_inside_is_a_second_outside(self):
        for k in ('voyage', 'pilgrim', 'flood'):
            a, b = world(k, al='see'), world(k, al='see'); a.send('pass', dict(m=30)); b.send('enter', dict(at=b.s['big']['cells'][0], big=1)); [b.send('run', dict(n=60)) for _ in range(30)]; b.send('leave'); self.assertEqual(a.s['big'], b.s['big'], k); self.assertEqual((a.s['day'], a.s['sec']), (b.s['day'], b.s['sec']))
    def test_begins_on_a_whole_minute_after_an_odd_second(self):
        g = T.Realm(dict(seed='s1', side=1000000)); g.send('enter', dict(at='r5c5')); g.send('run', dict(n=37)); g.send('leave'); q = next(c for c in g.s['cue'] if c['k'] == 'voyage'); g.send('begin', {'cue': q['i'], 'as': 'see'}); self.assertEqual(0, g.s['sec'] % 60); play(g); self.assertEqual('voyage', g.s['log'][-1]['k']); self.assertTrue(g.s['log'][-1]['act'])
    def test_nobody_answers_then_the_custom_is_followed(self):
        g = world('front'); g.send('pass', dict(m=1)); self.assertEqual('main', g.s['big']['ask']); g.send('pass', dict(m=11)); self.assertEqual('mid', g.s['big']['act']['main'])
class Fleet(unittest.TestCase):
    def test_unloading_strings_the_fleet_out_over_forty_kilometres(self):
        far, near = [], []
        for i in range(10):
            for pick, l in ((dict(order='go', gap='on', miss='lamp'), far), (dict(order='all', gap='moor', miss='lamp'), near)):
                g, m = world('voyage', f'f{i}', 5000000), [0]; play(g, pick, lambda b: m.__setitem__(0, max(m[0], P.spread(b)))); l.append(m[0] / 1e6)
        self.assertGreater(sum(far) / 10, 30); self.assertGreater(max(far), 40); self.assertLess(max(near), 25)
    def test_only_two_ships_unload_at_once(self): b = world('voyage').s['big']; t = sorted(g['rd'] for g in b['gr']); self.assertGreater(t[-1], t[0] * 2); self.assertTrue(all(z % 60 == 0 for z in t))
    def test_each_ship_is_in_one_tile_and_the_scene_shows_only_those(self):
        g = play(world('voyage', 'f1', 5000000), dict(order='go', gap='on'), lambda b: b['t'] > 5 * 3600); b = g.s['big']; w = P.where(g.s, b); self.assertGreater(len(set(w)), 2)
        for k in b['cells']:
            here = [q[0] for q in P.inside(g.s, b, k)]; self.assertEqual(here, [i for i, z in enumerate(b['gr']) if w[i] == k and z['st'] not in ('in', 'lost', 'sunk')]); h = copy.deepcopy(g); h.send('enter', dict(at=k, big=1)); self.assertEqual(here, [i for i, z in enumerate(h.s['on']['gr']) if z['st'] != 'off'])
    def test_riding_out_of_the_tile_tells_the_next_one(self):
        g = play(world('voyage', 'f1'), dict(order='go', gap='on'), lambda b: b['t'] > 7200); b = g.s['big']; i = max((j for j, z in enumerate(b['gr']) if z['st'] == 'sail'), key=lambda j: b['gr'][j]['s']); at = P.where(g.s, b)[i]; g.send('enter', dict(at=at, big=1, on=i)); self.assertEqual(i, g.s['on']['me']['on'])
        for _ in range(40):
            if g.s['on']['nx'] or g.s['on']['end']: break
            g.send('run', dict(n=60))
        nx = g.s['on']['nx']; self.assertIn(nx, b['cells']); self.assertNotEqual(at, nx); g.send('leave'); g.send('enter', dict(at=nx, big=1, on=i)); self.assertEqual(i, g.s['on']['me']['on'])
class Books(unittest.TestCase):
    def test_saved_anywhere_and_balanced(self):
        for k in BIG:
            g = world(k, 'z4', 2000000)
            for i in range(6):
                if not g.s['big']: break
                for step in (lambda: g.send('pass', dict(m=35, halt=1)), lambda: g.send('enter', dict(at=P.where(g.s, g.s['big'])[i % 3], big=1)), lambda: g.send('run', dict(n=47)), lambda: g.send('leave')):
                    if not g.s['big']: break
                    if g.s['big']['ask'] and not g.s['on']: g.send('opt', dict(k=P.options(g.s)[0]['k']))
                    step(); m = T.Realm.load(copy.deepcopy(g.save())); self.assertEqual(m.s, g.s, k); self.assertTrue(all(v == 0 for v in T.audit(g.s).values()))
            if g.s['on']: g.send('leave')
            play(g); z = g.s['log'][-1]; self.assertEqual(1, z['big']); self.assertTrue(all(v == 0 for v in T.audit(g.s).values())); self.assertEqual(T.Realm.load(g.save()).s, g.s)
    def test_ending_while_you_are_inside(self):
        g = play(world('flood', 'z4'), None, lambda b: b['t'] > 6 * 3600); g.send('enter', dict(at=g.s['big']['cells'][-1], big=1)); n = 0
        while not g.s['on']['end'] and n < 900:
            n += 1
            if g.s['big'] and g.s['big']['ask']: g.send('opt', dict(k=P.options(g.s)[0]['k']))
            g.send('run', dict(n=60))
        self.assertTrue(g.s['on']['end']); self.assertEqual({}, g.s['big']); self.assertEqual('flood', g.s['log'][-1]['k']); g.send('leave'); self.assertEqual({}, g.s['on']); self.assertEqual(T.Realm.load(g.save()).s, g.s)
    def test_traces_are_left_on_the_right_tiles(self):
        g = play(world('front', 'z4')); z = g.s['log'][-1]; self.assertTrue(z['mk']); self.assertTrue(all(m[4] in z['cells'] and 0 <= m[1] < g.s['side'] and 0 <= m[2] < g.s['side'] for m in z['mk'])); self.assertGreaterEqual(len({m[4] for m in z['mk']}), 2); self.assertTrue(all(g.s['mk'].get(m[4]) for m in z['mk']))
    def test_going_in_and_out_leaves_no_scene_behind(self): g = world('pilgrim'); n = len(str(g.save())); [(g.send('enter', dict(at=g.s['big']['cells'][i], big=1)), g.send('leave')) for i in range(5)]; self.assertEqual({}, g.s['on']); self.assertLess(len(str(g.save())) - n, 700)
class War(unittest.TestCase):
    def test_both_sides_have_the_same_chance(self):
        w = [play(world('front', f'q{i}')).s['log'][-1]['win'] for i in range(40)]; self.assertGreater(w.count(0), 9); self.assertGreater(w.count(1), 9)
    def test_reserves_need_time_to_walk(self): g = play(world('front', 'q1'), None, lambda b: b['f']['mv']); b = g.s['big']; m = b['f']['mv'][0]; self.assertGreaterEqual(m[3] - b['t'], 8 * 60 - 60); self.assertEqual(0, m[4])
    def test_where_the_reserves_go_matters_on_every_map_size(self):
        for side in (1000000, 5000000):
            r = {k: [play(world('front', f'r{i}', side), dict(res=k)).s['log'][-1]['acc']['hostA']['ppl'] for i in range(8)] for k in ('weak', 'push', 'keep')}; self.assertEqual(3, len({str(v) for v in r.values()}), side)
    def test_nobody_left_to_send_is_not_offered(self):
        seen = set()
        for i in range(8):
            for r in ('weak', 'keep'):
                g = play(world('front', f't{i}'), dict(res=r), lambda b: b['ask'] == 'turn')
                if g.s['big']: left = g.s['big']['f']['res'][0] > 0; self.assertEqual(left, any(o['k'] == 'send' for o in P.options(g.s))); seen.add(left)
        self.assertEqual({True, False}, seen)
    def test_the_field_you_watch_is_not_counted_twice(self):
        g = play(world('front', 'q1'), None, lambda b: b['sec'][1]['st'] == 'fight'); a = {h: list(g.s['big']['acc'][h]['ppl']) for h in ('hostA', 'hostB')}; g.send('enter', dict(at=g.s['big']['cells'][1], big=1)); self.assertEqual(1, g.s['big']['hot']); n = [sum(z['n'] for z in g.s['on']['gr'] if z['sd'] == d) for d in (0, 1)]; self.assertEqual(n, g.s['big']['sec'][1]['n']); [g.send('run', dict(n=60)) for _ in range(3)]; g.send('leave'); b = g.s['big'] or g.s['log'][-1]
        for h in a: self.assertTrue(all(x >= y for x, y in zip(b['acc'][h]['ppl'][2:], a[h][2:])))
class Water(unittest.TestCase):
    def test_it_rises_downstream_later(self): b = world('flood').s['big']; t = [q['ar'] for q in b['sec']]; self.assertEqual(sorted(t), t); self.assertGreater(t[-1], t[0])
    def test_leaving_the_village_saves_people(self): self.assertEqual(0, sum(sum(a['ppl'][2] for a in play(world('flood', f'k{i}'), dict(cut='leave')).s['log'][-1]['acc'].values()) for i in range(12)))
    def test_sandbags_raise_the_bank_where_people_are(self): g = play(world('flood', 'k1'), dict(send='town'), lambda b: b['t'] > 7200); b = g.s['big']; j = {q['j'] for q in b['gr']}; h = world('flood', 'k1').s['big']; self.assertTrue(all(b['sec'][i]['dk'] > h['sec'][i]['dk'] for i in j)); self.assertTrue(any(b['sec'][i]['dk'] == h['sec'][i]['dk'] for i in range(len(b['sec'])) if i not in j))
class People(unittest.TestCase):
    def test_minors_cannot_lead_or_go_to_sea_or_war(self):
        for k in BIG:
            with self.assertRaises(V.Rejected): world(k, y=15)
        for k in ('voyage', 'front'):
            g = world(k, y=15, al='see')
            with self.assertRaises(V.Rejected) as e: g.send('enter', dict(at=g.s['big']['cells'][0], big=1))
            self.assertEqual('UNDERAGE', str(e.exception))
        g = world('pilgrim', y=9, al='see'); g.send('enter', dict(at=g.s['big']['cells'][0], big=1))
    def test_children_are_only_on_the_pilgrimage(self): self.assertEqual({'pilgrim'}, {k for k in BIG if any(q['k'] == 'kid' for q in world(k).s['big']['gr'])})
    def test_every_word_has_a_text(self):
        import re, pathlib
        t = pathlib.Path(P.__file__).read_text('utf-8'); used = set(re.findall(r"word\((?:s, )?b, '([a-z]+)'", t)) - {'pick', 'auto'}; self.assertEqual(set(), used - set(B['bsay'])); self.assertTrue(all(sum(o[3] == 'c' for o in a['opt']) == 1 for k in BIG for a in B['big'][k]['ask'].values()))
if __name__ == '__main__': unittest.main()

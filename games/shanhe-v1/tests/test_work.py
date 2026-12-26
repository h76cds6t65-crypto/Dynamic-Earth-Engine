"""職業：用目標來分，名字跟著時代換，一個人可以兼好幾種。用法：python3 -m unittest tests.test_work"""
import copy, json, pathlib, unittest
from src import tile_candidate as T, valley_candidate as V
from tests import bots
W, K, J = T.K8, T.K9, T.K8.J; ERAS = ['stone', 'iron', 'song', 'clean', 'now']; PL = bots.PL
D = json.loads((pathlib.Path(__file__).resolve().parent.parent / 'content/work/work.json').read_text('utf-8'))
def G(seed='sh1', era=None, me=None, side=1000000): return T.Realm(dict(seed=seed, side=side, **({'era': era} if era else {}), **({'me': me} if me else {})))
def take(g, k, h=None, p=None, way='norm'): g.send('job', dict(op='take', k=k, p=p or PL[k], h=h or J[k]['hn'], way=way)); return g.s['w']['js'][-1]['i']
def full(jobs, days, sk=300, seed='s', way='norm', hand=None, era='song'):
    s = G(seed, None if era == 'song' else era).s; W.boot(s)
    for k, h in jobs: s['w']['sk'][k] = sk; W.apply(s, dict(op='take', k=k, p=PL[k] if len(jobs) == 1 else 'farm1' if 'farm' in J[k]['so'] else PL[k], h=h, way=way))
    for _ in range(days):
        s['day'] += 1
        if hand is not None:
            for j in s['w']['js']: j['tq'] = hand
        W.day(s)
    return s
def won(jobs, sk=300, n=10, **o): l = [z[4] for i in range(n) for z in full(jobs, 200, sk, f's{i}', **o)['w']['hist']]; return sum(l) * 100 // max(1, len(l))
class Goals(unittest.TestCase):
    def test_every_job_has_its_own_goal(self): self.assertEqual(13, len(J)); self.assertEqual(13, len({j['goal'] for j in J.values()})); self.assertEqual(13, len({j['want'] for j in J.values()}))
    def test_same_goal_other_names(self):
        """同一個目標，五個時代至少三種叫法；工具也跟著換。"""
        for k, j in J.items(): self.assertGreaterEqual(len({v for v in j['n'].values() if v}), 3, k); self.assertGreaterEqual(len({v for v in j['tool'].values() if v}), 3, k)
        a, b = G('n', 'stone').s, G('n', 'now').s; self.assertEqual('打石器的人', W.title(a, 'make', 'farm1')); self.assertEqual('工具機技師', W.title(b, 'make', 'farm1')); self.assertEqual('草藥師', W.title(G().s, 'heal', 'tribe')); self.assertEqual('郎中', W.title(G().s, 'heal', 'farm1'))
    def test_what_an_era_does_not_have(self):
        s = G('e', 'stone').s; self.assertEqual('NOT_YET', W.can(s, 'herd', 'farm1')); self.assertEqual('NOT_YET', W.can(s, 'guard', 'port')); self.assertEqual('NOT_HERE', W.can(G().s, 'book', 'camp'))
    def test_every_job_can_be_done_somewhere_in_every_era(self):
        for e in ERAS:
            s = G('e', e).s; no = [k for k in J if all(W.can(s, k, p) for p in W.PLACES)]; self.assertEqual(['herd'] if e == 'stone' else [], no)
    def test_ports_can_fish(self):
        for i in range(12): self.assertEqual('', W.can(G(f'p{i}').s, 'fish', 'port'))
    def test_ages(self):
        g = G(me=dict(nm='小禾', sx='f', y=13)); self.assertEqual('YOUNG', W.can(g.s, 'grow', 'farm1')); g = G(me=dict(nm='小禾', sx='f', y=17)); self.assertEqual('', W.can(g.s, 'grow', 'farm1')); self.assertEqual('ADULT', W.can(g.s, 'fight', 'farm1'))
        with self.assertRaises(V.Rejected) as e: take(g, 'fight')
        self.assertEqual('ADULT', str(e.exception))
class Many(unittest.TestCase):
    def test_one_person_many_jobs(self):
        g = G(); take(g, 'grow', 5); take(g, 'make', 4, 'farm1'); take(g, 'guard', 3, 'farm1'); self.assertEqual(3, len(g.s['w']['js'])); g.send('day', dict(n=30)); self.assertTrue(all(sum(1 for z in g.s['w']['hist'] if z[2] == k) for k in ('make', 'guard')))
    def test_a_day_has_only_so_many_hours(self):
        g = G(); take(g, 'grow', 8); take(g, 'make', 8, 'farm1')
        with self.assertRaises(V.Rejected) as e: take(g, 'guard', 1, 'farm1')
        self.assertEqual('HOURS', str(e.exception)); pl = W.plan(g.s); self.assertLessEqual(sum(pl['h']), 160)
    def test_same_job_only_once_and_six_at_most(self):
        g = G(); [take(g, k, 2, 'farm1') for k in ('grow', 'make', 'heal', 'build', 'teach', 'book')]
        for k, c in (('grow', 'HAVE'), ('rite', 'TOO_MANY')):
            with self.assertRaises(V.Rejected) as e: take(g, k, 1, 'farm1')
            self.assertEqual(c, str(e.exception))
    def test_too_many_hours_wear_you_out(self): a, b = full([('grow', 5), ('herd', 4)], 60), full([('grow', 8), ('herd', 8)], 60); self.assertLess(a['w']['tired'], b['w']['tired'])
    def test_goals_help_or_hurt_each_other(self):
        s = full([('grow', 5), ('herd', 4)], 1); self.assertEqual([('grow', 'herd', 'good')], [tuple(q[:3]) for q in W.pairs(s['w']['js'])]); s = full([('trade', 5), ('book', 4)], 1); self.assertEqual(['bad'], [q[2] for q in W.pairs(s['w']['js'])])
        a = sum(1 for i in range(12) for z in full([('trade', 6), ('book', 5)], 120, 500, f'd{i}')['w']['log'] if z[1] == 'doubt'); b = sum(1 for i in range(12) for z in full([('trade', 6), ('make', 5)], 120, 500, f'd{i}')['w']['log'] if z[1] == 'doubt'); self.assertGreater(a, 0); self.assertEqual(0, b)
class Work(unittest.TestCase):
    def test_doing_nothing_fails_and_doing_well_wins(self):
        for k in J: lo, hi = won([(k, J[k]['hn'])], 0, hand=5), won([(k, J[k]['hn'])], 0, hand=92); self.assertLess(lo, 40, k); self.assertGreaterEqual(hi, 85, (k, hi))
    def test_skill_grows_and_helps_the_family(self): s = full([('grow', 8)], 100, 0); self.assertGreater(s['w']['sk']['grow'], 150); self.assertGreater(W.skill(s['w'], 'herd'), 0); self.assertEqual(0, W.skill(s['w'], 'book'))
    def test_what_you_promise_scales_with_time(self):
        g = G(); take(g, 'make', 9, 'farm1'); a = W.view(g.s)['js'][0]['st'][1][1]; g = G(); take(g, 'make', 4, 'farm1'); b = W.view(g.s)['js'][0]['st'][1][1]; self.assertLess(b, a)
    def test_a_shift_counts_once_a_day(self):
        g = G(); i = take(g, 'grow'); at = T.cid(*T.L(g.s).place['farm1']['k']); g.send('enter', dict(at=at, job=i)); g.send('hand', {}); n = bots.play(g); self.assertGreater(n, 5); g.send('leave'); j = g.s['w']['js'][0]; self.assertGreaterEqual(j['tq'], 90)
        with self.assertRaises(V.Rejected) as e: g.send('enter', dict(at=at, job=i))
        self.assertEqual('LATER', str(e.exception)); g.send('day'); self.assertEqual(-1, g.s['w']['js'][0]['tq']); g.send('enter', dict(at=at, job=i)); g.send('leave'); self.assertEqual(V.digest(g.s), V.digest(T.Realm.load(g.save()).s))
    def test_leaving_at_once_changes_nothing(self):
        g = G(); i = take(g, 'make', p='farm1'); g.send('enter', dict(at=T.cid(*T.L(g.s).place['farm1']['k']), job=i)); g.send('leave'); self.assertEqual(-1, g.s['w']['js'][0]['tq'])
    def test_every_shift_can_be_finished(self):
        """十三種活、五個時代，機器人都走得完。"""
        for e in ERAS:
            for k in J:
                g = G('sh1', None if e == 'song' else e); p = next((p for p in [PL[k], *W.PLACES] if not W.can(g.s, k, p)), None)
                if not p: continue
                i = take(g, k, 5, p); g.send('enter', dict(at=T.cid(*T.L(g.s).place[p]['k']), job=i)); g.send('hand', {}); bots.play(g); w = g.s['on']['wk']; self.assertEqual(len(w['st']), w['i'], (e, k)); self.assertGreaterEqual(w['sc'] * 100 // w['mx'], 40, (e, k))
    def test_goods_are_never_made_from_nothing(self):
        g = G(); [take(g, k, 5, 'farm1') for k in ('make', 'trade', 'guard')]; g.send('day', dict(n=30)); g.send('day', dict(n=30)); s = g.s; self.assertEqual(s['tot']['goods'] + s['made']['goods'] - s['gone']['goods'], sum(p['goods'] for p in s['pool'].values()))
class Eras(unittest.TestCase):
    def test_big_events_only_where_they_belong(self):
        for e in ERAS: self.assertEqual(e in ('iron', 'song'), bool(G('c', e).s['cue']), e)
    def test_bad_era_is_refused(self):
        for e in ('future', '', 3, None):
            with self.assertRaises(V.Rejected): T.Realm(dict(seed='a', side=1000000, era=e))
    def test_leaving_later_eras_alone_is_fine(self):
        for e in ('stone', 'clean', 'now'): g = G('c', e); g.send('day', dict(n=30)); self.assertEqual([], g.s['cue'])
if __name__ == '__main__': unittest.main()

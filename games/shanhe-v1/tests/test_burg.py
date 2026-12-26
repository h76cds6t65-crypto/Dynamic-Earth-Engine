"""地塊、房子、城牆，還有從哪塊地走進去。python3 -m unittest tests.test_burg"""
import json, pathlib, subprocess, unittest
from src import burg_candidate as G, tile_candidate as T, valley_candidate as V, world_candidate as X, tech_rules_candidate as TT
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = X.load(ROOT / 'page')
W0 = '0' * 16
def bits(*k): return ''.join('1' if z in k else '0' for z in G.WALL)
def sp(k, *w, f=500, own=1, cap=0): return dict(k=k, f=f, own=own, cap=cap, w=bits(*w))
def mesh(c, y=1082): L = T.land(f'at{c}', 1000000, W.geo(c, y), int(c == 176)); return T.lots(L)
M = mesh(176); N = mesh(60)
SONG = ('pali', 'moatw', 'rammed', 'bast', 'barb', 'defend', 'brickw', 'xbow', 'treb', 'gun')
def far(M, P, i, j): a, b = M['plots'][i]['c'], M['plots'][j]['c']; return G.hyp(a[0] - b[0], a[1] - b[1])
class Lots(unittest.TestCase):
    def test_houses_stand_on_their_own_plot(s):
        """每間房子都在自己那塊地裡面，不壓到城牆和大路。"""
        for m in (M, N):
            for k in range(8):
                P = G.plan(m, sp(k, *SONG)); s.assertTrue(P['hs']); R = P['wall'] and P['wall']['t'] and P['wall']['ring']
                for x, y, dx, dy, kd, i in P['hs']:
                    s.assertTrue(G.inside(m['plots'][i]['p'], x, y))
                    if R: s.assertGreater(min(G.seg(x, y, *e) for e in G.sides(R)), 6000)
                    for r in P['roads']: s.assertGreater(G.near(r, x, y, 7400), 7000)
    def test_town_is_packed_and_villages_are_not(s):
        """城鎮是連在一起的一片，每公頃的房子比村莊多得多。"""
        for m in (M, N):
            for k in range(1, 6):
                P = G.plan(m, sp(k, *SONG)); den = lambda st: sum(P['n'][i] for i in range(len(P['st'])) if P['st'][i] in st) * 10000 // max(1, sum(m['plots'][i]['a'] for i in range(len(P['st'])) if P['st'][i] in st)); s.assertGreater(den((1, 2)), 3 * den((3, 4)))
                t = set(P['town']); seen, go = set(), [P['town'][0]]
                while go:
                    i = go.pop()
                    if i in seen: continue
                    seen.add(i); go += [j for j in m['plots'][i]['nb'] if j in t]
                s.assertEqual(seen, t)
                v = [i for i in range(len(P['st'])) if P['st'][i] in (3, 4)]; s.assertGreater(max(far(m, P, i, P['town'][0]) for i in v), 500000)
    def test_wall_grows_with_what_people_know(s):
        """壕溝木柵、夯土、磚包、稜堡，一步一步來；忘了就退回去；沒有國家燒不起整座城的磚。"""
        kd = lambda *a, **k: G.kind(sp(*a, **k)); s.assertEqual([kd(0), kd(0, 'pali'), kd(1, 'pali', 'rammed'), kd(3, 'rammed', 'brickw', 'gun'), kd(4, 'rammed', 'brickw', 'gun', 'starf')], [0, 1, 2, 3, 4])
        s.assertEqual(kd(3, 'rammed', 'brickw'), 2); s.assertEqual(kd(3, 'rammed', 'brickw', cap=1), 3); s.assertEqual(kd(3, 'rammed', 'brickw', 'gun', own=0), 2); s.assertEqual(kd(3, 'rammed'), 2); s.assertEqual(kd(6, 'rammed', 'brickw'), 0)
        P = G.plan(M, sp(5, *SONG)); s.assertEqual(P['wall']['gone'], 1); P = G.plan(M, sp(6, *SONG)); s.assertEqual((P['wall']['t'], P['wall']['road']), (0, 1))
    def test_gate_and_street(s):
        """大路只到城邊，城裡的街從城門通到廣場。"""
        P = G.plan(M, sp(3, *SONG)); g = [q[:2] for q in P['wall']['gates']]; s.assertGreaterEqual(len(g), 3); s.assertEqual([w[2:] for w in P['ways']], [list(q) for q in g])
        for r in P['roads']:
            for i in range(0, len(r) - 3, 2): s.assertFalse(G.inside(P['wall']['ring'], (r[i] + r[i + 2]) // 2, (r[i + 1] + r[i + 3]) // 2))
    def test_history_of_one_town(s):
        """路公渡從頭到尾：城防只看會什麼，順序和歷史一樣。"""
        t = [G.kind(T.spec(W.guard(176, y))) for y in (-3800, -1500, 300, 1082, 1700, 1950, 2026)]; s.assertEqual(t[1:], [2, 2, 3, 4, 3, 0]); s.assertLess(t[0], 2)
class RealSize(unittest.TestCase):
    """城照真實大小：古代小，現代大；村子和街區也站在自己的地上。"""
    def test_ancient_towns_are_small_and_modern_ones_are_not(s):
        z = [G.size(k, 500, 40000, p) for k, p in enumerate((30000, 60000, 200000, 450000, 900000, 2500000, 8000000, 13000000))]; ha = [q['ha'] / 10 for q in z]
        s.assertEqual(ha[0], 0); s.assertEqual(sorted(ha), ha); s.assertLess(ha[1], 15); s.assertLess(ha[2], 50); s.assertLess(ha[3], 120); s.assertLess(ha[4], 300); s.assertGreater(ha[6], 5000); s.assertGreater(ha[6], ha[3] * 50)
        a = G.size(3, 500, 40000, 450000); b = G.size(3, 500, 40000, 450000, 1, 28000000); s.assertGreater(b['ha'], a['ha'] * 3); s.assertLess(b['tp'], 450000); s.assertEqual(G.size(-1, 0, 40000, 9000)['ha'], 0)
    def test_plan_builds_the_size_it_was_told(s):
        for m, top in ((M, 60), (N, 90)):
            for k, ha in ((1, 80), (2, 330), (3, 800), (5, 9000)):
                P = G.plan(m, dict(sp(k, *SONG), ha=ha, nv=20)); s.assertGreaterEqual(P['ha'], ha * 1000 * 9 // 10); s.assertLess(P['ha'], ha * 1000 + 130000)
        P = G.plan(N, dict(sp(1, *SONG), ha=80, nv=8)); s.assertLess(len(P['town']), 7); s.assertFalse(P['bk'])
    def test_old_numbers_do_not_move(s):
        """接在後面的村子和街區不改前面的編號；沒給大小就跟原來一樣，城外那些通通不出現。"""
        n0 = N['n0']; s.assertFalse(any('w' in q for q in N['plots'][:n0])); s.assertTrue(all(q['w'] in (1, 2, 3) for q in N['plots'][n0:])); P = G.plan(N, sp(3, *SONG)); s.assertTrue(all(P['off'][n0:])); s.assertFalse(P['bk'] or P['vil']); s.assertFalse(any(h[5] >= n0 for h in P['hs']))
    def test_villages_and_blocks(s):
        P = G.plan(N, dict(sp(3, *SONG), ha=5200, nv=30)); v = [i for i, _ in P['vil']]; s.assertGreater(len(v), 15); s.assertEqual({1}, {m for i, m in P['vil'] if N['plots'][i]['v'] % 12 == 1}); s.assertTrue(P['bk'])
        c = [N['plots'][i]['c'] for i in v]; s.assertGreaterEqual(min(G.hyp(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(c) for b in c[:i]), 900000)
        act = {(q['g'][0] + x, q['g'][1] + y) for q in (N['plots'][i] for i in P['bk']) for x in range(q['g'][2]) for y in range(q['g'][2])}
        for i, q in enumerate(N['plots'][N['n0']:N['b0']], N['n0']): s.assertFalse(not P['off'][i] and tuple(q['g'][:2]) in act)
        s.assertEqual({(2, 5), (0, 4)}, {(P['st'][i], P['use'][i]) for i in P['bk']}); s.assertTrue(all(bool(G.houses(N, P, i)) <= (P['st'][i] == 2) for i in P['bk']))
        for i in P['bk'][:40]:
            for x, y, *_ in G.houses(N, P, i): s.assertTrue(G.inside(N['plots'][i]['p'], x, y)); s.assertTrue(all(G.seg(x, y, *g[:4]) > g[4] for g in N['rv']))
        for h in P['hs']: s.assertTrue(G.inside(N['plots'][h[5]]['p'], h[0], h[1])); s.assertTrue(all(G.seg(h[0], h[1], *g[:4]) > g[4] for g in N['rv']))
    def test_more_people_more_villages(s):
        f = lambda n: len(G.plan(N, dict(sp(2, *SONG), ha=200, nv=n))['vil']); s.assertEqual([f(0), f(5), f(20)], [0, 5, 20])
    def test_string_is_optional_and_checked(s):
        t = W.guard(60, 1082); s.assertNotIn('ha', T.spec(t)); q = T.spec(t + '|800|24'); s.assertEqual((q['ha'], q['nv']), (800, 24))
        for bad in ('|800', '|800|', '|8000000|3', '|a|3', '|800|24|1'):
            with s.assertRaises(V.Rejected): T.spec(t + bad)
class Walk(unittest.TestCase):
    def test_enter_on_the_plot(s):
        """點哪塊地，人就站在那塊地上；座標不對要拒絕；重播一樣；沒寫就跟原來一樣。"""
        o = dict(seed='at176', side=1000000, geo=W.geo(176, 1082), vl=1, bg=W.guard(176, 1082)); g = T.Realm(o); m = T.lots(T.L(g.s)); P = T.burg(g.s)['P'] if type(T.burg(g.s)) is dict else T.burg(g.s)[1]; i = P['town'][0]; x, y = m['plots'][i]['c'][0] + m['O'][0], m['plots'][i]['c'][1] + m['O'][1]; at = f'r{y // 1000000}c{x // 1000000}'
        for bad in ([1], [1, -1], [1, 1000000], ['a', 1], 5):
            with s.assertRaises(V.Rejected): g.send('enter', dict(at=at, p=bad))
        g.send('enter', dict(at=at, p=[x % 1000000, y % 1000000])); e = g.s['on']['me']; s.assertEqual((e['x'], e['y']), (x % 1000000, y % 1000000)); s.assertEqual(V.digest(T.Realm.load(json.loads(json.dumps(g.save()))).s), V.digest(g.s))
class Tree(unittest.TestCase):
    def test_two_new_lines(s):
        """城與防、兵與陣都在樹上，城防那一串認得的每一樣都查得到。"""
        s.assertEqual(TT.LANES[-2:], ('城與防', '兵與陣')); s.assertTrue(set(G.WALL) <= set(TT.KEYS)); s.assertEqual(sum(TT.NODES[k]['lane'] >= 13 for k in TT.KEYS), 35)
class TwoCores(unittest.TestCase):
    def test_same_plan(s):
        """Python 和網頁各算一次：地塊、房子、城牆都一樣。"""
        p = subprocess.run(['python3', '-m', 'tests.fuzz_burg', '8', '900'], capture_output=True, text=True, cwd=ROOT); s.assertEqual(p.returncode, 0, p.stderr[-500:]); q = subprocess.run(['node', 'tests/check_burg.js'], input=p.stdout, capture_output=True, text=True, cwd=ROOT); s.assertEqual(q.returncode, 0, (q.stdout + q.stderr)[-500:]); s.assertIn('"bad":0', q.stdout)
if __name__ == '__main__': unittest.main()

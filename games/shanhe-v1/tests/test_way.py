"""路怎麼挑：順著平地和山谷走，不翻山、不貼著河、不從房子中間穿過去；舊存檔的地形和路一個點都不動。"""
import hashlib, json, math, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import burg_candidate as G, tile_candidate as T, valley_candidate as V, world_candidate as X
W = X.load(ROOT / 'page')
def climb(L, p, step=62500):
    """沿著一條線，每六十幾公尺看一次：(公里, 一共爬上爬下幾公尺, 費力程度)。費力和找路用的是同一條式子。"""
    pts = []
    for (ax, ay), (bx, by) in zip(p, p[1:]): n = max(1, round(math.hypot(bx - ax, by - ay) / step)); pts += [(ax + (bx - ax) * i // n, ay + (by - ay) * i // n) for i in range(n)]
    pts.append(p[-1]); h = [L.height(*q) for q in pts]; d = [max(1, math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(pts, pts[1:])]; g = [abs(b - a) / e * 1000 for a, b, e in zip(h, h[1:], d)]
    return sum(d) / 1e6, sum(abs(b - a) for a, b in zip(h, h[1:])) / 1e3, sum(e / 1e6 * (1 + min(60, (v / 30) ** 2)) for e, v in zip(d, g))
class Far(unittest.TestCase):
    """大地圖上縣和縣之間的 664 條。"""
    @classmethod
    def setUpClass(cls): cls.w = json.loads((ROOT / 'page/way.json').read_text('utf-8'))['l']; cls.r = W.H['road']
    def test_every_road_ends_where_it_did(s):
        s.assertEqual(len(s.w), len(s.r))
        for a, b in zip(s.w, s.r):
            p, q = a[5], b[2:]
            for i, j in ((0, 0), (1, 1), (-2, -2), (-1, -1)): s.assertLess(abs(p[i] / 4 - q[j]), 2.6)
    def test_gentle(s):
        """一公里平均爬不到八公尺，以前是十二公尺；十條路有九條，最陡的那一段也不到百分之三。"""
        km = sum(a[0] for a in s.w); s.assertLess(sum(a[2] for a in s.w) / km, 8); s.assertLess(sum(a[3] > 60 for a in s.w), 7); s.assertLess(sum(a[3] > 30 for a in s.w), len(s.w) // 10)
    def test_easier_than_before(s):
        """拿每一格有多費力的那張圖，把新的線和以前的線各走一遍。這張圖只看那一格有多陡，不管往哪個方向走，所以差距比實際走的小。"""
        try: from PIL import Image
        except ImportError: s.skipTest('no PIL')
        im = Image.open(ROOT / 'page/hard.webp').convert('L'); w, h = im.size; px = im.load(); new = old = worse = 0
        def cost(p, k):
            t = 0
            for i in range(0, len(p) - 3, 2):
                ax, ay, bx, by = (v / k for v in p[i:i + 4]); n = max(1, int(math.hypot(bx - ax, by - ay) / 1.5)); c = math.cos((.5 - (ay + by) / 2 / 16384) * math.pi); l = math.hypot((bx - ax) * c, by - ay) * 40030 / 32768 / n
                for j in range(n):   # 圖的左上角是東經 66 度、北緯 57 度，一格三公里多
                    u, v = ax + (bx - ax) * (j + .5) / n, ay + (by - ay) * (j + .5) / n; q = px[min(w - 1, max(0, int((u / 32768 * 360 - 246) / 86 * w))), min(h - 1, max(0, int((v / 16384 * 180 - 33) / 69 * h)))]; t += l * (40 if q > 226 else 2 ** (q / 36))
            return t
        for a, b in zip(s.w, s.r): x, y = cost(a[5], 4), cost(b[2:], 1); new += x; old += y; worse += x > y * 1.25
        s.assertLess(new, old * .85); s.assertLess(worse, len(s.w) // 20)
class Near(unittest.TestCase):
    """一縣那一片裡的鄉路和村子的小路。"""
    @classmethod
    def setUpClass(cls): cls.L = {c: T.land(f'at{c}', 1000000, W.geo(c, 1048), int(c == 176), 1) for c in (60, 100, 176, 420)}; cls.M = {c: T.lots(L) for c, L in cls.L.items()}
    def trails(s, c): return [w for w in s.L[c].road if w['a'] in ('port', 'farm1', 'farm2') and not (c == 176 and w['b'] == 'farm1')]
    def test_easier_than_a_straight_line(s):
        for c, L in s.L.items():
            a = [climb(L, w['p']) for w in s.trails(c)]; b = [climb(L, [w['p'][0], w['p'][-1]]) for w in s.trails(c)]
            s.assertLess(sum(q[2] for q in a), sum(q[2] for q in b) * .8, c); s.assertLess(sum(q[1] for q in a) / sum(q[0] for q in a), sum(q[1] for q in b) / sum(q[0] for q in b), c)
    def test_starts_and_ends_at_the_places(s):
        for c, L in s.L.items():
            s.assertEqual({(w['a'], w['b']) for w in s.trails(c)} | {('port', 'farm1')}, {('port', 'farm1'), ('farm1', 'farm2'), ('farm2', 'herd'), ('farm1', 'tribe')})
            for w in s.trails(c): A, B = L.place[w['a']], L.place[w['b']]; s.assertEqual((w['p'][0], w['p'][-1]), ((A['x'], A['y']), (B['x'], B['y'])))
    def test_not_in_the_river(s):
        """過河是橫過去，不是順著水走。"""
        for c, L in s.L.items():
            n = wet = 0
            for w in s.trails(c):
                for (ax, ay), (bx, by) in zip(w['p'], w['p'][1:]):
                    for i in range(4): q = L.river(ax + (bx - ax) * i // 4, ay + (by - ay) * i // 4); n += 1; wet += bool(q and q[0] <= 0)
            s.assertLess(wet, n * .06, c)
    def test_every_village_is_reached(s):
        """每個村子一條小路，尾巴一定碰到大路、聚落或別的村子的路。"""
        for c, M in s.M.items():
            ox, oy = M['O']; L = s.L[c]; net = [[v for x, y in w['p'] for v in (x - ox, y - oy)] for w in L.road]; s.assertEqual(len(M['lanes']), len(M['vs']))
            for (a, _), l in zip(M['vs'], M['lanes']):
                s.assertEqual(l[:2], list(M['plots'][a]['c'])); d = min([G.near(n, l[-2], l[-1], 200000) for n in net] + [G.hyp(p['x'] - ox - l[-2], p['y'] - oy - l[-1]) for p in L.place.values()]); s.assertLess(d, 130000, (c, a)); net.append(l)
    def test_houses_stand_aside(s):
        for c, M in s.M.items():
            P = G.plan(M, dict(T.spec(W.guard(c, 1048)), ha=700, nv=40)); s.assertTrue(P['lanes']); n = 0
            for x, y, *_, i in P['hs']:
                if i < M['n0'] and c == 176: continue
                n += 1; s.assertTrue(all(G.near(l, x, y, 7000) >= 7000 for l in P['lanes']), (c, i))
            s.assertGreater(n, 100)
    def test_old_saves_do_not_move(s):
        """沒有寫 rw 的舊存檔：路、地形、房子和上一版逐字相同。"""
        for c, want in ((60, '6ef6ad914401aea3'), (100, 'dbd2de717fa1c52f'), (176, 'cefc364e798d58a5'), (420, '5a13fd8e039dd4cb')):
            L = T.land(f'at{c}', 1000000, W.geo(c, 1048), int(c == 176)); P = G.plan(T.lots(L), T.spec(W.guard(c, 1048) + '|700|40')); h = [L.height(x * 777777, y * 555555) for x in range(23) for y in range(21)]
            s.assertEqual(want, hashlib.sha256(json.dumps([[w['p'] for w in L.road], h, P['hs'], P['roads']]).encode()).hexdigest()[:16]); s.assertFalse(P['lanes'])
    def test_option(s):
        o = dict(seed='at60', side=1000000, geo=W.geo(60, 1048), rw=1); g = T.Realm(o); s.assertEqual(g.s['rw'], 1); g.send('day', dict(n=3)); s.assertEqual(V.digest(T.Realm.load(json.loads(json.dumps(g.save()))).s), V.digest(g.s))
        for bad in (0, 2, True, '1'):
            with s.assertRaises(V.Rejected): T.Realm(dict(o, rw=bad))
if __name__ == '__main__': unittest.main()

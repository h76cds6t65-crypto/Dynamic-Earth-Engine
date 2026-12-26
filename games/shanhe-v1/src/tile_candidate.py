"""地塊場景的規則：一張分成格子的地圖，點哪一格就走進哪一格。

分成兩層。世界這一層只記四樣東西：日子、各地的人和東西、每塊地留下的痕跡、發生過的事（收據）。
場景這一層（s['on']）在走進去的時候才做出來，大小和那一格完全一樣；離開的時候結成一張收據，場景整個丟掉。
存檔裡只有收據。把收據從頭套一次，就得到現在的世界。JavaScript 版 web/tile_core.js 逐函式對應，兩邊狀態雜湊必須相同。

全部是整數：長度公釐、時間秒。x 往東、y 往南，和地圖同方向。引擎座標是 (x, -y, z)，格子的名字沿用引擎的 r{列}c{欄}。
"""
import copy, functools, hashlib, heapq, json, math, re
from src import burg_candidate as BG, valley_candidate as V
B = json.loads((V.BASE.parent / 'tile' / 'tile.json').read_text('utf-8')); B['VL'] = json.loads((V.BASE.parent / 'tile' / 'valley.json').read_text('utf-8'))
need, clamp, roll = V.need, V.clamp, V.roll
R, C, M32 = B['rows'], B['cols'], 0xffffffff
ITEMS = ('ppl', 'food', 'goods', 'ship', 'cargo')


# ---------- 地形：同一個公式，地圖和場景都用它，所以兩邊一定對得起來 ----------
def h32(x, y, k):
    h = (x * 374761393 + y * 668265263 + k * 2246822519) & M32; h = ((h ^ (h >> 13)) * 1274126177) & M32; return h ^ (h >> 16)
def fade(f): return f * f * (196608 - 2 * f) >> 32
def vn(x, y, c, k):
    """平滑的亂數，0 到 65535。"""
    i, j = x // c, y // c; u, v = fade((x - i * c) * 65536 // c), fade((y - j * c) * 65536 // c); a, b, d, e = h32(i, j, k) >> 16, h32(i + 1, j, k) >> 16, h32(i, j + 1, k) >> 16, h32(i + 1, j + 1, k) >> 16
    p, q = a + ((b - a) * u >> 16), d + ((e - d) * u >> 16); return p + ((q - p) * v >> 16)
def tab(t, x):
    """折線表。"""
    if x <= t[0][0]: return t[0][1]
    for (a, p), (b, q) in zip(t, t[1:]):
        if x < b: return p + (q - p) * (x - a) // (b - a)
    return t[-1][1]
def cid(r, c): return f'r{r}c{c}'
def rc(k):
    need(type(k) is str and k[:1] == 'r' and 'c' in k, 'BAD_ARGS'); a, _, b = k[1:].partition('c'); need(a.isascii() and b.isascii() and a.isdigit() and b.isdigit() and len(a) < 3 and len(b) < 3 and k == cid(int(a), int(b)), 'BAD_ARGS'); r, c = int(a), int(b); need(r < R and c < C, 'OUTSIDE'); return r, c
def spline(t):
    """三次 B 樣條的四個權重，加起來剛好 2^20。"""
    a = 65536 - t; q = 6 << 28; w0, w3 = a * a * a // q, t * t * t // q; w1 = (3 * t * t * t - 393216 * t * t + (1 << 50)) // q; return w0, w1, (1 << 20) - w0 - w1 - w3, w3

STEPS = ((1, 0, 1000), (-1, 0, 1000), (0, 1, 1000), (0, -1, 1000), (1, 1, 1414), (1, -1, 1414), (-1, 1, 1414), (-1, -1, 1414))
TURN = ((819, 614), (284, 984), (-614, 819), (960, 356), (-150, 1013), (700, -747))
def X9(a, b): return math.isqrt(a * a + b * b)
GM, GN, G10 = 9, 15, 18553249  # 地勢小圖幾列幾欄、十角分有多長（公釐）
def geo(t):
    """真實地勢：五個字的餘弦 × 65536、270 個字的高程（page/relief.json）、六個地名。"""
    need(type(t) is str and 286 <= len(t) <= 330 and t[:5].isascii() and t[:5].isdigit() and 16384 <= int(t[:5]) <= 65536 and all(35 <= ord(c) <= 124 for c in t[5:275]), 'BAD_ARGS'); nm = t[275:].split(','); need(len(nm) == 6 and all(1 <= len(n) <= 8 for n in nm), 'BAD_ARGS')
    return int(t[:5]), [[(ord(t[5 + (i * GN + j) * 2]) - 35) * 90 + ord(t[6 + (i * GN + j) * 2]) - 2535 for j in range(GN)] for i in range(GM)], nm
class Land:
    """一個世界的地形、河、路、聚落。只由種子、格子大小和那裡的真實地勢決定，不放進存檔。沒有給地勢，就用自己編的。"""
    def __init__(s, seed, side, g='', vl=0, rw=0):
        """rw=1：路照真的高低找最省力的走法。舊存檔沒有這一項，路還是原來那樣，重播結果不變。"""
        s.rw = rw; s.grid = None
        s.geo = geo(g) if g else None; s.vl = vl; s.flat = 620000 if vl else 240000; s.z0 = 0; s.sea = 1
        s.seed, s.S = seed, side; s.K = int.from_bytes(hashlib.sha256(f'{seed}|land'.encode()).digest()[:4], 'big'); s.ctl = [[s.corner(i, j) for j in range(-1, C + 2)] for i in range(-1, R + 2)]; g and s.datum(); s.segs, s.near = [], {}; s.place, s.pads = {}, {}; s.road = []
        s.mid = {(r, c): s.base(c * side + side // 2, r * side + side // 2) for r in range(R) for c in range(C)}; g and s.spread(); s.rivers(); s.settle(); s.roads(); s.kind = {(r, c): s.sort(r, c) for r in range(R) for c in range(C)}; s.fields(); s.span = P.sites(s)
    def rnd(s, m, *p): return int.from_bytes(hashlib.sha256('|'.join([s.seed, 'land', *map(str, p)]).encode()).digest()[:4], 'big') % m
    def datum(s):
        """這塊地有海，海平面就是 0。沒有海，最低的地方當作 12 公尺，差多少記在 z0，畫面要加回去。"""
        m = min(min(l) for l in s.ctl); s.sea = int(m < -3000); s.z0 = 0 if s.sea else m - 12000; s.ctl = [[h - s.z0 for h in l] for l in s.ctl]
    def spread(s): l = sorted(m for m in s.mid.values() if m > 0) or [0]; s.lo = l[len(l) // 10]; s.rel = max(20000, l[len(l) * 9 // 10] - s.lo)
    def real(s, i, j):
        """真實地勢：雙線性。中心是第 4 列第 7 欄。"""
        k, q, _ = s.geo; u, v = clamp((i - R // 2) * s.S * 65536 // G10 + 4 * 65536, 0, (GM - 1) * 65536), clamp((j - C // 2) * s.S * 65536 // (G10 * k // 65536) + 7 * 65536, 0, (GN - 1) * 65536); a, b = min(GM - 2, u >> 16), min(GN - 2, v >> 16); u -= a << 16; v -= b << 16; p = [(q[a + n][b] * (65536 - v) + q[a + n][b + 1] * v) * 1000 // 65536 for n in (0, 1)]; return (p[0] * (65536 - u) + p[1] * u) // 65536
    def corner(s, i, j):
        """格角的大高低：西邊是山，東邊是海。"""
        if s.geo: return s.real(i, j)
        a, b = vn(j * 1000 + 500, i * 1000 + 500, 4300, s.K + 71), vn(j * 1000 + 500, i * 1000 + 500, 1900, s.K + 72); v = 700 - 1210 * j // C + (a - 32768) * 620 // 65536 + (b - 32768) * 330 // 65536; return tab(B['hgt'], v + (max(0, b - 47000) * 1100 // 18535 if v < -120 else 0))
    def base(s, x, y):
        S = s.S; c, r = clamp(x // S, 0, C - 1), clamp(y // S, 0, R - 1); u, v = spline(clamp((x - c * S) * 65536 // S, 0, 65536)), spline(clamp((y - r * S) * 65536 // S, 0, 65536)); return sum(v[i] * (sum(u[j] * s.ctl[r + i][c + j] for j in range(4)) // 1024) for i in range(4)) // (1 << 30)
    def rough(s, x, y, h):
        A, m, n = tab(B['rgh'], h), clamp((h - 60000) * 65536 // 180000, 0, 65536), 0
        if s.rw and m: x, y = x + ((vn(x, y, 1700000, s.K + 61) - 32768) * 11 * m >> 16), y + ((vn(x, y, 1700000, s.K + 62) - 32768) * 11 * m >> 16)   # 山脊彎來彎去，不是直的
        for i, (c, w) in enumerate(B['oct']):
            if s.rw: a, b = TURN[i % 6]; v = vn((x * a - y * b) >> 10, (x * b + y * a) >> 10, c, s.K + i)   # 每一層轉不同的角度，山才不會排成方格
            else: v = vn(x, y, c, s.K + i)
            if i < 3 and m: v += (65535 - abs(2 * v - 65535) - v) * m >> 16
            n += (v - 32768) * w
        return h + n * A // 32768000
    def cell(s, x, y): return clamp(y // s.S, 0, R - 1), clamp(x // s.S, 0, C - 1)
    def river(s, x, y):
        """離哪一段河最近：(離岸多遠, 半寬, 水面)。岸裡是負的。太遠回傳 None。"""
        best = None
        for i in s.near.get(s.cell(x, y), ()):
            ax, ay, bx, by, w0, w1, l0, l1 = s.segs[i]; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy; t = clamp(((x - ax) * dx + (y - ay) * dy) // max(1, L // 1024), 0, 1024); px, py = ax + dx * t // 1024 - x, ay + dy * t // 1024 - y; w = w0 + (w1 - w0) * t // 1024; d = math.isqrt(px * px + py * py) - w
            if best is None or d < best[0]: best = (d, w, l0 + (l1 - l0) * t // 1024)
        return best
    def height(s, x, y):
        """這一點的高度，公釐，海平面是 0。"""
        h = s.rough(x, y, s.base(x, y)); q = s.river(x, y)
        if q and q[0] < s.flat:
            d, w, l = q
            if d <= 0: h = l - 200 - (600 + w // 8) * (w * w - (d + w) * (d + w)) // (w * w)
            else:
                v = l + 1700 + (h - l - 1700) * fade(d * 65536 // s.flat) // 65536; h = v if d >= 9000 else l - 200 + (v - l + 200) * fade(d * 65536 // 9000) // 65536
        for px, py, pr, pz in s.pads.get(s.cell(x, y), ()):
            dx, dy, o = x - px, y - py, pr * 9 // 5; d2 = dx * dx + dy * dy
            if d2 < o * o and (not q or q[0] > 9000): d = math.isqrt(d2); h = pz if d <= pr else pz + (h - pz) * fade((d - pr) * 65536 // (o - pr)) // 65536
        return h
    def water(s, x, y):
        """水面高度；這裡沒有水就回傳 None。"""
        q = s.river(x, y)
        if q and q[0] <= 0: return q[2]
        return 0 if s.height(x, y) < 0 else None
    def depth(s, x, y): w = s.water(x, y); return 0 if w is None else max(0, w - s.height(x, y))
    # 河、聚落、路
    def flow(s, goal, cost):
        """從 goal 往外找最省力的路：回傳每一格的下一格。"""
        D, nx, q = {g: 0 for g in goal}, {}, [(0, g) for g in goal]; heapq.heapify(q)
        while q:
            d, a = heapq.heappop(q)
            if d > D[a]: continue
            for b in ((a[0] - 1, a[1]), (a[0], a[1] - 1), (a[0], a[1] + 1), (a[0] + 1, a[1])):
                if b not in s.mid: continue
                e = d + cost(b, a)
                if b not in D or e < D[b]: D[b] = e; nx[b] = a; heapq.heappush(q, (e, b))
        return nx
    def bend(s, P, tag):
        """把格子中心連成彎彎的線。"""
        S, out = s.S, []; J = [(c * S + S // 2 + (s.rnd(1000, tag, r, c, 'x') - 500) * S // 2200, r * S + S // 2 + (s.rnd(1000, tag, r, c, 'y') - 500) * S // 2200) for r, c in P]
        for i, (x, y) in enumerate(J):
            a = J[i - 1] if i else (x, y); b = J[i + 1] if i + 1 < len(J) else (x, y); ax, ay, bx, by = (a[0] + x) // 2, (a[1] + y) // 2, (b[0] + x) // 2, (b[1] + y) // 2
            for k in range(10):
                u = 10 - k; mx, my = (ax * u * u + 2 * x * u * k + bx * k * k) // 100, (ay * u * u + 2 * y * u * k + by * k * k) // 100; w = S // 9; out.append((mx + (vn(mx, my, S // 2, s.K + 91) - 32768) * w // 32768, my + (vn(mx, my, S // 2, s.K + 92) - 32768) * w // 32768))
        x, y = J[-1]; out.append((x, y)); return out
    def vz(s, l):
        """示範河谷在這張地形的正中央：地圖上的座標換成公釐。"""
        v = B['VL']; h = v['q'] // 2; ox, oy = C * s.S // 2, R * s.S // 2; return [(ox + (l[i] - h) * v['w'] // v['q'], oy + (l[i + 1] - h) * v['w'] // v['q']) for i in range(0, len(l), 2)]
    def box(s): w = B['VL']['w'] // 2; ox, oy = C * s.S // 2, R * s.S // 2; (a, b), (c, d) = s.cell(ox - w, oy - w), s.cell(ox + w, oy + w); return [k for k in s.mid if a <= k[0] <= c and b <= k[1] <= d]
    def own_river(s, sea, hi):
        """示範河谷那一縣：中間一段照地圖上的漢水走，上游接到高處，下游流到低處。"""
        v = s.vz(B['VL']['river']); bx = set(s.box()); a, z = s.cell(*v[0]), s.cell(*v[-1]); far = lambda p, q: max(abs(p[0] - q[0]), abs(p[1] - q[1])); sg = lambda n: (n > 0) - (n < 0)
        def walk(P, nx):
            while P[-1] in nx: P.append(nx[P[-1]])
            return P
        dn = walk([z], s.flow(sea, lambda b, c: 40 + (5000 if b in bx else 0) + s.rnd(110, 'fl', *b) + max(0, s.mid[c] - s.mid[b]) * 400 // s.rel)); ds = set(dn); src = next((k for k in hi if k not in bx and k not in ds and 2 < far(k, a) < 8), None); up = walk([src], s.flow([a], lambda b, c: 40 + (5000 if b in bx or b in ds else 0) + s.rnd(110, 'fl', *b))) if src else [a]
        P = list(up)
        for p in v:
            k = s.cell(*p)
            while P[-1] != k: e = P[-1]; P.append((e[0] + sg(k[0] - e[0]), e[1]) if e[0] != k[0] else (e[0], e[1] + sg(k[1] - e[1])))
        P += dn[1:]; s.course = [P]; A = s.bend(up, 'riv') if len(up) > 1 else []; Z = s.bend(dn, 'riv') if len(dn) > 1 else []; L = A[:max(0, len(A) - 8)] + v + Z[8:]; n = max(1, len(A) - 8); W = B['VL']['rw']; lv = 10 ** 9; Q = []
        for i, (x, y) in enumerate(L): lv = max(0, min(lv - 4, s.base(x, y) - 2600)); Q.append((x, y, min(W, 2600 + (W - 2600) * i // n), lv))
        return Q
    def bed(s, Q):
        for a, b in zip(Q, Q[1:]):
            i = len(s.segs); s.segs.append((a[0], a[1], b[0], b[1], a[2], b[2], a[3], b[3])); g = s.flat + 20000 + a[2]
            for r in range(max(0, (min(a[1], b[1]) - g) // s.S), min(R - 1, (max(a[1], b[1]) + g) // s.S) + 1):
                for c in range(max(0, (min(a[0], b[0]) - g) // s.S), min(C - 1, (max(a[0], b[0]) + g) // s.S) + 1): s.near.setdefault((r, c), []).append(i)
    def rivers(s):
        sea = [k for k in sorted(s.mid) if s.mid[k] < -3000]
        if not s.geo: nx = s.flow(sea, lambda b, a: 40 + (90 if b[0] in (0, R - 1) else 0) + s.rnd(110, 'fl', *b) + max(0, s.mid[b]) // 4000 + max(0, s.mid[a] - s.mid[b]) // 300); hi = sorted((k for k in s.mid if k[1] < C * 3 // 5 and 0 < k[0] < R - 1 and s.mid[k] > 30000), key=lambda k: (-s.mid[k], k))
        else:  # 沒有海就從最低的邊流出去
            sea = sea or [min((k for k in s.mid if k[0] in (0, R - 1) or k[1] in (0, C - 1)), key=lambda k: (s.mid[k], k))]; nx = s.flow(sea, lambda b, a: 40 + (90 if b[0] in (0, R - 1) else 0) + s.rnd(110, 'fl', *b) + max(0, s.mid[b] - s.lo) * 200 // s.rel + max(0, s.mid[a] - s.mid[b]) * 400 // s.rel); hi = sorted((k for k in s.mid if 0 < k[0] < R - 1 and 0 < k[1] < C - 1 and s.mid[k] > s.lo + s.rel // 4), key=lambda k: (-s.mid[k], k))
        if s.vl: s.bed(s.own_river(sea, hi)); return
        src = []
        for k in hi:
            if all(abs(k[0] - q[0]) + abs(k[1] - q[1]) > 6 for q in src): src.append(k)
            if len(src) == 2: break
        used = set(); s.course = []
        for n, k in enumerate(src):
            P = [k]
            while P[-1] in nx and P[-1] not in used: P.append(nx[P[-1]])
            used |= set(P); s.course.append(P); L = s.bend(P, 'riv'); lv = 10 ** 9; Q = []
            for i, (x, y) in enumerate(L): lv = max(0, min(lv - 4, s.base(x, y) - 2600)); Q.append((x, y, min(17000, 2600 + i * 175), lv))
            for a, b in zip(Q, Q[1:]):
                i = len(s.segs); s.segs.append((a[0], a[1], b[0], b[1], a[2], b[2], a[3], b[3])); g = 260000 + a[2]
                for r in range(max(0, (min(a[1], b[1]) - g) // s.S), min(R - 1, (max(a[1], b[1]) + g) // s.S) + 1):
                    for c in range(max(0, (min(a[0], b[0]) - g) // s.S), min(C - 1, (max(a[0], b[0]) + g) // s.S) + 1): s.near.setdefault((r, c), []).append(i)
    def pad(s, x, y, r, z):
        o = r * 9 // 5
        for i in range(max(0, (y - o) // s.S), min(R - 1, (y + o) // s.S) + 1):
            for j in range(max(0, (x - o) // s.S), min(C - 1, (x + o) // s.S) + 1): s.pads.setdefault((i, j), []).append((x, y, r, z))
    def spot(s, r, c, lo, hi, wet):
        """格子裡最平的地方。wet：離水多遠以內最好（0 表示不管）。"""
        S, best = s.S, None
        for i in range(2, 7):
            for j in range(2, 7):
                x, y = c * S + j * S // 8, r * S + i * S // 8; h = s.height(x, y); q = s.river(x, y)
                if h < lo or h > hi or q and q[0] < min(70000, S // 9): continue
                e = S // 12; v = sum(abs(s.height(x + a, y + b) - h) for a, b in ((e, 0), (-e, 0), (0, e), (0, -e))) // 40 + (abs(q[0] - wet) // 60 if q and wet else 2500 if wet else 0) + s.rnd(300, 'spot', r, c, i, j)
                if best is None or v < best[0]: best = (v, x, y, h)
        return best
    def settle(s):
        S, took = s.S, []; T = B['place']; wet = {k for P in s.course for k in P}
        def share(r, c): return sum(s.base(c * S + (2 * j + 1) * S // 6, r * S + (2 * i + 1) * S // 6) > 1500 for i in range(3) for j in range(3))
        def free(k, d): return all(max(abs(k[0] - q[0]), abs(k[1] - q[1])) >= d for q in took)
        want = dict(port=lambda k, m: abs(share(*k) - 6) * 60 + (0 if k in wet else 40) + (0 if 1 < k[0] < R - 2 else 200), farm1=lambda k, m: abs(m - 12000) // 160 + (0 if k in wet else 260), farm2=lambda k, m: abs(m - 20000) // 200 + (0 if k in wet else 160), tribe=lambda k, m: abs(m - 120000) // 500, herd=lambda k, m: abs(m - 30000) // 260 + k[0] * 30 + (200 if k in wet else 0), camp=lambda k, m: abs(m - 9000) // 200 + (R - k[0]) * 24)
        if s.geo:  # 高低照這塊地自己的範圍來分；田莊靠近正中央，那裡就是地圖上的主聚落
            t = lambda m, f: abs(m - s.lo - s.rel * f // 100) * 100 // s.rel; far = lambda k: max(abs(k[0] - R // 2), abs(k[1] - C // 2))
            want = dict(port=lambda k, m: t(m, 4) * 2 + (0 if k in wet else 160) + far(k) * 45 + (0 if 1 < k[0] < R - 2 else 200), farm1=lambda k, m: t(m, 5) * 2 + (0 if k in wet else 130) + far(k) * 25, farm2=lambda k, m: t(m, 12) * 2 + (0 if k in wet else 80), tribe=lambda k, m: t(m, 75) * 2, herd=lambda k, m: t(m, 35) * 2 + (100 if k in wet else 0), camp=lambda k, m: t(m, 15) * 2)
        if s.vl:
            for n, v in (('port', B['VL']['va']), ('farm1', B['VL']['vb'])): q = T[n]; (x, y), = s.vz(v); z = max(s.height(x, y), 2400); s.place[n] = dict(k=s.cell(x, y), x=x, y=y, z=z, r=200000 if n == 'port' else q['r'], so=q['so'], cls=q['cls'], name=s.geo[2][len(took)]); took.append(s.place[n]['k'])
            for p in list(s.place.values()): s.pad(p['x'], p['y'], p['r'], p['z'])
        bx = set(s.box()) if s.vl else set()
        for n in ('port', 'farm1', 'farm2', 'tribe', 'herd', 'camp'):
            if n in s.place: continue
            q = T[n]; rk = sorted((want[n](k, m) + (0 if s.geo else max(0, k[1] - 11) * 300) + s.rnd(60, 'want', n, *k), k) for k, m in s.mid.items() if share(*k) >= (4 if n == 'port' else 9) and 0 < k[0] < R - 1 and 0 < k[1] < C - 1)
            for lo, d in ((2200, 2), (2200, 1), (800, 1)):
                got = next(((k, b) for _, k in rk if free(k, d) and k not in bx for b in [s.spot(*k, lo, 10 ** 7 if s.geo else 400000, 150000 if n in ('farm1', 'farm2') else 260000 if n == 'port' and s.geo else 0)] if b), None)
                if got: break
            need(bool(got), 'BAD_ARGS'); k, b = got; took.append(k); z = max(b[3], 2400); s.place[n] = dict(k=k, x=b[1], y=b[2], z=z, r=240000 if n == 'port' and s.geo else min(q['r'], S // 6), so=q['so'], cls=q['cls'], name=s.geo[2][len(took) - 1] if s.geo else q['names'][s.rnd(len(q['names']), 'name', n)]); s.pad(b[1], b[2], s.place[n]['r'], z)
    # ---------- 找路：一公里的格子切成十六份，每六十幾公尺看一次坡 ----------
    def survey(s):
        """每一點的高低，還有是不是在河邊（不是 0 就是，數字越大河越寬）。"""
        if s.grid: return s.grid
        g, nx, ny = s.S // 16, C * 16 + 1, R * 16 + 1; H, W = [], []
        for j in range(ny):
            for i in range(nx): x, y = min(i * g, C * s.S - 1), min(j * g, R * s.S - 1); q = s.river(x, y); H.append(s.height(x, y)); W.append(1 + max(0, q[1]) // 5000 if q and q[0] <= g * 71 // 100 else 0)
        s.grid = (g, nx, ny, H, W); return s.grid
    def node(s, x, y): g, nx, ny, _, _ = s.survey(); return clamp((y + g // 2) // g, 0, ny - 1) * nx + clamp((x + g // 2) // g, 0, nx - 1)
    def spotof(s, k): g, nx, *_ = s.survey(); return min(k % nx * g, C * s.S - 1), min(k // nx * g, R * s.S - 1)
    def seek(s, src, goal, old):
        """從 src 往外找最省力的走法，回傳每一點的上一點。
        坡度百分之三，力氣加倍；百分之六，五倍；百分之十五，二十六倍；所以寧可繞，不翻山。過河要找地方架橋，算多走一公里多平地；過了就離開河邊，不貼著水走。old 是已經有路的點，走在上面省四成，路就會自己併在一起。"""
        g, nx, ny, H, W = s.survey(); n = nx * ny; D, P = [1 << 60] * n, [-1] * n; q = [(0, k) for k in sorted(set(src))]
        for _, k in q: D[k] = 0
        while q:
            d, a = heapq.heappop(q)
            if d > D[a]: continue
            if a == goal: break
            x, y, h = a % nx, a // nx, H[a]
            for dx, dy, l in STEPS:
                X, Y = x + dx, y + dy
                if not (0 <= X < nx and 0 <= Y < ny): continue
                b = Y * nx + X; t = H[b]; v = abs(t - h) * 1000000 // (g * l); F = 40000 if t < 0 else 1000 + min(60000, v * v * 1000 // 900)
                if old[a] and old[b]: F = F * 6 // 10
                elif W[a] and W[b]: F += 6000
                e = d + l * F // 1000 + (20000 + W[b] * 1400 if W[b] and not W[a] else 0)
                if e < D[b]: D[b] = e; P[b] = a; heapq.heappush(q, (e, b))
        return P
    def ease(s, L):
        """把一格一格的折線磨圓。頭尾不動。"""
        for _ in range(2): L = [L[0]] + [((a[0] + 2 * b[0] + c[0]) // 4, (a[1] + 2 * b[1] + c[1]) // 4) for a, b, c in zip(L, L[1:], L[2:])] + [L[-1]] if len(L) > 2 else L
        return L
    def marks(s, L):
        """一條線踩過哪些點。"""
        g = s.survey()[0]; o = []
        for (ax, ay), (bx, by) in zip(L, L[1:]): n = max(1, X9(bx - ax, by - ay) * 2 // g); o += [s.node(ax + (bx - ax) * i // n, ay + (by - ay) * i // n) for i in range(n + 1)]
        return o
    def trails(s):
        """聚落之間的路。"""
        g, nx, ny, _, _ = s.survey(); old = [0] * (nx * ny)
        for w in s.road:
            for k in s.marks(w['p']): old[k] = 1
        for a, b in (('port', 'farm1'), ('farm1', 'farm2'), ('farm2', 'herd'), ('farm1', 'tribe')):
            if s.vl and b == 'farm1': continue
            A, Z = s.place[a], s.place[b]; k = s.node(A['x'], A['y']); P = s.seek([s.node(Z['x'], Z['y'])], k, old); L = []
            while k >= 0: old[k] = 1; L.append(s.spotof(k)); k = P[k]
            s.road.append(dict(a=a, b=b, p=s.ease([(A['x'], A['y'])] + L[1:-1] + [(Z['x'], Z['y'])])))
        s.old = old
    def lanes(s, V):
        """每個村子一條小路，接到最近最好走的大路或別的村子的路。V 是村子的位置，照出現的先後。"""
        src = sorted({k for w in s.road for k in s.marks(w['p'])} | {s.node(p['x'], p['y']) for p in s.place.values()}); P = s.seek(src, -1, s.old); done = set(src); pt = [p for w in s.road for p in w['p']]; g = s.survey()[0]; o = []
        for x, y in V:
            k = s.node(x, y); L = [(x, y)]
            while k >= 0 and k not in done: done.add(k); L.append(s.spotof(k)); k = P[k]
            if k >= 0:
                e = s.spotof(k); z = min(((X9(p[0] - e[0], p[1] - e[1]), i) for i, p in enumerate(pt)), default=(g * 9, 0)); L.append(pt[z[1]] if z[0] < g * 2 else e)
            L = s.ease(L[:1] + L[2:] if len(L) > 3 else L); pt += L; o.append(L)
        return o
    def roads(s):
        if s.vl: A, Z = s.place['port'], s.place['farm1']; l = [s.vz(r) for r in B['VL']['roads']]; s.road += [dict(a='port', b='farm1', p=[(A['x'], A['y'])] + l[1][1:-1] + [(Z['x'], Z['y'])]), dict(a='along', b='along', p=l[0]), dict(a='over', b='over', p=l[2])]
        if s.rw: s.trails(); return
        cost = lambda b, a: 30 + abs(s.mid[b] - s.mid[a]) // 900 + (4000 if s.mid[a] < 500 or s.mid[b] < 500 else 0)
        for a, b in (('port', 'farm1'), ('farm1', 'farm2'), ('farm2', 'herd'), ('farm1', 'tribe')):
            if s.vl and b == 'farm1': continue
            A, Z = s.place[a], s.place[b]; nx = s.flow([Z['k']], cost); P = [A['k']]
            while P[-1] != Z['k']: P.append(nx[P[-1]])
            L = s.bend(P, 'road'); m = len(L); L = [(A['x'], A['y'])] + L[5:max(6, m - 6)] + [(Z['x'], Z['y'])]; s.road.append(dict(a=a, b=b, p=L))
    def sort(s, r, c):
        """這一格是什麼地方。"""
        S = s.S; H = [s.height(c * S + (2 * j + 1) * S // 10, r * S + (2 * i + 1) * S // 10) for i in range(5) for j in range(5)]; wet = sum(h < 0 for h in H); m = sum(H) // 25
        if s.geo and wet < 3: return dict(t='mount' if max(H) - min(H) > S // 6 or m - s.lo > 900000 else 'hill' if max(H) - min(H) > max(24000, S * 24 // 1000) else 'plain', lo=min(H), hi=max(H), m=m)
        q = 'ocean' if wet == 25 and m < -30000 else 'sea' if wet >= 23 else 'coast' if wet >= 3 else 'mount' if m > 190000 else 'hill' if max(H) - min(H) > 24000 or m > 60000 else 'plain'; return dict(t=q, lo=min(H), hi=max(H), m=m)
    def fields(s):
        """祭壇、戰場和航道放在哪一格。"""
        P, home = s.place, {tuple(p['k']) for p in s.place.values()}; rd = {(y // s.S, x // s.S) for w in s.road for x, y in w['p']}; f = P['farm1']['k']; dist = lambda k, q: max(abs(k[0] - q[0]), abs(k[1] - q[1])); s.site = {}
        l = sorted((abs(s.kind[k]['m'] - s.mid[f] - 26000) // 400 + dist(k, f) * 70 + s.rnd(20, 'alt', *k), k) for k in s.mid if k not in home and 1 <= dist(k, f) <= 3 and s.kind[k]['lo'] > 500 and s.kind[k]['t'] in ('plain', 'hill')); k = next((k for _, k in l if s.spot(*k, 1500, 500000, 0)), f); b = s.spot(*k, 1500, 500000, 0) if k != f else None
        x, y, z = (b[1], b[2], b[3] + 2600) if b else (P['farm1']['x'] + P['farm1']['r'] * 2, P['farm1']['y'], P['farm1']['z'] + 2600); s.site['altar'] = dict(k=k, x=x, y=y, z=z, r=26000); s.pad(x, y, 26000, z)
        l = sorted((s.kind[k]['hi'] - s.kind[k]['lo'] + (30000 if s.near.get(k) else 0) + (9000 if k in rd else 0) + s.rnd(2500, 'war', *k), k) for k in s.mid if k not in home and k != s.site['altar']['k'] and s.kind[k]['lo'] > 1000 and s.kind[k]['t'] in ('plain', 'hill')); s.site['war'] = [dict(k=k, x=k[1] * s.S + s.S // 2, y=k[0] * s.S + s.S // 2) for _, k in l[:4]]
        o = P['port']['k']; l = sorted((abs(dist(k, o) - 4) * 40 + (0 if s.kind[k]['t'] == 'ocean' else 90) + s.rnd(60, 'lane', *k), k) for k in s.mid if s.kind[k]['t'] in ('ocean', 'sea') and s.kind[k]['hi'] < -4000); s.site['lane'] = [dict(k=k, x=k[1] * s.S + s.S // 2, y=k[0] * s.S + s.S // 2) for _, k in l[:4]]
    # 一格的資料
    def name(s, r, c):
        for p in s.place.values():
            if p['k'] == (r, c): return p['name']
        a, b = B['wild']; l = b[s.kind[r, c]['t']]; return a[(r * 7 + c * 3 + s.rnd(5, 'nm', r, c)) % len(a)] + l[s.rnd(len(l), 'nn', r, c)]
    def spots(s, r, c):
        """每一格有三個值得走過去看的地方。"""
        t = s.kind[r, c]['t']; pool = dict(ocean=('fog', 'birds', 'drift'), sea=('birds', 'drift', 'fog'), coast=('shell', 'pool', 'nest', 'stone'), plain=('tree', 'kiln', 'nest', 'stone', 'path'), hill=('tree', 'stone', 'spring', 'path', 'kiln'), mount=('spring', 'stone', 'tree', 'path'))[t]; S, o, sea = s.S, [], t in ('ocean', 'sea'); k0 = s.rnd(len(pool), 'poi', r, c)
        for i in range(3):
            for j in range(12):
                x, y = S // 8 + s.rnd(S * 3 // 4, 'px', r, c, i, j), S // 8 + s.rnd(S * 3 // 4, 'py', r, c, i, j); X, Y = c * S + x, r * S + y
                if (s.water(X, Y) is not None) == sea and (sea or s.height(X, Y) > 400) and all(math.isqrt((x - q[1]) ** 2 + (y - q[2]) ** 2) > S // 6 for q in o): o.append([pool[(k0 + i) % len(pool)], x, y]); break
        return o
@functools.lru_cache(maxsize=6)
def land(seed, side, g='', vl=0, rw=0): return Land(seed, side, g, vl, rw)
def lots(T):
    """地塊：示範河谷用地圖原本畫好的，別的縣照地形鋪出來。O 是原點在整張地形的哪裡。"""
    if not T.geo: return None
    if not hasattr(T, 'lot_'):
        T.lot_ = BG.valley(B['VL']) if T.vl else BG.mesh(T)
        if T.vl: T.lot_['O'] = [C * T.S // 2, R * T.S // 2]
        BG.wide(T.lot_, T)
    return T.lot_
def spec(t):
    """城防和面貌的那一串：面貌|過了千分之幾|有沒有國家|是不是都城|十六樣東西會不會，後面可以再接 |城有多大（十分之一公頃）|城外幾個村子。"""
    m = re.fullmatch(r'(-1|[0-7])\|([0-9]{1,4})\|([01])\|([01])\|([01]{16})(?:\|([0-9]{1,6})\|([0-9]{1,2}))?', t, re.A) if type(t) is str else None; need(m and int(m[2]) <= 1000, 'BAD_ARGS'); return dict(k=int(m[1]), f=int(m[2]), own=int(m[3]), cap=int(m[4]), w=m[5], **({} if m[6] is None else dict(ha=int(m[6]), nv=min(46, int(m[7])))))
def burg(s):
    """現在的地塊、房子和城牆；沒有從地圖來就是 None。"""
    if not s.get('bg') or not s.get('geo'): return None
    T = L(s); M = lots(T); return dict(M=M, P=BG.plan(M, spec(s['bg'])))
def L(s): return land(s['seed'], s['side'], s.get('geo', ''), s.get('vl', 0), s.get('rw', 0))
def tile(s, k):
    """給畫面用：這一格的名字、種類、大小、高低、誰住在這裡、這裡能辦什麼。"""
    r, c = rc(k); T = L(s); q = T.kind[r, c]; pl = next((n for n, p in T.place.items() if p['k'] == (r, c)), ''); return dict(id=k, name=T.name(r, c), t=q['t'], side=s['side'], x0=c * s['side'], y0=r * s['side'], lo=q['lo'], hi=q['hi'], place=pl, river=int(any((r, c) in P for P in T.course)), **({'z0': T.z0} if T.geo else {}))
def frame(s, k):
    """場景和引擎座標怎麼換算。"""
    r, c = rc(k); return dict(cell=k, side_mm=s['side'], origin_mm=[c * s['side'], r * s['side']], unit='mm', axes='x=column,y=row(down),z=up; engine=(x,-y,z)', topology='tile-v1')
def to_engine(f, x, y, z): return [f['origin_mm'][0] + x, -(f['origin_mm'][1] + y), z]
def from_engine(f, p): return p[0] - f['origin_mm'][0], -p[1] - f['origin_mm'][1], p[2]


# ---------- 世界 ----------
def zero(): return dict(ppl=0, food=0, goods=0, ship=0, cargo=0, hurt=0, dead=0, miss=0, lost=0, mood=50)
def genesis(o):
    need(type(o) is dict and type(o.get('seed')) is str and 1 <= len(o['seed']) <= 40 and o.get('side') in B['sides'], 'BAD_ARGS'); me = {**B['me'], **(o.get('me') or {})}; need(set(me) <= {'nm', 'sx', 'y', 'dna', 'so', 'cls', 'key'} and type(me['nm']) is str and 1 <= len(me['nm']) <= 12 and me['sx'] in ('f', 'm') and type(me['y']) is int and 4 <= me['y'] <= 110 and all(type(me.get(k, '')) is str and len(me.get(k, '')) <= 400 for k in ('dna', 'so', 'cls', 'key')), 'BAD_ARGS')
    s = dict(schema=1, seed=o['seed'], side=o['side'], day=0, sec=0, me=dict(me, st=40, name=20, tie=0, went=0), pool={}, tot=dict.fromkeys(ITEMS, 0), gone=dict.fromkeys(ITEMS, 0), made=dict.fromkeys(ITEMS, 0), mk={}, kn={}, cue=[], cn=1, ck={}, en=1, log=[], on={}, big={})
    if 'era' in o: need(o['era'] in K8.ERAS, 'BAD_ARGS'); s['era'] = o['era']
    if 'geo' in o: geo(o['geo']); s['geo'] = o['geo']
    if 'vl' in o: need(type(o['vl']) is int and o['vl'] == 1 and s.get('geo') and B.get('VL'), 'BAD_ARGS'); s['vl'] = 1
    if 'rw' in o: need(type(o['rw']) is int and o['rw'] == 1, 'BAD_ARGS'); s['rw'] = 1
    if 'bg' in o: spec(o['bg']); s['bg'] = o['bg']
    T = L(s)
    for n, q in B['place'].items(): s['pool'][n] = dict(zero(), ppl=q['ppl'], food=q['food'], goods=q['goods'])
    for n, q in B['host'].items(): s['pool'][n] = dict(zero(), ppl=q['ppl'], food=q['food'], goods=q['goods'])
    F = B['fleet']; s['pool']['fleet'].update(ppl=F['ship'] * F['crew'], ship=F['ship'], cargo=F['ship'] * F['cargo'], food=9000)
    for i in ITEMS: s['tot'][i] = sum(p[i] for p in s['pool'].values())
    if K8.era(s) not in ('iron', 'song'): return s  # 別的時代，這些大事不是這個樣子，先不辦
    for k in ('feast', 'rite', 'fleet', 'battle'): cue(s, k, 0)
    for i, k in enumerate(('voyage', 'front', 'pilgrim', 'flood')):
        if k in T.span: cue(s, k, i)
    return s
def cue(s, k, wait):
    """下一件大事：什麼時候、在哪一格、誰去。"""
    T, n = L(s), s['cn']; s['cn'] += 1; d = s['day'] + wait; j = s['ck'].get(k, 0); s['ck'][k] = j + 1
    if k in B['big']:
        if k == 'voyage' and wait: refit(s)
        at = T.span[k][j % len(T.span[k])] if k == 'front' else T.span[k][0]; s['cue'].append(dict(i=n, k=k, at=cid(*at), x=s['side'] // 2, y=s['side'] // 2, a=dict(voyage='fleet', front='hostA', pilgrim='farm2', flood='farm1')[k], b='hostB' if k == 'front' else '', d0=d, d1=d + dict(voyage=6, front=7, pilgrim=8, flood=2)[k] + roll(s, 3, 'cue', n))); return
    if k == 'feast': a = ('farm1', 'port', 'tribe', 'farm2', 'herd')[j % 5]; p = T.place[a]; at, b = p['k'], ''; x, y = p['x'], p['y']
    elif k == 'rite': a, b = ('farm1', 'farm2')[j % 2], ''; p = T.site['altar']; at, x, y = p['k'], p['x'], p['y']
    else:
        if k == 'fleet' and wait: refit(s)
        l = T.site['lane' if k == 'fleet' else 'war']
        if not l: return  # 沒有海就沒有船隊，沒有平地就打不起來
        p = l[j % len(l)]; at, x, y = p['k'], p['x'], p['y']; a, b = ('fleet', '') if k == 'fleet' else ('hostA', 'hostB')
    s['cue'].append(dict(i=n, k=k, at=cid(*at), x=x - at[1] * s['side'], y=y - at[0] * s['side'], a=a, b=b, d0=d, d1=d + (3, 5, 8, 6)[('feast', 'rite', 'fleet', 'battle').index(k)] + roll(s, 3, 'cue', n)))
def refit(s):
    """船少了，港口出錢、出人再造。新造的東西記在 made，帳才對得上。"""
    p, f, F = s['pool']['port'], s['pool']['fleet'], B['fleet']
    while f['ship'] < F['ship'] and p['goods'] >= 40 and p['ppl'] >= 400: p['goods'] -= 40; s['gone']['goods'] += 40; p['ppl'] -= F['crew']; f['ppl'] += F['crew']; f['ship'] += 1; f['cargo'] += F['cargo']; s['made']['ship'] += 1; s['made']['cargo'] += F['cargo']
def audit(s):
    """人和東西一個都不能少：各地現有的，加上走掉的、用掉的，要等於一開始的。"""
    t = {i: sum(p[i] for p in s['pool'].values()) + s['on'].get('out', {}).get(i, 0) + s['big'].get('out', {}).get(i, 0) for i in ITEMS}; return {i: t[i] + s['gone'][i] - s['made'][i] - s['tot'][i] for i in ITEMS}


# ---------- 場景：走進去的時候才做 ----------
def G(x, k, p, n, px, py, f, w, v=1300, hx=0, hy=1000, **o):
    """一隊人（或一艘船）。畫面裡的每個人都由這一筆推出來，規則只算整隊。f 是排法，w 是寬度或半徑。"""
    g = dict(k=k, p=p, n=n, n0=n, x=px, y=py, tx=px, ty=py, v=v, hx=hx, hy=hy, f=f, w=w, st='idle', mo=70, **o); x['gr'].append(g); return len(x['gr']) - 1
def tell(x, c, *a):
    if len(x['say']) < 60: x['say'].append([x['t'], c, *a])
def rr(x, m, *p): return roll(x, m, *p)
def enter(s, a):
    need('p' not in a or type(a['p']) is list and len(a['p']) == 2 and all(type(v) is int and 0 <= v < s['side'] for v in a['p']), 'BAD_ARGS')
    need(not s['on'], 'BUSY'); k = a.get('at'); r, c = rc(k); q = None
    if a.get('cue'): need(type(a['cue']) is int, 'BAD_ARGS'); q = next((z for z in s['cue'] if z['i'] == a['cue']), None); need(q and q['d0'] <= s['day'] <= q['d1'], 'NO_CUE'); need(q['at'] == k and q['k'] not in B['big'], 'BAD_ARGS')
    K = B['kind'][q['k'] if q else 'look']; al = a.get('as', 'see'); need(al in ('see', 'lead'), 'BAD_ARGS'); need(not (K.get('adult') and s['me']['y'] < 18) and not (al == 'lead' and s['me']['y'] < 18), 'UNDERAGE'); need(al == 'see' or K.get('lead'), 'NO_AUTHORITY')
    need('job' not in a or q is None and type(a['job']) is int, 'BAD_ARGS'); x = stage(s, q, k, al)
    if 'p' in a and x['me']['on'] < 0 and dry(L(s), s['side'], *rc(k), *a['p']): x['me'].update(x=a['p'][0], y=a['p'][1], tx=a['p'][0], ty=a['p'][1], b=0)  # 從地圖上點的那塊地走進去
    if 'job' in a: K8.begin(s, x, a['job'])
    s['on'] = x; return dict(id=x['id'])
def stage(s, q, k, al):
    """把一格做成場景。大小就是這一格的大小，位置從 0 到 side。"""
    r, c = rc(k); T, S, kd = L(s), s['side'], q['k'] if q else 'look'; pl = next((n for n, p in T.place.items() if p['k'] == (r, c)), ''); x = dict(id=f'e{s["en"]}', seed=f'{s["seed"]}|{k}|{s["day"]}|{s["en"]}', k=kd, at=k, cue=q['i'] if q else 0, al=al, t=0, ph=0, pt=0, day=s['day'], hour=B['kind'][kd].get('hour', 6 + s['day'] * 5 % 11), wind=dict(f=2 + roll(s, 3, 'wind', s['day']), x=1, y=0), gr=[], act={}, say=[], out=dict.fromkeys(ITEMS, 0), acc={}, fx={}, mk=[], sp=T.spots(r, c), got=[], end=0, cx=S // 2, cy=S // 2, me=dict(x=0, y=0, tx=0, ty=0, run=0, on=-1, b=0, st='idle'))
    if q: x['cx'], x['cy'] = q['x'], q['y']
    CAST[kd](s, x, q, T, r, c, pl); land_me(s, x, T, r, c); tell(x, 'open'); return x
def take(s, x, p, **k):
    """把人和東西從家裡帶進場景。先扣掉，離開的時候一定要還清楚。"""
    q = s['pool'][p]; a = x['acc'].setdefault(p, dict(ppl=[0, 0, 0, 0, 0], food=[0, 0, 0], goods=[0, 0, 0], ship=[0, 0, 0], cargo=[0, 0, 0]))
    for i, n in k.items(): n = max(0, min(n, q[i])); q[i] -= n; x['out'][i] += n; a[i][0] += n
def dry(T, S, r, c, x, y): X, Y = c * S + clamp(x, 0, S - 1), r * S + clamp(y, 0, S - 1); return T.depth(X, Y) < 500
def land_me(s, x, T, r, c):
    """你站在哪裡進場：找一個站得住的地方；整格都是水就給一條小船。"""
    S, m = s['side'], x['me']; g = next((i for i, z in enumerate(x['gr']) if z.get('me')), -1)
    if g >= 0: m.update(on=g, x=x['gr'][g]['x'], y=x['gr'][g]['y'])
    else:
        d = min(190000, S * 3 // 10) if x['k'] == 'battle' else min(20000, B['place'][x['gr'][0]['p']]['r'] * 35 // 100) if x['k'] == 'look' and x['gr'] else min(36000, S // 12); L0 = [(x['cx'], x['cy'] + d), (x['cx'] + d, x['cy']), (x['cx'] - d, x['cy']), (x['cx'], x['cy'] - d)]; L0 = (L0[1:2] + L0[:1] + L0[2:] if x['k'] == 'rite' else L0) + [(S * i // 8, S * j // 8) for j in (4, 5, 3, 6, 2, 7, 1) for i in (4, 3, 5, 6, 2, 7, 1)]; p = next(((a, b) for a, b in L0 if dry(T, S, r, c, a, b)), None); m.update(b=int(p is None), x=(p or (S // 2, S // 2))[0], y=(p or (S // 2, S // 2))[1])
    m['tx'], m['ty'] = m['x'], m['y']

# 每一種場合怎麼開場
def cast_look(s, x, q, T, r, c, pl):
    if not pl: return
    P = T.place[pl]; S = s['side']; x['cx'], x['cy'] = P['x'] - c * S, P['y'] - r * S; n = min(170, s['pool'][pl]['ppl'] // 2); take(s, x, pl, ppl=n); cx, cy, R0 = x['cx'], x['cy'], P['r']; a, b, d = n * 4 // 10, n * 25 // 100, n * 2 // 10
    G(x, 'folk', pl, a, cx, cy, 'swarm', R0 * 6 // 10, 1100); G(x, 'work', pl, b, cx + R0 * 11 // 10, cy + R0 // 3, 'swarm', R0 // 2, 700); G(x, 'elder', pl, d, cx - R0 // 5, cy - R0 // 6, 'arc', 5200, 600); G(x, 'kid', pl, n - a - b - d, cx + R0 // 4, cy - R0 // 4, 'swarm', 12000, 2600)
def cast_feast(s, x, q, T, r, c, pl):
    a = q['a']; K = B['kind']['feast']; av = s['pool'][a]['ppl'] * 7 // 10; need(av >= K['need'][1], 'LACK_PEOPLE'); n = min(av, 900); take(s, x, a, ppl=n, food=n * 3); x['small'] = int(n < K['need'][0]); cx, cy = x['cx'], x['cy']
    d, b, k, e = n * 22 // 100, max(2, min(12, n // 14)), n * 14 // 100, n * 8 // 100; o = n - d - b - k - e; p, m = o * 4 // 10, o * 35 // 100
    for kd, m2, f, w, ox, oy, v in (('dance', d, 'ring', 8000, 0, -70, 1300), ('band', b, 'line', 6, 0, -12, 1200), ('elder', e, 'arc', 13000, 0, 60, 900), ('kid', k, 'swarm', 17000, 40, 40, 2600), ('folk', p, 'arc', 17500, -90, 30, 1250), ('folk', m, 'arc', 22000, 90, 40, 1200), ('cook', o - p - m, 'line', 9, 26, 6, 1100)):
        if m2: g = x['gr'][G(x, kd, a, m2, cx + ox * 1000, cy + oy * 1000, f, w, v)]; g['tx'], g['ty'] = (cx + ox * 1000, cy + oy * 1000) if kd in ('band', 'cook') else (cx, cy); g['st'] = 'walk'
def cast_rite(s, x, q, T, r, c, pl):
    a = q['a']; K = B['kind']['rite']; av = s['pool'][a]['ppl'] // 2; need(av >= K['need'][1], 'LACK_PEOPLE'); n = min(av, 420); take(s, x, a, ppl=n, food=n * 2, goods=22); x['small'] = int(n < K['need'][0]); cx, cy = x['cx'], x['cy']; b, h, u = min(12, n // 8), min(6, n // 12), min(8, n // 12); o = n - 1 - b - h - u
    for kd, m, f, w, ox, oy, wx in (('priest', 1, 'line', 1, 0, 78, -5), ('aide', h, 'line', 2, 0, 81, -2), ('bear', b, 'line', 2, 0, 86, 1), ('drum', u, 'line', u, -16, 70, 3), ('crowd', o - o // 2, 'block', 14, -11, 110, 19), ('crowd', o // 2, 'block', 14, 11, 112, 19)):
        if m: g = x['gr'][G(x, kd, a, m, cx + ox * 1000, cy + oy * 1000, f, w, 850, 0, -1000)]; g['tx'], g['ty'] = cx + ox * 1000, cy + wx * 1000; g['st'] = 'walk'
def cast_fleet(s, x, q, T, r, c, pl):
    p = s['pool']['fleet']; n = p['ship']; need(n >= 2 and p['ppl'] >= B['kind']['fleet']['need'][1], 'LACK_PEOPLE'); S, cx, cy = s['side'], x['cx'], x['cy']; take(s, x, 'fleet', ppl=p['ppl'], ship=n, cargo=p['cargo'], food=min(p['food'], 1200)); a = x['acc']['fleet']; u = min(70000, S // 9)
    for i in range(n): k = (i + 1) // 2; G(x, 'ship', 'fleet', a['ppl'][0] // n + int(i < a['ppl'][0] % n), cx - S // 5 - k * u, cy + (k * u * 3 // 5 if i % 2 else -k * u * 3 // 5) + (roll(x, 2000, 'off', i) - 1000) * u // 9000, 'deck', 0, 3000, 1000, 0, hull=100 - roll(x, 12, 'hull', i), cargo=a['cargo'][0] // n + int(i < a['cargo'][0] % n), **({'me': 1} if i == 0 else {}))
    x['gap'], x['sail'], x['risk'], x['wind']['f'] = 100, 100, 100, 4
def cast_battle(s, x, q, T, r, c, pl):
    l = []
    for side, p, sg in ((0, q['a'], -1), (1, q['b'], 1)): av = min(s['pool'][p]['ppl'] * 6 // 10, 1400); need(av >= B['kind']['battle']['need'][1], 'LACK_PEOPLE'); take(s, x, p, ppl=av); l.append((side, p, sg, av, 62 + roll(x, 24, 'mood', side)))
    array(s, x, l, min(170000, s['side'] // 5))
def array(s, x, l, D):
    """兩邊排好隊。l：[哪一邊, 誰, 方向, 幾個人, 士氣]，D：離中間多遠。"""
    S, cx, cy = s['side'], x['cx'], x['cy']; x['fl'] = roll(x, 2, 'first') * 9; x['S'] = S
    for side, p, sg, av, mo in l:
        n = max(0, av - 13); ft, bw = n * 62 // 100, n * 22 // 100; hs = n - ft - bw; X = cx + sg * D
        for i in range(4): G(x, 'foot', p, ft // 4 + int(i < ft % 4), X, cy + (2 * i - 3) * 27000, 'block', clamp(ft // 20, 20, 60), B['troop']['foot']['v'], -sg * 1000, 0, sd=side, od='hold', tg=-1, am=0)
        for i in range(2): G(x, 'bow', p, bw // 2 + int(i < bw % 2), X + sg * 26000, cy + (2 * i - 1) * 32000, 'block', clamp(bw // 8, 20, 50), B['troop']['bow']['v'], -sg * 1000, 0, sd=side, od='hold', tg=-1, am=16)
        for i in range(2): G(x, 'horse', p, hs // 2 + int(i < hs % 2), X + sg * 8000, cy + (2 * i - 1) * 122000, 'block', clamp(hs // 8, 10, 30), B['troop']['horse']['v'], -sg * 1000, 0, sd=side, od='hold', tg=-1, am=0)
        G(x, 'lead', p, min(13, av), X + sg * 40000, cy, 'block', 5, B['troop']['lead']['v'], -sg * 1000, 0, sd=side, od='hold', tg=-1, am=0, **({'me': 1} if side == 0 and x['al'] == 'lead' else {}))
        for g in x['gr']:
            if g['sd'] == side: g['mo'] = mo
CAST = dict(look=cast_look, feast=cast_feast, rite=cast_rite, fleet=cast_fleet, battle=cast_battle)


# ---------- 場景裡的一秒 ----------
def hyp(a, b): return math.isqrt(a * a + b * b)
def walk(g, v):
    dx, dy = g['tx'] - g['x'], g['ty'] - g['y']; d = hyp(dx, dy)
    if d <= v: g['x'], g['y'] = g['tx'], g['ty']; return d > 0
    g['x'] += dx * v // d; g['y'] += dy * v // d; g['hx'], g['hy'] = dx * 1000 // d, dy * 1000 // d; return True
def phase(x): return B['kind'][x['k']]['ph'][x['ph']]
def tick(s, x):
    """一秒。先走路，再做這個場合的事，最後看要不要換到下一段。"""
    T, S = L(s), s['side']; r, c = rc(x['at']); x['t'] += 1; x['pt'] += 1; m = x['me']
    if 'h' in x and x['h']['on']: K9.second(s, x)
    elif m['on'] >= 0: g = x['gr'][m['on']]; m['x'], m['y'], m['tx'], m['ty'] = g['x'], g['y'], g['x'], g['y']; m['st'] = 'ride'
    elif (m['x'], m['y']) != (m['tx'], m['ty']): stroll(s, x, T, r, c)
    else: m['st'] = 'idle'
    for i, (k, px, py) in enumerate(x['sp']):
        if i not in x['got'] and hyp(m['x'] - px, m['y'] - py) < (60000 if x['k'] == 'fleet' or m['b'] else 14000): x['got'].append(i); tell(x, 'spot', k)
    if x['k'] != 'battle':
        for g in x['gr']:
            if g['k'] != 'ship': g['st'] = 'walk' if walk(g, g['v']) else ('idle' if g['st'] == 'walk' else g['st'])
    STEP[x['k']](s, x); p, skip = phase(x), x.pop('skip', 0)
    if x['pt'] >= p['T'] or skip: nextph(s, x)
def stroll(s, x, T, r, c):
    """你走路。前面是深水或陡坡就試著繞一點，真的過不去就停下來。"""
    m, S = x['me'], s['side']; v = 2300 if m['b'] else 3600 if m['run'] else 1500; dx, dy = m['tx'] - m['x'], m['ty'] - m['y']; d = hyp(dx, dy)
    if d <= v: a, b = m['tx'], m['ty']
    else: a, b = m['x'] + dx * v // d, m['y'] + dy * v // d
    def ok(p, q):
        if not (0 <= p < S and 0 <= q < S): return 0
        X, Y = c * S + p, r * S + q; w = T.depth(X, Y); u = hyp(p - m['x'], q - m['y'])
        return w > 700 if m['b'] else w < 650 and abs(T.height(X, Y) - T.height(c * S + m['x'], r * S + m['y'])) <= u * 13 // 10 + 250
    if d > v and not ok(a, b):
        ux, uy = dx * v // d, dy * v // d; l = [(m['x'] + (ux * 7 - uy * 7) // 10, m['y'] + (uy * 7 + ux * 7) // 10), (m['x'] + (ux * 7 + uy * 7) // 10, m['y'] + (uy * 7 - ux * 7) // 10), (m['x'] - uy, m['y'] + ux), (m['x'] + uy, m['y'] - ux)]; q = next((p for p in l if ok(*p)), None); m['w'] = m.get('w', 0) + 1
        if q is None or m['w'] > 40: m.update(tx=m['x'], ty=m['y'], st='idle', w=0); tell(x, 'block'); return
        a, b = q
    elif not ok(a, b): m.update(tx=m['x'], ty=m['y'], st='idle', w=0); tell(x, 'block'); return
    m.update(x=a, y=b, st='row' if m['b'] else 'run' if m['run'] else 'walk')
    if (a, b) == (m['tx'], m['ty']): m['w'] = 0
def nextph(s, x):
    p = phase(x)
    if p.get('opt') and p['k'] not in x['act']: choose(s, x, next(o[0] for o in p['opt'] if o[3] == 'c'), 0)
    x['pt'] = 0
    if x['ph'] + 1 >= len(B['kind'][x['k']]['ph']): x['end'] = 1; return
    x['ph'] += 1; tell(x, 'ph', phase(x)['k']); start(s, x)
def fx(x, p, k, d): x['fx'].setdefault(p, {}); x['fx'][p][k] = x['fx'][p].get(k, 0) + d
def spend(x, p, i, n):
    """用掉：從帶來的東西裡扣。"""
    a = x['acc'][p][i]; n = max(0, min(n, a[0] - a[2])); a[2] += n; return n
def choose(s, x, k, mine):
    p = phase(x); o = next((o for o in p.get('opt', ()) if o[0] == k), None); need(o and p['k'] not in x['act'], 'STALE'); need(not mine or not p.get('lead') or x['al'] == 'lead', 'NO_AUTHORITY'); x['act'][p['k']] = k; tell(x, 'pick' if mine else 'auto', p['k'], k); PICK[x['k']](s, x, p['k'], k, mine)

def start(s, x):
    """換到新的一段時，大家開始做別的事。"""
    k, p, cx, cy = x['k'], phase(x)['k'], x['cx'], x['cy']
    if k == 'feast':
        do = dict(fire=dict(dance='look', folk='look', elder='look'), ring=dict(dance='dance', band='drum', folk='clap', kid='run', elder='clap'), eat=dict(dance='eat', band='eat', folk='eat', elder='eat', kid='eat', cook='serve'), home={}).get(p, {})
        for i, g in enumerate(x['gr']):
            g['st'] = do.get(g['k'], 'idle')
            if p == 'eat' and g['k'] == 'dance': g['f'], g['w'] = 'swarm', 15000
            if p == 'home': a = roll(x, 1000, 'hm', i) - 500; g.update(tx=cx + a * 160, ty=cy + (700 - abs(a)) * 130, st='walk', v=1100)
        if p == 'fire': x['mk'].append(['ash', cx, cy, 1]); x['mk'].append(['trample', cx, cy, 24000])
    elif k == 'rite':
        for g in x['gr']:
            g['st'] = dict(offer=dict(bear='offer', aide='offer', drum='drum'), read=dict(priest='read'), bow=dict(priest='kneel', aide='kneel', crowd='kneel', bear='kneel'), share=dict(aide='serve', crowd='eat', drum='eat', bear='eat', priest='idle')).get(p, {}).get(g['k'], 'idle')
            if p == 'home': g.update(ty=g['y'] + 90000, st='walk', v=1000)
        if p == 'share': x['mk'].append(['altar', cx, cy - 6000, 1])
    elif k == 'fleet': x['wind']['f'] = dict(cloud=6, storm=9, count=5, calm=3)[p]
    elif k == 'battle' and p == 'after':
        for g in x['gr']:
            if g['st'] not in ('gone', 'flee'): g['st'], g['od'] = 'idle', 'hold'

def step_look(s, x):
    if x['t'] % 40 == 0:
        for i, g in enumerate(x['gr']):
            if g['k'] in ('kid', 'folk'): w = 15000; g['tx'], g['ty'] = x['cx'] + roll(x, 2 * w, 'lx', i, x['t']) - w, x['cy'] + roll(x, 2 * w, 'ly', i, x['t']) - w
def step_feast(s, x): pass
def step_rite(s, x): pass
PICK = {}
def pick_look(s, x, p, k, m): pass
def pick_feast(s, x, p, k, m):
    a = x['gr'][0]['p']; n = x['acc'][a]['ppl'][0]
    if p == 'come' and m: fx(x, 'me', dict(wood='name', talk='tie', edge='st')[k], dict(wood=2, talk=1, edge=-2)[k])
    elif p == 'ring':
        if m: fx(x, 'me', 'st', dict(dance=-14, drum=-6, watch=-5)[k]); fx(x, 'me', 'name', dict(dance=0, drum=3, watch=0)[k])
        fx(x, a, 'mood', 7 if k == 'drum' else 5)
    elif p == 'eat':
        spend(x, a, 'food', n * (3 if k == 'poor' else 2)); fx(x, a, 'mood', 4 if k == 'poor' else 2)
        if m: fx(x, 'me', dict(old='name', poor='name', drink='st')[k], dict(old=2, poor=3, drink=-12)[k])
        if roll(x, 100, 'burn') < (6 if x['wind']['f'] < 4 else 12): h = 1 + roll(x, 3, 'burnn'); x['acc'][a]['ppl'][4] += h; tell(x, 'burn', h)
        if m and k == 'drink' and roll(x, 100, 'fall') < 30: fx(x, 'me', 'name', -3); tell(x, 'fall')
def pick_rite(s, x, p, k, m):
    a = x['gr'][0]['p']; n = x['acc'][a]['ppl'][0]
    if p == 'offer': spend(x, a, 'goods', dict(ox=18, pig=8, rice=1)[k]); fx(x, a, 'mood', dict(ox=8, pig=5, rice=1)[k]); x['ofr'] = k
    elif p == 'read': fx(x, a, 'mood', dict(thank=2, rain=2, dead=1)[k]); x['say'] and tell(x, 'pray', k); fx(x, 'me', 'st', dict(thank=-2, rain=0, dead=-6)[k])
    elif p == 'bow' and m: fx(x, 'me', 'name', dict(kneel=1, stand=-6)[k])
    elif p == 'share': spend(x, a, 'food', n * (2 if k == 'needy' else 1)); fx(x, a, 'mood', dict(even=3, elder=0, needy=4)[k])
def ships(x): return [g for g in x['gr'] if g['k'] == 'ship' and g['st'] != 'sunk']
def pick_fleet(s, x, p, k, m):
    if p == 'sail': x['gap'] = dict(close=60, wide=170, asis=100)[k]
    elif p == 'cloud':
        if k == 'reef': x['sail'], x['risk'] = 50, 50
        elif k == 'run': x['sail'], x['risk'] = 130, 82
        else:
            for g in ships(x): d = g['cargo'] // 4; g['cargo'] -= d; x['acc']['fleet']['cargo'][2] += d
            x['risk'] = 70; tell(x, 'drop')
    elif p == 'count':
        l = [g for g in ships(x) if g.get('far')]
        for i, g in enumerate(l):
            if roll(x, 100, 'find', i) < dict(back=92, lamp=66, go=30)[k]: g['far'] = 0; tell(x, 'found', x['gr'].index(g))
            else: g['far'] = 2; tell(x, 'away', x['gr'].index(g))
        w = x.get('swim', 0); sv = w * dict(back=70, lamp=48, go=22)[k] // 100; x['swim'] = 0; x['saved'] = sv; a = x['acc']['fleet']['ppl']; a[2] += (w - sv) // 3; a[3] += w - sv - (w - sv) // 3
        if w: tell(x, 'swim', sv, w)
        if k == 'back': x['late'] = 43200
def step_fleet(s, x):
    """船：跟著隊形走。風大的時候每十秒算一次受傷。這裡沒有真正的船舶模型，搖晃只是畫面。"""
    f, S, l = x['wind']['f'], s['side'], ships(x); u = min(70000, S // 9) * x.get('gap', 100) // 100; A = l[0]
    for i, g in enumerate(l):
        v = 3100 * x['sail'] // 100 * (100 if f < 8 else 60) // 100; v = v if v * 420 < S * 6 // 10 else S * 6 // 10 // 420
        if i == 0: g['x'] = min(S - S // 10, g['x'] + v); g['hx'], g['hy'] = 1000, 0; g['st'] = 'sail'; continue
        k = (i + 1) // 2; tx, ty = A['x'] - k * u, clamp(A['y'] + (k * u * 3 // 5 if i % 2 else -k * u * 3 // 5), S // 20, S - S // 20)
        if g.get('far'): tx -= min(260000, S // 4); ty = clamp(ty + (90000 if i % 2 else -90000) * S // 1000000, S // 20, S - S // 20)
        dx, dy = tx - g['x'], ty - g['y']; g['x'] = clamp(g['x'] + clamp(v + dx // 30, 0, v * 2), S // 40, S - S // 20); g['y'] = clamp(g['y'] + clamp(dy // 24, -v // 2, v // 2), S // 40, S - S // 40); g['st'] = 'sail'
    if f < 6 or x['t'] % 10: return
    for i, g in enumerate(l):
        j = x['gr'].index(g); d = ((f - 5) * x['risk'] + roll(x, 100, 'frac', j, x['t'])) // 100 + int(roll(x, 100, 'dmg', j, x['t']) < 45) + int(roll(x, 100, 'big', j, x['t']) < 8) * 9
        if x.get('gap', 100) < 80 and f >= 8 and roll(x, 1000, 'hit', j, x['t']) < 26: d += 12; tell(x, 'bump', j)
        g['hull'] = max(0, g['hull'] - d)
        if f >= 8 and i and not g.get('far') and roll(x, 1000, 'far', j, x['t']) < (26 if x.get('gap', 100) > 140 else 9): g['far'] = 1; tell(x, 'lag', j)
        if g['hull'] == 0 and i: g['st'] = 'sunk'; a = x['acc']['fleet']; a['ship'][2] += 1; a['cargo'][2] += g['cargo']; x['swim'] = x.get('swim', 0) + g['n']; g['n'] = 0; g['cargo'] = 0; x['mk'].append(['wreck', g['x'], g['y'], 1]); tell(x, 'sink', j)
        elif g['hull'] == 0: g['hull'] = 5

# 戰場
def up(g): return g['st'] not in ('flee', 'gone') and g['n'] > 0
def pick_battle(s, x, p, k, m):
    if p == 'array':
        for g in x['gr']:
            if g['sd'] == 0 and g['od'] == 'hold': g['pl'] = k
        x['plan'] = k
    elif p == 'after':
        for sd in (0, 1):
            a = x['acc'][next(g['p'] for g in x['gr'] if g['sd'] == sd)]['ppl']; w = a[4]; r = dict(both=(12, 12), own=(10, 34), chase=(26, 30))[k][sd]; d = w * r // 100; a[4] -= d; a[2] += d
        win = x.get('win', -1)
        if k == 'chase' and win == 0: a = x['acc'][next(g['p'] for g in x['gr'] if g['sd'] == 1)]['ppl']; c = min((a[0] - a[2]) // 12, 90); a[3] += c; tell(x, 'caught', c)
        if m: fx(x, 'me', 'name', dict(both=8, own=0, chase=-2)[k]); fx(x, 'me', 'st', dict(both=2, own=4, chase=6)[k])
WING, STAND = 112, 200
def think(x, i, g):
    """沒有人下令的時候，隊伍自己怎麼打。"""
    E = [(hyp(e['x'] - g['x'], e['y'] - g['y']), j) for j, e in enumerate(x['gr']) if e['sd'] != g['sd'] and up(e)]
    if not E: g['od'] = 'hold'; return
    if g['k'] == 'foot': E = [(d + (90000 if x['gr'][j]['k'] == 'horse' and d > 40000 else 0), j) for d, j in E]  # 步兵不追遠處的馬
    d, j = min(E); pl = x.get('plan', 'line') if g['sd'] == 0 else 'line'
    if g['k'] == 'bow':
        if d < 34000 and any(q['sd'] == g['sd'] and q['k'] in ('foot', 'horse') and up(q) for q in x['gr']): g['od'] = 'go'; sg = -1 if g['sd'] == 0 else 1; g['tx'], g['ty'] = g['x'] + sg * 40000, g['y']
        elif g['am'] and d < 130000: g['od'], g['tg'] = 'shoot', j
        elif pl == 'hold' and x['pt'] < STAND: g['od'] = 'hold'
        else: g['od'], g['tg'] = 'hit', j
    elif g['k'] == 'horse':
        soft = [(hyp(q['x'] - g['x'], q['y'] - g['y']) + (0 if q['k'] == 'bow' else 60000), n) for n, q in enumerate(x['gr']) if q['sd'] != g['sd'] and up(q)]; go = x['pt'] > (WING if pl == 'wing' else 110) + roll(x, 40, 'hz', g['sd']); g['od'], g['tg'] = ('hit', min(soft)[1]) if go else ('hold', -1)
        if pl == 'wing' and not go: g['od'] = 'go'; g['tx'], g['ty'] = x['cx'] + min(150000, x['S'] // 5), x['cy'] + (1 if g['y'] > x['cy'] else -1) * min(230000, x['S'] * 3 // 10)  # 先繞到對面的側後方，等兩邊黏住再衝
    elif g['k'] == 'lead': g['od'] = 'hold'
    elif pl == 'hold' and x['pt'] < STAND and d > 26000: g['od'] = 'hold'
    else: g['od'], g['tg'] = 'hit', j
def step_battle(s, x):
    S, Q = s['side'], x['gr']; p = phase(x)['k']
    if p != 'fight':
        for g in Q:
            if g['st'] == 'flee': flee(g, S)
        return
    m = len(Q)
    for z in range(m):
        o = z if x['t'] % 2 else m - 1 - z; i = (o + x['fl']) % m; g = Q[i]  # 誰先動手由 fl 決定，每一仗重新抽，兩邊機會一樣
        if g['st'] == 'flee': flee(g, S); continue
        if not up(g): continue
        if x['t'] % 8 == o % 8 and not g.get('by'): think(x, i, g)
        t = B['troop'][g['k']]; e = Q[g['tg']] if 0 <= g['tg'] < len(Q) else None
        if g['od'] in ('hit', 'shoot') and (not e or not up(e)): g['od'], g['by'] = 'hold', 0
        deep = lambda q: (q['n'] + q['w'] - 1) // q['w'] * B['troop'][q['k']]['gap'] // 2; near = [(hyp(q['x'] - g['x'], q['y'] - g['y']), j) for j, q in enumerate(Q) if q['sd'] != g['sd'] and up(q) and hyp(q['x'] - g['x'], (q['y'] - g['y']) * 6 // 10) < deep(g) + deep(q) + 3500]
        if near: g['st'] = 'fight'; melee(x, i, g, min(near)[1]); continue
        if g['od'] == 'shoot':
            g['st'] = 'shoot'; d = hyp(e['x'] - g['x'], e['y'] - g['y']); g['hx'], g['hy'] = (e['x'] - g['x']) * 1000 // max(1, d), (e['y'] - g['y']) * 1000 // max(1, d)
            if d > 140000: g['tx'], g['ty'] = e['x'], e['y']; g['st'] = 'walk'; walk(g, g['v'])
            elif x['t'] % 9 == o % 9 and g['am'] > 0: g['am'] -= 1; hit(x, i, g, g['tg'], g['n'] * (34 - d // 6000), 1); x['vol'] = x.get('vol', 0) + 1; g['sh'] = x['t']
            continue
        if g['od'] == 'hit': g['tx'], g['ty'] = e['x'], e['y']
        elif g['od'] == 'hold': g['tx'], g['ty'] = g['x'], g['y']
        far = hyp(g['tx'] - g['x'], g['ty'] - g['y']); g['st'] = 'walk' if walk(g, t['v'] * (100 if g['k'] != 'horse' or far > 90000 else 130) // 100) else 'idle'
        if g['st'] == 'idle' and g['od'] == 'go': g['od'], g['by'] = 'hold', 0
        if g['mo'] < 70 and x['t'] % 6 == 0: g['mo'] += 1
    a, b = [any(up(g) and g['k'] != 'lead' for g in Q if g['sd'] == sd) for sd in (0, 1)]
    if not a or not b or x['pt'] >= phase(x)['T'] - 1: x['win'] = 0 if a and not b else 1 if b and not a else -1; tell(x, 'win', x['win']); x['skip'] = 1
def melee(x, i, g, j):
    e = Q = x['gr'][j]; t = B['troop'][g['k']]; g['tg'] = j; d = max(1, hyp(e['x'] - g['x'], e['y'] - g['y'])); g['hx'], g['hy'] = (e['x'] - g['x']) * 1000 // d, (e['y'] - g['y']) * 1000 // d
    if x['t'] % 5 != (i + x['fl']) % len(x['gr']) % 5: return
    side = e['hx'] * -g['hx'] + e['hy'] * -g['hy'] < 300000; front = min(g['n'], g['w'], e['w'] * 13 // 10); run = 2 if g['k'] == 'horse' and g.get('eng', -99) < x['t'] - 30 else 1; g['eng'] = x['t']; hit(x, i, g, j, front * t['atk'] * (g['mo'] + 45) // 100 * 30 * run * (15 if side else 10) // 10 // B['troop'][e['k']]['def'], 0, side)
def hit(x, i, g, j, pw, far, side=False):
    """pw 是千分之幾個人倒下。倒下的人三分之一過世，其他的是傷兵。"""
    e = x['gr'][j]; n = min(e['n'], (max(0, pw) + roll(x, 1000, 'hit', i, x['t'])) // 1000)
    if n: a = x['acc'][e['p']]['ppl']; d = sum(roll(x, 100, 'die', i, x['t'], z) < 33 for z in range(n)); a[2] += d; a[4] += n - d; e['n'] -= n; e['dn'] = e.get('dn', 0) + n
    e['mo'] = max(0, e['mo'] - n * 150 // max(20, e['n0']) - int(side) * 2 - int(far and n > 0))
    if e['mo'] < 22 or e['n'] * 100 < e['n0'] * 38: rout(x, j, e)
def rout(x, j, e):
    if e['st'] in ('flee', 'gone'): return
    e['st'] = 'flee'; tell(x, 'rout', j)
    for g in x['gr']:
        if g['sd'] == e['sd'] and up(g) and hyp(g['x'] - e['x'], g['y'] - e['y']) < 90000: g['mo'] = max(0, g['mo'] - 7)
def flee(g, S): g['tx'], g['ty'] = (0 if g['sd'] == 0 else S - 1), g['y']; walk(g, 2700 if g['k'] != 'horse' else 5200); g['st'] = 'gone' if g['x'] <= 3000 or g['x'] >= S - 3000 else 'flee'
STEP = dict(look=step_look, feast=step_feast, rite=step_rite, fleet=step_fleet, battle=step_battle)
PICK.update(look=pick_look, feast=pick_feast, rite=pick_rite, fleet=pick_fleet, battle=pick_battle)


# ---------- 離開：結成收據 ----------
def finish(s, x):
    """人先走了，事情還是會做完。"""
    n = 0
    while not x['end'] and n < 4000: tick(s, x); n += 1
def close(s, x, by, early):
    """收據：留下來的全部東西。人、糧、貨都要對得上。"""
    k = x['k']; A = x['acc']
    if k == 'fleet': a = A['fleet']; l = ships(x); w = x.get('swim', 0); a['ppl'][3] += w; a['food'][2] = a['food'][0] * 6 // 10; a['ppl'][4] = min(a['ppl'][4] + x.get('saved', 0) // 6, a['ppl'][0]); far = [g for g in l if g.get('far') == 2]
    if k == 'battle':
        dn = sum(a['ppl'][2] for a in A.values()); x['mk'] += [['grave', x['cx'] - 30000, x['cy'] + 26000, dn], ['broken', x['cx'], x['cy'], min(60, dn)], ['trample', x['cx'], x['cy'], 90000]] if dn else [['camp', x['cx'], x['cy'], 1]]
    for a in A.values():
        a['ppl'][1] = a['ppl'][0] - a['ppl'][2] - a['ppl'][3]
        for i in ITEMS[1:]: a[i][1] = a[i][0] - a[i][2]
    if k == 'fleet' and far: fx(x, 'fleet', 'mood', -6)
    if k == 'battle' and x.get('win', -1) >= 0: w = [q for q in A]; fx(x, w[x['win']], 'mood', 10); fx(x, w[1 - x['win']], 'mood', -14)
    if by == 'me': fx(x, 'me', 'st', dict(look=-3, feast=0, rite=-2, fleet=5, battle=12)[k])
    keep = [z for z in x['say'] if z[1] not in ('open', 'ph', 'pick', 'auto', 'block', 'bump', 'found')][:12]
    return dict(id=x['id'], k=k, at=x['at'], cue=x['cue'], day=x['day'], hour=x['hour'], sec=x['t'] + x.get('late', 0), by=by, al=x['al'], early=early, act=dict(x['act']), acc=A, fx=x['fx'], mk=[m for m in x['mk'] if m[0] != 'ash' or k == 'feast'][:8], got=sorted(x['got']), say=keep, **({'win': x['win']} if 'win' in x else {}), **({'small': 1} if x.get('small') else {}))
def valid(s, z):
    """收據一定要對得上，才能寫進世界。"""
    need(type(z) is dict and z.get('id') == f'e{s["en"]}', 'STALE')
    for p, a in z['acc'].items():
        need(p in s['pool'], 'BAD_ARGS'); o = a['ppl']; need(min(o) >= 0 and o[0] == o[1] + o[2] + o[3] and o[4] <= o[1], 'UNBALANCED')
        for i in ITEMS[1:]: need(min(a[i]) >= 0 and a[i][0] == a[i][1] + a[i][2], 'UNBALANCED')
def settle(s, z, out):
    """out：東西已經從家裡帶出來了（現場結帳）；重播時還沒有，先補扣。"""
    valid(s, z); G0 = s['gone']
    for p, a in z['acc'].items():
        q = s['pool'][p]
        for i in ITEMS:
            if not out: q[i] -= a[i][0]
            q[i] += a[i][1]; G0[i] += a[i][0] - a[i][1]
        q['dead'] += a['ppl'][2]; q['miss'] += a['ppl'][3]; q['hurt'] += a['ppl'][4]; q['lost'] += a['goods'][2] + a['cargo'][2]
        need(all(q[i] >= 0 for i in ITEMS), 'UNBALANCED')
    for p, g in z.get('gain', {}).items():
        for i, n in g.items(): s['pool'][p][i] += n; s['made'][i] += n
    for p, d in z['fx'].items():
        if p == 'me':
            m = s['me']; m['st'] = clamp(m['st'] + d.get('st', 0), 0, 100); m['name'] = clamp(m['name'] + d.get('name', 0), 0, 100); m['tie'] += d.get('tie', 0)
        elif p in s['pool']: s['pool'][p]['mood'] = clamp(s['pool'][p]['mood'] + d.get('mood', 0), 0, 100)
    if z['by'] == 'me': s['me']['went'] += 1
    if z['got']: s['kn'][z['at']] = sorted(set(s['kn'].get(z['at'], [])) | set(z['got']))
    l = s['mk'].setdefault(z['at'], [])
    for k, x, y, n, *w in z['mk']:
        u = B['mark'][k][1]; e = s['mk'].setdefault(w[0], []) if w else l; e.append(dict(k=k, x=x, y=y, n=n, d=s['day'], u=s['day'] + u if u else 0))
        while len(e) > 12: e.pop(next((i for i, m in enumerate(e) if m['u']), 0))
    if not l: del s['mk'][z['at']]
    s['log'].append(z); s['en'] += 1
    if not z.get('big'): s['on'] = {}
    elif s['big'] and s['big']['i'] == z['cue']: s['big'] = {}
    q = next((c for c in s['cue'] if c['i'] == z['cue']), None)
    if q: s['cue'].remove(q); cue(s, q['k'], 5 + roll(s, 9, 'next', q['i']))
    if z['sec']: P.flow(s, z['sec'])
def dawn(s):
    """過一天：痕跡慢慢淡掉。"""
    s['day'] += 1
    for k in list(s['mk']):
        s['mk'][k] = [m for m in s['mk'][k] if not m['u'] or m['u'] > s['day']]
        if not s['mk'][k]: del s['mk'][k]
    K8.day(s)
def missed(s): return next((q for q in s['cue'] if q['d1'] < s['day'] and q['i'] != s['big'].get('i')), None)
def alone(s, q, by='auto'):
    """沒有人進去看：用同一套規則自己跑完，不做任何畫面。人不夠就算了。"""
    if q['k'] in B['big']: return P.alone(s, q)
    t = copy.deepcopy(s)
    try: x = stage(t, q, q['at'], 'see')
    except V.Rejected: return None
    finish(t, x); return close(t, x, by, 0)
def drop(s, i):
    q = next(c for c in s['cue'] if c['i'] == i); s['cue'].remove(q); cue(s, q['k'], 6)
def put(s, row):
    """世界只有這幾種改變。存檔就是這些列。"""
    k, a = row
    if k == 'day':
        for _ in range(a): P.flow(s, 86400)
    elif k == 'settle': settle(s, copy.deepcopy(a), 0)
    elif k == 'drop': drop(s, a)
    elif k == 'begin': s['big'] = P.begin(s, next(q for q in s['cue'] if q['i'] == a['cue']), a['as'], [rc(z) for z in a['via']])
    elif k == 'sec': P.flow(s, a)
    elif k == 'opt': P.choose(s, s['big'], a, 1)
    elif k == 'hot': s['big']['hot'] = a
    elif k == 'cool': P.chill(s, a)
    elif k == 'been': P.been(s, a)
    elif k == 'job': K8.apply(s, a)
    elif k == 'shift': K8.done(s, a)


# ---------- 畫面和指令 ----------
def options(s):
    x = s['on']; p = phase(x) if x else {}
    if x.get('big'): return P.options(s)
    return [dict(k=o[0], t=o[1], w=o[2], ok=int(not p.get('lead') or x['al'] == 'lead')) for o in p.get('opt', ())] if x and p['k'] not in x['act'] and not x['end'] else []
def view(s):
    x = s['on']; o = dict(day=s['day'], cue=[dict(q, open=int(q['d0'] <= s['day'] <= q['d1'])) for q in s['cue']], bal=audit(s))
    if x: p = phase(x); o.update(ph=p['k'], left=p['T'] - x['pt'], opt=options(s), alive=sum(g['n'] for g in x['gr'] if g['st'] != 'off'))
    if s['big']: o['big'] = P.look(s)
    return o
OPS = ('day', 'enter', 'send', 'run', 'go', 'pick', 'order', 'leave', 'begin', 'pass', 'opt', 'hand', 'ans', 'job')
class Realm:
    """rows 是世界的歷史，只有收據和日子。live 是現在這個場景的指令，離開就清空。"""
    def __init__(self, o, rows=(), live=None):
        self.o = dict(o) if type(o) is dict else {}; self.s = genesis(self.o); self.rows = []; self.live = None
        for r in rows: put(self.s, r); self.rows.append(r)
        if live:
            self.send('enter', live['enter'])
            for op, a in live['cmds']: self.send(op, a)
    def row(self, s, new, k, a):
        """k 前面有減號：這個改變剛剛已經做了，只要記下來。"""
        if k[0] == '-': k = k[1:]
        else: put(s, [k, a])
        if k in ('day', 'sec') and new and new[-1][0] == k: new[-1] = [k, new[-1][1] + a]
        else: new.append([k, a])
    def late(self, s, new):
        """過了期限還沒有人理的事，照規則自己辦完。"""
        q = missed(s)
        while q: z = alone(s, q); self.row(s, new, *(('settle', z) if z else ('drop', q['i']))); q = missed(s)
    def send(self, op, a=None):
        need(op in OPS, 'BAD_OP'); a = a or {}; need(type(a) is dict, 'BAD_ARGS'); s = copy.deepcopy(self.s); x = s['on']; new, res, live = [], {}, self.live
        if op == 'day':
            need(not x, 'BUSY'); n = a.get('n', 1); need(type(n) is int and 1 <= n <= 30, 'BAD_ARGS')
            for _ in range(n): self.row(s, new, 'day', 1); self.late(s, new)
        elif op == 'job': need(not x, 'BUSY'); K8.check_job(s, a); self.row(s, new, 'job', {k: a[k] for k in ('op', 'k', 'p', 'h', 'way', 'i') if k in a}); res = dict(n=s['w']['n'] - 1)
        elif op == 'enter':
            if a.get('big'): need(not x, 'BUSY'); res = P.enter(s, a)
            else: res = enter(s, a)
            live = dict(enter=copy.deepcopy(a), cmds=[])
        elif op == 'begin':
            need(not x and not s['big'], 'BUSY'); q = next((c for c in s['cue'] if c['i'] == a.get('cue') and c['k'] in B['big']), None); need(q and q['d0'] <= s['day'] <= q['d1'], 'NO_CUE'); al = a.get('as', 'see'); need(al in ('see', 'lead'), 'BAD_ARGS'); need(al == 'see' or s['me']['y'] >= 18, 'UNDERAGE'); via = a.get('via', []); need(type(via) is list and len(via) <= 5 and (al == 'lead' or not via), 'BAD_ARGS')
            for z in via: rc(z)
            self.row(s, new, 'begin', dict(cue=q['i'], **{'as': al}, via=via[:])); res = dict(id=s['big']['id'], cells=s['big']['cells'][:])
        elif op == 'pass':
            need(not x, 'BUSY'); need(bool(s['big']), 'NO_CUE'); m = a.get('m', 10); need(type(m) is int and 1 <= m <= 1440, 'BAD_ARGS'); n = P.pass_time(s, m, a.get('halt')); self.row(s, new, '-sec', n); self.late(s, new); res = dict(sec=n)
        elif op == 'opt':
            need(bool(s['big']), 'NO_CUE'); need(type(a.get('k')) is str, 'BAD_ARGS')
            if x: need(x.get('big'), 'STALE'); P.choose(s, s['big'], a['k'], 1); x['seg'].append(['opt', a['k']])
            else: self.row(s, new, 'opt', a['k'])
        elif op == 'send': need(not x, 'BUSY'); q = next((c for c in s['cue'] if c['i'] == a.get('cue')), None); need(q and q['d0'] <= s['day'] <= q['d1'] and q['i'] != s['big'].get('i'), 'NO_CUE'); z = alone(s, q); need(z, 'LACK_PEOPLE'); self.row(s, new, 'settle', z); res = dict(id=z['id'])
        else:
            need(bool(x), 'NOT_IN'); G9 = x.get('big')
            if op == 'run':
                n = a.get('n', 1); need(type(n) is int and 1 <= n <= 60 and (n == 1 or 'i' not in a), 'BAD_ARGS'); need('i' not in a or not x['end'], 'STALE')
                if 'i' in a: K9.feed(s, x, a['i'])
                for _ in range(n):
                    if x['end']: break
                    P.tick(s, x) if G9 else tick(s, x)
            elif op == 'go': go(s, x, a)
            elif op == 'pick': need(type(a.get('k')) is str and not x['end'] and not G9, 'STALE'); choose(s, x, a['k'], 1)
            elif op == 'order': order(s, x, a)
            elif op == 'hand': on = a.get('on', 1); need(type(on) is int and on in (0, 1), 'BAD_ARGS'); K9.grab(s, x, on)
            elif op == 'ans': K9.answer(s, x, a.get('k'))
            elif op == 'leave':
                sh = K8.ended(s, x); me = K9.total(s, x)
                if G9:
                    res = P.leave(s, x)
                    if me: res['me'] = me; P.touch(s, me)
                    for k, z in x['seg']: self.row(s, new, '-' + k, z)
                    self.row(s, new, '-been', res)
                else:
                    [fx(x, 'me', k, v) for k, v in me.items()]; early = int(not x['end'] and x['k'] != 'look'); x['k'] != 'look' and finish(s, x); z = close(s, x, 'me', early); s['on'] = x; settle(s, copy.deepcopy(z), 1); self.row(s, new, '-settle', z); res = z
                if sh: self.row(s, new, 'shift', sh)
                live = None; self.late(s, new)
        if live is not None and op not in ('enter',) and x: live = dict(enter=live['enter'], cmds=live['cmds'][:]); c = live['cmds']; c[-1:] = [['run', dict(n=c[-1][1].get('n', 1) + a.get('n', 1))]] if op == 'run' and 'i' not in a and c and c[-1][0] == 'run' and 'i' not in c[-1][1] and c[-1][1].get('n', 1) + a.get('n', 1) <= 60 else (c[-1:] + [[op, copy.deepcopy(a)]])
        check(s); self.s, self.live = s, live
        for k, z in new:
            if k in ('day', 'sec') and self.rows and self.rows[-1][0] == k: self.rows[-1] = [k, self.rows[-1][1] + z]
            else: self.rows.append([k, z])
        return res
    def save(self): return dict(schema=1, o=copy.deepcopy(self.o), rows=copy.deepcopy(self.rows), live=copy.deepcopy(self.live), digest=V.digest(self.s))
    @staticmethod
    def load(d): need(type(d) is dict and d.get('schema') == 1, 'BAD_ARGS'); g = Realm(d['o'], d['rows'], d['live']); need(V.digest(g.s) == d['digest'], 'SAVE_MISMATCH'); return g
def go(s, x, a):
    if 'on' in a and not ('h' in x and x['h']['on']):  # 大事裡：跟著這一格裡的某一部分走
        i = a['on']; need(type(i) is int and x.get('big') and s['big'] and s['big']['path'] and 0 <= i < len(x['gr']), 'BAD_ARGS'); g = x['gr'][i]; need(g['st'] != 'off' and not x['end'], 'STALE'); x['me'].update(on=i, x=g['x'], y=g['y'], tx=g['x'], ty=g['y'], b=0, w=0); x['nx'] = ''; return
    need(not ('h' in x and x['h']['on']), 'HANDS'); X, Y, S = a.get('x'), a.get('y'), s['side']; need(type(X) is int and type(Y) is int, 'BAD_ARGS'); m = x['me']; need(0 <= X < S and 0 <= Y < S, 'EDGE'); need(not x['end'], 'STALE')
    if m['on'] >= 0 and x['k'] == 'pilgrim': m['on'] = -1
    if m['on'] >= 0:
        g = x['gr'][m['on']]; need(g['k'] == 'lead', 'ON_SHIP'); need(up(g), 'STALE'); g.update(od='go', tx=X, ty=Y, by=1); return
    if x['k'] == 'battle': need(all(hyp(X - g['x'], Y - g['y']) > 60000 for g in x['gr'] if g['st'] != 'gone'), 'TOO_CLOSE')
    m.update(tx=X, ty=Y, run=int(bool(a.get('run'))), w=0)
def order(s, x, a):
    """帶頭的人對一隊下令。"""
    need(x['k'] == 'battle' and x['al'] == 'lead', 'NO_AUTHORITY'); i, k = a.get('g'), a.get('k'); need(type(i) is int and 0 <= i < len(x['gr']) and k in ('hold', 'go', 'hit', 'shoot', 'free'), 'BAD_ARGS'); g = x['gr'][i]; need(g['sd'] == 0, 'NO_AUTHORITY'); need(up(g) and phase(x)['k'] in ('array', 'fight'), 'STALE')
    if k == 'go': need(type(a.get('x')) is int and type(a.get('y')) is int, 'BAD_ARGS'); need(0 <= a['x'] < s['side'] and 0 <= a['y'] < s['side'], 'EDGE'); g.update(od='go', tx=a['x'], ty=a['y'], by=1)
    elif k in ('hit', 'shoot'): j = a.get('e'); need(type(j) is int and 0 <= j < len(x['gr']) and x['gr'][j]['sd'] == 1 and up(x['gr'][j]), 'BAD_ARGS'); need(k == 'hit' or g['k'] == 'bow' and g['am'] > 0, 'STALE'); g.update(od=k, tg=j, by=1)
    else: g.update(od='hold', by=int(k == 'hold'))
def check(s):
    assert all(v == 0 for v in audit(s).values()), audit(s); assert all(q[i] >= 0 for q in s['pool'].values() for i in ITEMS)
    x = s['on']
    if x: S = s['side']; assert all(0 <= g['n'] <= g['n0'] for g in x['gr']) and 0 <= x['me']['x'] < S and 0 <= x['me']['y'] < S


from src import span_candidate as P  # 跨地塊的大事
from src import hand_candidate as K9  # 親手操縱
from src import work_candidate as K8  # 職業
P.T = K9.T = K8.T = __import__('sys').modules[__name__]

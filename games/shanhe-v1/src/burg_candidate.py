"""地塊、房子和城牆。地圖的田塊層和 3D 地形讀的是同一份，所以地圖上有房子的地方，走進去一定有房子；反過來也一樣。
JavaScript 版 page/burg_core.js 逐函式對應，兩邊的結果必須相同。全部是整數：長度公釐，方向是 1024 分之幾。只看資料和雜湊，不抽籤。

城鎮集中：從中心那一塊地開始，一塊接一塊往外長，不跳過、不過河，房子一排一排背對背，前面是巷子。
村莊分散：房子散在田邊，越外面越稀；再遠是單獨的一兩戶。
城牆是牆裡那幾塊地的外圍，不是另外畫的圈，所以會跟著地的形狀彎。
城防看當地會什麼，不看公元幾年：

| 會什麼 | 長什麼樣 | 史料 |
|---|---|---|
| 壕溝和木柵 | 村子外面一圈溝 | 興隆窪、八十壋，前 6000 到前 5000 年 |
| 夯土牆 | 城的外圍 | 城頭山約前 4000 年；到宋代大多數城還是夯土 |
| 馬面、甕城 | 牆上凸出去的墩台、門外再圍一圈 | 石峁，前 2300 到前 1800 年 |
| 磚包的城牆 | 要會做、有國家出錢，還要有打得穿土牆的火炮，都城除外 | 東漢雒城已經有；一到十四世紀全中國只有 125 座，明代蓋了 1,493 座 |
| 稜堡 | 牆角伸出尖角 | 義大利，十五世紀末到十六世紀初 |
| 拆城 | 工業以後拆一半，再後來變成環城路 | 上海 1912 年 |

城外也有街：真實的州縣城，牆外的街區有時比城裡還大，所以城鎮的地只有一部分在牆裡。
數字（幾塊地、幾間房子）是遊戲假設。"""
import math
M32 = 0xffffffff


def clamp(v, a, b): return max(a, min(b, v))
def hyp(a, b): return math.isqrt(a * a + b * b)
def h32(x, y, k):
    h = (x * 374761393 + y * 668265263 + k * 2246822519) & M32; h = ((h ^ (h >> 13)) * 1274126177) & M32; return h ^ (h >> 16)


WALL = ('pali', 'moatw', 'rammed', 'bast', 'barb', 'defend', 'brickw', 'hollow', 'starf', 'fortc', 'wire', 'shelt', 'samx', 'xbow', 'treb', 'gun')  # 城防認得的東西，照這個順序寫成一串 0 和 1
# 面貌：聚落初起 青銅夯土 鐵器磚瓦 印刷商市 火器遠航 蒸汽工業 電力都會 生態城市
TOWN = (0, 2, 5, 11, 14, 19, 28, 24)             # 城裡加城外街區，幾塊地
IN = (0, 2, 5, 9, 11, 11, 11, 11)                # 牆圍住幾塊
HAM = (1, 3, 4, 5, 6, 6, 5, 4)                   # 一個村子散在幾塊地上
LONE = (1, 2, 4, 6, 9, 9, 6, 5)                  # 單獨的農家
FLD = (8, 34, 82, 140, 178, 172, 128, 104)       # 開墾到第幾塊
OUT = (0, 13000, 34000, 34000, 66000)            # 牆外面要空出多寬：護城河、護岸
LOT = ((7600, 15000, 0), (8600, 23000, 10000), (10400, 25500, 11500), (8000, 25500, 9800), (9400, 27000, 12000), (40000, 60000, 0), (33000, 48000, 0), (30000, 44000, 0))  # 一種房子：左右隔多遠、前後隔多遠、背對背隔多遠


# ---------- 幾何 ----------
def pts(p): return [(p[i], p[i + 1]) for i in range(0, len(p), 2)]
def area2(p): n = len(p); return sum(p[i] * p[(i + 3) % n] - p[(i + 2) % n] * p[i + 1] for i in range(0, n, 2))
def inside(p, x, y):
    c, j = False, len(p) - 2
    for i in range(0, len(p), 2):
        xi, yi, xj, yj = p[i], p[i + 1], p[j], p[j + 1]
        if (yi > y) != (yj > y):
            t = (xj - xi) * (y - yi) - (x - xi) * (yj - yi)
            if (t > 0 if yj > yi else t < 0): c = not c
        j = i
    return c
def seg(x, y, ax, ay, bx, by):
    """點到線段的距離。"""
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy; t = clamp(((x - ax) * dx + (y - ay) * dy) // max(1, L // 1024), 0, 1024); return hyp(ax + dx * t // 1024 - x, ay + dy * t // 1024 - y)
def near(l, x, y, lim):
    """離一條折線多遠；超過 lim 就不細算。"""
    b = lim
    for i in range(0, len(l) - 3, 2):
        ax, ay, bx, by = l[i:i + 4]
        if x < min(ax, bx) - b or x > max(ax, bx) + b or y < min(ay, by) - b or y > max(ay, by) + b: continue
        b = min(b, seg(x, y, ax, ay, bx, by))
    return b
def trim(E, core, r):
    """大路到城邊就停，城裡換成從城門通到廣場的街。"""
    out, cur = [], []
    for i in range(0, len(r) - 3, 2):
        ax, ay, bx, by = r[i:i + 4]; rx, ry = bx - ax, by - ay; ts = [0, 1024]
        for e in E:
            ex, ey = e['dx'] * e['l'] // 1024, e['dy'] * e['l'] // 1024; q = rx * ey - ry * ex
            if not q: continue
            a, b = (e['x'] - ax) * ey - (e['y'] - ay) * ex, (e['x'] - ax) * ry - (e['y'] - ay) * rx; s = -1 if q < 0 else 1
            if 0 <= a * s <= q * s and 0 <= b * s <= q * s: ts.append(min(1024, a * s // max(1, q * s // 1024)))
        ts.sort(); z = lambda t: (ax + rx * t // 1024, ay + ry * t // 1024)
        for t0, t1 in zip(ts, ts[1:]):
            if t1 <= t0: continue
            if inside(core, *z((t0 + t1) // 2)):
                if cur: out.append(cur)
                cur = []
            else: cur = (cur or [*z(t0)]) + [*z(t1)]
    return out + ([cur] if cur else [])
def sides(p): n = len(p); return [(p[i], p[i + 1], p[(i + 2) % n], p[(i + 3) % n]) for i in range(0, n, 2)]
def outline(ps):
    """幾塊地併起來的外圍。相鄰的兩塊共用同一條邊、方向相反，會抵消。"""
    E = {}
    for p in ps:
        for a, b, c, d in sides(p):
            if (c, d, a, b) in E: del E[c, d, a, b]
            else: E[a, b, c, d] = 1
    S = {}
    for e in E: S.setdefault(e[:2], []).append(e)
    best, ba = [], 0
    for e0 in list(E):
        if e0 not in S.get(e0[:2], ()): continue
        r, e = [], e0
        while True:
            S[e[:2]].remove(e); r += e[:2]; n = S.get(e[2:])
            if not n: break
            e = n[0]
        a = abs(area2(r))
        if a > ba: ba, best = a, r
    return best
def simple(p, eps):
    """去掉幾乎在直線上的點。"""
    q = pts(p)
    while len(q) > 4:
        b, k = eps, -1
        for i, z in enumerate(q):
            d = seg(*z, *q[i - 1], *q[(i + 1) % len(q)])
            if d < b: b, k = d, i
        if k < 0: break
        q.pop(k)
    return [v for z in q for v in z]
def unit(dx, dy): l = max(1, hyp(dx, dy)); return dx * 1024 // l, dy * 1024 // l
def push(p, d):
    """整圈往外推 d。"""
    q = pts(p); n = len(q); sg = 1 if area2(p) > 0 else -1; N, o = [], []
    for i, a in enumerate(q): x, y = unit(q[(i + 1) % n][0] - a[0], q[(i + 1) % n][1] - a[1]); N.append((y * sg, -x * sg))
    for i in range(n): a, b = N[i - 1], N[i]; ux, uy = unit(a[0] + b[0], a[1] + b[1]); c = max(640, (ux * b[0] + uy * b[1]) // 1024); o += [q[i][0] + ux * d // c, q[i][1] + uy * d // c]
    return o
def edges(p):
    """沿著一圈，每一段：起點、方向、長度、往外的方向。"""
    q = pts(p); sg = 1 if area2(p) > 0 else -1; o = []
    for i, a in enumerate(q): b = q[(i + 1) % len(q)]; x, y = unit(b[0] - a[0], b[1] - a[1]); o.append(dict(x=a[0], y=a[1], dx=x, dy=y, l=hyp(b[0] - a[0], b[1] - a[1]), nx=y * sg, ny=-x * sg))
    return o


# ---------- 地塊 ----------
def size9(q):
    p = q['p']
    if not q.get('c'): q['c'] = [sum(p[::2]) // (len(p) // 2), sum(p[1::2]) // (len(p) // 2)]
    q['a'] = abs(area2(p)) // 2000000; b = None
    for z in edges(simple(p, 9000)):
        if b is None or z['l'] > b['l']: b = z
    q['ax'] = [b['dx'], b['dy']]; return q
def finish(M):
    """每塊地補上中心、面積、鄰居、長邊的方向。"""
    E = {}
    for n, q in enumerate(M['plots']):
        p = q['p']
        for e in sides(p): E[e] = n
        size9(q)
    for n, q in enumerate(M['plots']): l = [E.get((c, d, a, b)) for a, b, c, d in sides(q['p'])]; q['nb'] = sorted({k for k in l if k is not None and k != n}); q['open'] = l.count(None)
    return M
def valley(V):
    """示範河谷：地塊是地圖原本畫好的，換算成公釐，原點在河谷正中央。"""
    z = lambda v: (v - V['q'] // 2) * V['w'] // V['q']; Z = lambda l: [z(v) for v in l]
    return finish(dict(vl=1, K=V['k'], u=V['u'], town=Z(V['va']), homes=[dict(n='farm1', x=z(V['vb'][0]), y=z(V['vb'][1]), m=10)], roads=[Z(r) for r in V['roads']] + [Z(V['bridge'])], river=Z(V['river']), rw=V['rw'], plots=[dict(p=Z(p), c=Z(V['c'][i]), h=V['h'][i], sd=V['sd'][i], t=V['t'][i], fr=V['fr'][i]) for i, p in enumerate(V['plots'])]))
A = 150000
def lattice(T, ox, oy, u, K):
    """歪歪扭扭的格子：一格約 150 公尺。別的縣的地塊、每一縣城外的村子和街區都從這張格子切出來。"""
    SX, SY = T.S * 18, T.S * 12; v = (-u[1], u[0]); VC, MC, ok = {}, {}, {}; rv = lambda x, y: T.river(x + ox, y + oy); jit = lambda i, j, k, m: (h32(i, j, K + k) % 2001 - 1000) * m // 1000; at = lambda a, b: ((u[0] * a + v[0] * b) // 1024, (u[1] * a + v[1] * b) // 1024)
    def calm(i, j): x, y = at(i * A, j * A); return x * x + y * y < 480000 * 480000
    def vx(i, j):
        if (i, j) in VC: return VC[i, j]
        m = 12000 if calm(i, j) else 42000; q = at(i * A + jit(i, j, 301, m), j * A + jit(i, j, 302, m)); r = rv(*q)
        if r and r[0] < 11000:
            for s, a, b in ((s, a, b) for s in range(1, 8) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))):
                z = (q[0] + a * s * 9000, q[1] + b * s * 9000); r = rv(*z)
                if not r or r[0] >= 11000: q = z; break
        VC[i, j] = q; return q
    def mid(i, j, a):
        if (i, j, a) in MC: return MC[i, j, a]
        p = vx(i, j); z = vx(i, j + 1) if a else vx(i + 1, j); d = unit(z[0] - p[0], z[1] - p[1]); w = jit(i, j, 303 + a, 2500 if calm(i, j) else 13000); q = ((p[0] + z[0]) // 2 + -d[1] * w // 1024, (p[1] + z[1]) // 2 + d[0] * w // 1024); MC[i, j, a] = q; return q
    def ring(i, j): return [vx(i, j), mid(i, j, 0), vx(i + 1, j), mid(i + 1, j, 1), vx(i + 1, j + 1), mid(i, j + 1, 0), vx(i, j + 1), mid(i, j, 1)]
    def good(i, j):
        if (i, j) in ok: return ok[i, j]
        g, l, r = 1, [], ring(i, j); c = ((r[0][0] + r[4][0]) // 2, (r[0][1] + r[4][1]) // 2)
        for x, y in [c] + r:
            X, Y = x + ox, y + oy
            if X < 2000 or Y < 2000 or X >= SX - 2000 or Y >= SY - 2000: g = 0; break
            q, h = T.river(X, Y), T.height(X, Y)
            if q and q[0] < 5000 or h < 1300: g = 0; break
            l.append(h)
        if g and max(l) - min(l) > 28000: g = 0
        for k in range(0, 8, 2):
            if not g: break
            a, b = r[k], r[(k + 4) % 8]; q = rv((a[0] + b[0] + 2 * c[0]) // 4, (a[1] + b[1] + 2 * c[1]) // 4)
            if q and q[0] < 5000: g = 0
        ok[i, j] = g; return g
    return dict(at=at, rv=rv, calm=calm, ring=ring, good=good)
def mesh(T):
    """別的縣：從城的位置鋪一張歪歪扭扭的格子，避開河和陡坡。原點在城中心，座標加上 O 就是整張地形的座標。"""
    P = T.place; ox, oy = P['port']['x'], P['port']['y']; K = T.K; H = [dict(n=n, x=P[n]['x'] - ox, y=P[n]['y'] - oy, r=r) for n, r in (('port', 1000000), ('farm1', 520000), ('farm2', 520000))]; u, best = ((1024, 0), (1003, 205), (989, -265), (946, 392))[K % 4], 500000
    for g in T.segs:
        d = seg(ox, oy, *g[:4])
        if d < best: best = d; u = unit(g[2] - g[0], g[3] - g[1])
    G9 = lattice(T, ox, oy, u, K); at, rv, calm, ring, good = (G9[z] for z in ('at', 'rv', 'calm', 'ring', 'good')); v = (-u[1], u[0])
    C, seen, L = [], set(), []
    for h in H:
        i0, j0 = (h['x'] * u[0] + h['y'] * u[1]) // 1024 // A, (h['x'] * v[0] + h['y'] * v[1]) // 1024 // A; n = h['r'] // A + 1
        for j in range(j0 - n, j0 + n + 1):
            for i in range(i0 - n, i0 + n + 1):
                x, y = at(i * A + A // 2, j * A + A // 2)
                if (x - h['x']) ** 2 + (y - h['y']) ** 2 < h['r'] ** 2: C.append((i, j))
    cs = set(C); flat = lambda l: [w for z in l for w in z]
    for i, j in C:
        if (i, j) in seen or not good(i, j): continue
        seen.add((i, j)); r = ring(i, j); z = h32(i, j, K + 305) % 100; t = calm(i, j)
        if not t and z < 22 and (i + 1, j) not in seen and (i + 1, j) in cs and good(i + 1, j): seen.add((i + 1, j)); L.append((outline([flat(r), flat(ring(i + 1, j))]), i, j, 0))
        elif not t and 22 <= z < 46: L += [(flat([r[0], r[1], r[5], r[6], r[7]]), i, j, 0), (flat([r[1], r[2], r[3], r[4], r[5]]), i, j, 1)]
        else: L.append((flat(r), i, j, 0))
    plots = []
    for p, i, j, s in L: m = len(p) // 2; c = [sum(p[::2]) // m, sum(p[1::2]) // m]; q = rv(*c); z = T.height(c[0] + ox, c[1] + oy); e = h32(i, j, K + 307 + s) % 100; d = min(hyp(c[0] - h['x'], c[1] - h['y']) for h in H); plots.append(dict(p=p, c=c, h=max(0, z - q[2]) if q else max(0, z - P['port']['z'] + 3000), sd=1, t=1 if e < 52 else 2 if e < 74 else 3 if e < 88 else 4, fr=0, o=[d + e % 40 * 6000, j, i, s]))
    plots.sort(key=lambda q: q['o'])
    for i, q in enumerate(plots): q['fr'] = i
    return finish(dict(vl=0, O=[ox, oy], K=K, u=list(u), town=[0, 0], homes=[dict(n=h['n'], x=h['x'], y=h['y'], m=9) for h in H[1:]], roads=[[w for x, y in r['p'] for w in (x - ox, y - oy)] for r in T.road], river=None, rw=0, plots=plots, cs=cs))



# ---------- 真實大小：城有多大、旁邊有幾個村子 ----------
HA = ((0, 0), (200, 47), (500, 85), (1000, 133), (2000, 209), (5000, 379), (10000, 595), (20000, 934), (50000, 1694), (100000, 2658), (200000, 4171), (500000, 7567), (1000000, 11874), (3000000, 24250))   # 多少人住多大的城（十分之一公頃）。照古代聚落的面積和人口關係：公頃 ≈ e^-1.9 × 人口^0.65
URB = (0, 15, 50, 110, 150, 330, 600, 640)       # 住在城鎮的人，千分之幾（和 ways() 的 town 相同）
SHR = ((1, 1000), (2, 667), (4, 480), (8, 368), (16, 296), (32, 246), (64, 211))   # 這麼多座城鎮裡，最大的那一座占千分之幾（等級大小規則）
PRIME = (0, 20, 12, 10, 12, 30, 25, 20)          # 都城另外從全國來的人，千分之幾
DEN = (0, 0, 0, 0, 0, 130, 75, 85)               # 有鐵路和汽車以後，一公頃住幾個人
VS = (60, 120, 250, 330, 400, 450, 500, 380)     # 一個村子幾個人
NEAR = (6, 6, 5, 4, 4, 3, 2, 2)                  # 城邊的平地比全縣平均密幾倍
DCAP = (8, 20, 60, 160, 260, 320, 300, 260)      # 一平方公里最多養幾個種田的人
def tab(t, x):
    if x <= t[0][0]: return t[0][1]
    for (a, b), (c, d) in zip(t, t[1:]):
        if x < c: return b + (d - b) * (x - a) // (c - a)
    return t[-1][1]
def size(k, f, km2, pop, cap=0, realm=0):
    """這一縣的城有多大、城邊看得到幾個村子。k 面貌、f 過了千分之幾、km2 全縣面積、pop 全縣人口、cap 是不是都城、realm 全國人口。
    回傳 tp 城裡住幾個人、ha 城的面積（十分之一公頃）、nv 十八乘十二公里裡有幾個村子、vs 一個村子幾個人、den 城邊一平方公里幾個種田的人、n 全縣幾座城鎮。係數有出處，組合起來是設計值，沒有校準。"""
    if k < 0: return dict(tp=0, ha=0, nv=0, vs=0, den=0, n=0)
    n = max(1, km2 // 1200); g = min(7, k + 1); u = URB[k] + (URB[g] - URB[k]) * f * 7 // 10000; city = pop * u // 1000; tp = city * tab(SHR, n) // 1000
    if cap: tp = min(tp + realm * PRIME[k] // 1000, max(tp, pop * 6 // 10))
    a = tab(HA, tp)
    if k == 5: a = max(a, a + (tp * 10 // DEN[5] - a) * f // 1000)
    if k == 6: d = DEN[5] + (DEN[6] - DEN[5]) * f // 1000; a = max(a, tp * 10 // d)
    if k == 7: a = max(a, tp * 10 // DEN[7])
    den = min(DCAP[k], max(0, pop - city) * NEAR[k] // max(1, km2)); return dict(tp=tp, ha=min(999999, a) if k else 0, nv=clamp(den * 216 // VS[k], 0 if den < 1 else 1, 46), vs=VS[k], den=den, n=n)
def wide(M, T):
    """城外：村子、村邊的田、以後才蓋得到的街區，都先切好排好隊，哪一年用到第幾個由 plan() 決定。接在原本的地塊後面，前面的編號不動。"""
    if M.get('n0') is not None: return M
    P = M['plots']; M['n0'] = len(P); M['rv'] = [] if M['vl'] else [(g[0] - M['O'][0], g[1] - M['O'][1], g[2] - M['O'][0], g[3] - M['O'][1], max(g[4], g[5])) for g in T.segs]; K, u = M['K'], M['u']; ox, oy = M['O']; tx, ty = M['town']; S = T.S; G = lattice(T, ox, oy, u, K); at, rv, good = G['at'], G['rv'], G['good']; v = (-u[1], u[0]); cs = M.pop('cs', None); SX, SY = S * 18, S * 12
    def used(i, j):
        if cs is not None: return (i, j) in cs
        x, y = at(i * A + A // 2, j * A + A // 2); return abs(x) < 1800000 and abs(y) < 1800000
    cell = lambda x, y: ((x * u[0] + y * u[1]) // 1024 // A, (x * v[0] + y * v[1]) // 1024 // A); Q = []
    for r, c in sorted(T.kind):
        if T.kind[r, c]['t'] not in ('plain', 'hill', 'coast'): continue
        for z in range(5):
            x, y = c * S + S * (60 + h32(r * 64 + c, z, K + 401) % 880) // 1000 - ox, r * S + S * (60 + h32(r * 64 + c, z, K + 402) % 880) // 1000 - oy; i, j = cell(x, y)
            if hyp(x - tx, y - ty) < 1250000 or used(i, j) or not good(i, j): continue
            x, y = at(i * A + A // 2, j * A + A // 2); q = rv(x, y); d = q[0] // 1000 if q else 700; rd = min([near(l, x, y, 900000) for l in M['roads']] + [900000]) // 1000
            Q.append((abs(d - 350) // 2 + max(0, T.height(x + ox, y + oy) - T.lo) // 500 + rd // 3 + h32(i, j, K + 403) % 160, i, j, x, y))
    vs = []
    for q in sorted(Q):
        if len(vs) == 46: break
        if all(hyp(q[3] - x, q[4] - y) >= 950000 for _, _, x, y in vs) and all(hyp(q[3] - h['x'], q[4] - h['y']) >= 800000 for h in M['homes']): vs.append(q[1:])
    took = {(i, j) for i, j, _, _ in vs}; M['vs'] = []
    def plot(i, j, **o):
        p = [w for z in G['ring'](i, j) for w in z]; q = size9(dict(p=p, **o)); r = rv(*q['c']); z = T.height(q['c'][0] + ox, q['c'][1] + oy); e = h32(i, j, K + 307) % 100; q.update(h=max(0, z - r[2]) if r else max(0, z - T.place['port']['z'] + 3000), sd=1, t=1 if e < 52 else 2 if e < 74 else 3 if e < 88 else 4, nb=[], open=1, g=[i, j, 1]); P.append(q)
    for n, (i, j, x, y) in enumerate(vs):
        a = len(P); plot(i, j, w=1, v=n, fr=0); l = sorted((di * di + dj * dj, h32(i + di, j + dj, K + 404), i + di, j + dj) for di in range(-2, 3) for dj in range(-2, 3) if di or dj); m = 0
        for _, _, i2, j2 in l:
            if (i2, j2) in took or used(i2, j2) or not good(i2, j2): continue
            took.add((i2, j2)); plot(i2, j2, w=2, v=n, fr=m); m += 1
        M['vs'].append([a, len(P)])
    rw = getattr(T, 'rw', 0); flat = lambda l: [z for x, y in l for z in (x - ox, y - oy)]
    M['trk'] = [flat(w['p']) for w in T.road if w['a'] in ('farm1', 'farm2')] if rw and M['vl'] else []   # 示範河谷原本沒畫的鄉路
    M['lanes'] = [flat(l) for l in T.lanes([(P[a]['c'][0] + ox, P[a]['c'][1] + oy) for a, _ in M['vs']])] if rw else []
    B = []; ci, cj = cell(tx, ty)
    for j in range(cj // 2 * 2 - 62, cj // 2 * 2 + 64, 2):
        for i in range(ci // 2 * 2 - 62, ci // 2 * 2 + 64, 2):
            f4 = [(i + a, j + b) for b in (0, 1) for a in (0, 1)]; f = [z for z in f4 if not used(*z)]
            for a, b, m in ([(i, j, 2)] if len(f) == 4 else [(a, b, 1) for a, b in f]):
                x, y = at(a * A + A * m // 2, b * A + A * m // 2); h = 143000 if m == 2 else 45000; X, Y = x + ox, y + oy
                if abs(x - tx) > 9000000 or abs(y - ty) > 6500000 or X < h * 2 or Y < h * 2 or X >= SX - h * 2 or Y >= SY - h * 2: continue
                p = [x + (u[0] * -h - v[0] * h) // 1024, y + (u[1] * -h - v[1] * h) // 1024, x + (u[0] * h - v[0] * h) // 1024, y + (u[1] * h - v[1] * h) // 1024, x + (u[0] * h + v[0] * h) // 1024, y + (u[1] * h + v[1] * h) // 1024, x + (-u[0] * h + v[0] * h) // 1024, y + (-u[1] * h + v[1] * h) // 1024]; H = []
                for e, g in ((x, y), *pts(p)):
                    r, z = rv(e, g), T.height(e + ox, g + oy)
                    if r and r[0] < 5000 or z < 1300: H = None; break
                    H.append(z)
                if not H or max(H) - min(H) > 15000 * m: continue
                rd = min([near(l, x, y, 260000) for l in M['roads']] + [260000]); B.append(dict(p=p, c=[x, y], w=3, o=[hyp(x - tx, y - ty) + h32(a, b, K + 405) % 140 * 1000 - (260000 - rd), a, b], h=max(0, H[0] - T.place['port']['z'] + 3000), sd=1, t=1, fr=0, a=4 * h * h // 1000000, ax=list(u), nb=[], open=1, g=[a, b, m]))
    B.sort(key=lambda q: q['o']); M['b0'] = len(P); P += B; return M

# ---------- 這個時候長什麼樣子 ----------
def kind(sp):
    """牆的種類：0 沒有、1 壕溝木柵、2 夯土牆、3 磚包的城牆、4 稜堡。"""
    f = lambda z: sp['w'][WALL.index(z)] == '1'; k = sp['k']
    if k < 1: return int(k == 0 and f('pali'))
    if k > 5: return 0
    if f('starf') and sp['own'] and 2 < k < 5: return 4
    if f('brickw') and sp['own'] and (f('gun') or sp['cap']) and k > 2: return 3
    return 2 if f('rammed') or f('brickw') else int(f('pali'))
def grow(T, k, f): return (T[k] * 1000 + (T[min(7, k + 1)] - T[k]) * (f * 7 // 10) + 500) // 1000
def plan(M, sp):
    """sp：k 面貌 −1 到 7、f 這個面貌過了千分之幾、w 城防那一串、own 有沒有國家、cap 是不是都城；ha 城有多大（十分之一公頃）、nv 城外幾個村子，沒有就照面貌給。"""
    P = M['plots']; N = len(P); n = M.get('n0', N); k = max(0, sp['k']); f = lambda z: sp['w'][WALL.index(z)] == '1'; st, use = [0] * N, [0] * N; tx, ty = M['town']; dist = lambda i, x, y: hyp(P[i]['c'][0] - x, P[i]['c'][1] - y); K = M['K']
    out = dict(st=st, use=use, town=[], hs=[], wall=None, plaza=30000 if k else 12000, hall=None, ways=[], moat=None, k=k, n=[0] * N, posts=[], roads=M['roads'], rdn=[1] * len(M['roads']), off=[0] * n + [1] * (N - n), bk=[], vil=[], ha=0, lanes=[], trk=[])
    if not n: return out
    out['lanes'] = (M.get('lanes') or [])[:sp.get('nv') or 0]; out['trk'] = M.get('trk') or []
    s0 = min(range(n), key=lambda i: (dist(i, tx, ty), i)); s0 = next((i for i in range(n) if inside(P[i]['p'], tx, ty)), s0)
    big = sp.get('ha'); lim = big * 1000 if big is not None else 0; wl = lim * (0, 100, 100, 82, 79, 50, 30, 30)[k] // 100
    if k > 4: wl = min(wl, 1200000)
    core = [i for i in range(n) if dist(i, tx, ty) < 1050000 or M['vl']]; top = sum(P[i]['a'] for i in core if P[i]['sd'] == P[s0]['sd']) * (60 if M['vl'] else 90) // 100; core = set(core)
    nT = 0 if sp['k'] < 1 else grow(TOWN, k, sp['f']) if big is None else 9999; nW = min(nT, IN[k]) if big is None else 0; got = 0; T = []  # 城鎮：從中心一塊接一塊往外長，不跳過，也不過河
    if nT:
        T, S = [s0], {s0}; got = P[s0]['a']
        if big is not None: nW = 1
        while len(T) < nT and (big is None or got < min(lim, top)):
            b = min(((dist(j, tx, ty) + (70000 if P[j]['h'] < 900 else 0) + P[j]['h'] // 40 - 45000 * sum(z in S for z in P[j]['nb']), j) for i in T for j in P[i]['nb'] if j not in S and P[j]['sd'] == P[s0]['sd'] and (big is None or j in core)), default=None)
            if not b: break
            S.add(b[1]); T.append(b[1]); got += P[b[1]]['a']
            if big is not None and got <= wl: nW = len(T)
    W = fill(T[:nW], P, n); al = fill(list(dict.fromkeys(W + T)), P, n)
    for i in W: st[i] = 1
    for i in al: st[i] = st[i] or 2
    out['town'] = al
    homes = ([dict(n='port', x=tx, y=ty, m=6)] if sp['k'] < 1 else []) + M['homes']; vil = []  # 村莊：散在自己那一帶；單獨的農家隔得更開
    for h in homes:
        l = sorted((q for q in ((dist(i, h['x'], h['y']) + h32(i, 7, K) % 60 * 1000, i) for i in range(n)) if not st[q[1]] and q[0] < 420000))[:min(h['m'], HAM[k])]
        for j, (_, i) in enumerate(l): st[i] = 3; vil.append((i, j, h))
    lone = []
    for _, i in sorted((h32(i, 11, K), i) for i in range(n)):
        if len(lone) >= LONE[k]: break
        if st[i] or P[i]['h'] < 700 or P[i]['a'] < 4000 or any(dist(j, *P[i]['c']) < 230000 for j in lone + [q[0] for q in vil]) or any(dist(j, *P[i]['c']) < 170000 for j in al): continue
        lone.append(i); st[i] = 4
    nF = 0 if sp['k'] < 0 or big is not None else grow(FLD, k, sp['f']) * n // 249
    for i, q in enumerate(P[:n]): use[i] = 5 if st[i] else (2 if q['t'] == 5 else q['t']) if q['fr'] < nF else 0
    if big is not None and sp['k'] >= 0:   # 照真實大小：城外剩下的地，從近到遠開墾
        l = sorted((q['fr'], i) for i, q in enumerate(P[:n]) if not st[i])
        for _, i in l[:len(l) * (92 if big >= 1000 and k < 6 else (12, 34, 62, 80, 88, 86, 70, 52)[k]) // 100]: use[i] = 2 if P[i]['t'] == 5 else P[i]['t']
    w = kind(sp); rim = outline([P[i]['p'] for i in W]) if W else []; on_rim = set(sides(rim)); core = push(simple(rim, 6000 if w == 1 else 15000), 4000) if rim else []; E = edges(core) if core else []; gates = []  # 城牆：牆裡那幾塊地的外圍
    if E:
        def hit(ax, ay, bx, by):
            for e in E:
                ex, ey = e['dx'] * e['l'] // 1024, e['dy'] * e['l'] // 1024; rx, ry = bx - ax, by - ay; q = rx * ey - ry * ex
                if not q: continue
                a, b = (e['x'] - ax) * ey - (e['y'] - ay) * ex, (e['x'] - ax) * ry - (e['y'] - ay) * rx; s = -1 if q < 0 else 1
                if 0 <= a * s <= q * s and 0 <= b * s <= q * s: t = clamp(b * s // max(1, q * s // e['l']), 13000, max(13000, e['l'] - 13000)); return (e['x'] + e['dx'] * t // 1024, e['y'] + e['dy'] * t // 1024, e['nx'], e['ny'])
            return None
        def add(g, d):
            if g and all(hyp(q[0] - g[0], q[1] - g[1]) > d for q in gates): gates.append(g)
        for r in M['roads']:
            for i in range(0, len(r) - 3, 2):
                if len(gates) < 4: add(hit(*r[i:i + 4]), 150000)
        u = M['u']
        for a, b in (u, (-u[0], -u[1]), (-u[1], u[0]), (u[1], -u[0])):
            if len(gates) < (4 if k > 2 else 2): add(hit(tx, ty, tx + a * 1500, ty + b * 1500), 170000)
        out['ways'] = [[tx, ty, g[0], g[1]] for g in gates]; cl = [trim(E, core, r) for r in M['roads']]; out['roads'], out['rdn'] = [z for l in cl for z in l], [len(l) for l in cl]; out['lanes'] = [z for l in out['lanes'] for z in trim(E, core, l)]; tow, star = [], []; far = lambda x, y, d: all(hyp(g[0] - x, g[1] - y) > d for g in gates)
        if w > 1:
            for i, e in enumerate(E):
                q = E[i - 1]; nx, ny = unit(q['nx'] + e['nx'], q['ny'] + e['ny'])
                if far(e['x'], e['y'], 16000): tow.append((e['x'], e['y'], nx, ny, 1))
                if f('bast') or w > 2:
                    m = e['l'] // 68000
                    for j in range(1, m + 1):
                        t = e['l'] * j // (m + 1); x, y = e['x'] + e['dx'] * t // 1024, e['y'] + e['dy'] * t // 1024
                        if far(x, y, 34000): tow.append((x, y, e['nx'], e['ny'], 0))
        if w == 4:
            for e in E:
                m = max(1, e['l'] // 190000)
                for j in range(m):
                    a, b = e['l'] * j // m, e['l'] * (j + 1) // m
                    for t, o in ((a, 34000), (a + 21000, 9000), (a + 21000, 0), (b - 21000, 0), (b - 21000, 9000)): star += [e['x'] + (e['dx'] * t + e['nx'] * o) // 1024, e['y'] + (e['dy'] * t + e['ny'] * o) // 1024]
        out['wall'] = dict(t=w, ring=core, gates=gates, tow=tow, star=star, barb=int(f('barb') and 1 < w < 4 and k > 1), hollow=int(f('hollow') and w == 3), gone=int(sp['k'] == 5), road=int(sp['k'] > 5 and (f('rammed') or f('brickw') or f('fortc'))), crew=3 if f('gun') else 2 if f('treb') else int(f('xbow')))
        if f('moatw') and w > 1 or w == 1: out['moat'] = push(core, 7000 if w == 1 else 52000 if w == 4 else 21000)
        if k >= 5:  # 沒有城牆以後的防守：砲台、鐵絲網、防空，擺在城外的路口
            for i, g in enumerate(gates):
                z = lambda o, a: (g[0] + (g[2] * o - g[3] * a) // 1024, g[1] + (g[3] * o + g[2] * a) // 1024, g[2], g[3])
                if f('fortc') and k < 7: out['posts'].append(('fort', *z(150000, 60000)))
                if f('wire') and k == 5: out['posts'].append(('wire', *z(230000, -30000)))
                if f('shelt') and i < 2: out['posts'].append(('shelt', *z(-60000, 24000)))
                if f('samx') and k > 5 and not i: out['posts'].append(('sam', *z(320000, 90000)))
    hs, G, B = out['hs'], 60000, {}; roads = out['roads']  # 房子
    def clash(x, y, r): a, b = x // G, y // G; return any((q[0] - x) ** 2 + (q[1] - y) ** 2 < r * r for i in (-1, 0, 1) for j in (-1, 0, 1) for q in B.get((a + i, b + j), ()))
    def put(x, y, dx, dy, kd, i): hs.append((x, y, dx, dy, kd, i)); out['n'][i] += 1; B.setdefault((x // G, y // G), []).append((x, y))
    def free(x, y, r): return all(near(l, x, y, r + 1) > r for l in roads) and all(near(l, x, y, r + 1) > r for l in out['ways'])
    def room(i, x, y, m): return inside(P[i]['p'], x, y) and all(seg(x, y, *e) >= m + (0 if not w else (20000 if w == 4 else 12000) if e in on_rim else OUT[w] if e[2:] + e[:2] in on_rim else 0) for e in sides(P[i]['p']))
    if sp['k'] >= 1:
        out['hall'] = [tx, ty - out['plaza'] - 6000]; kd = (0, 1, 2, 2, 2, 4, 6, 7)[k]
        for at9, i in enumerate(al):
            q = P[i]; ax, ay = q['ax'] if M['vl'] else M['u']; big9 = k > 5 and (st[i] == 1 or h32(i, 3, K) % 3 != 0); k1 = (kd if big9 else 4) if k > 5 else 3 if 2 < k < 5 and dist(i, tx, ty) < 170000 else kd
            if k == 5 and st[i] == 2 and h32(i, 5, K) % 4 == 0: k1 = 5
            px, py, bk = LOT[k1]
            if big is not None and k < 5 and at9 > 13: px, py, bk = px * 14 // 10, py * 13 // 10, bk * 13 // 10   # 大城外圈是院子和園子，沒有街上那麼擠
            wt = wetland(M, q['c'], 260000); ln = [] if M['vl'] else bylane(out, q['c'], 260000); nx, ny = 260000 // px, 260000 // py; sx, sy = h32(i, 21, K) % 1000 * (px // 1000), h32(i, 22, K) % 1000 * (py // 1000); wide = 12000 if k1 > 4 else 0; mg = 15000 if k1 > 4 else 5500; r = 15000 if k1 > 4 else 7500
            for b in range(-ny, ny + 1):
                for s in (0, 1) if bk else (0,):
                    for a in range(-nx, nx + 1):
                        X, Y = a * px + sx, b * py + sy + s * bk; x, y = q['c'][0] + (ax * X - ay * Y) // 1024, q['c'][1] + (ay * X + ax * Y) // 1024; e = h32(a + 40 * b, i * 2 + s, K + 31)
                        if e % 100 < 7 or hyp(x - tx, y - ty) < out['plaza'] + 5000 + wide or hyp(x - out['hall'][0], y - out['hall'][1]) < 14000 + wide or not room(i, x, y, mg) or not dry(wt, x, y, 9000) or not clear9(ln, x, y, r) or not free(x, y, r): continue
                        g = 1 if s or not bk and b & 1 else -1; put(x, y, -ay * g, ax * g, 2 if k1 == 3 and e % 5 == 0 else k1, i)
    vk = (0, 1, 1, 2, 2, 2, 4, 7)[k]
    def farmhouse(i, m, gap, cx, cy, clear):
        q = P[i]; p = q['p']; x0, x1, y0, y1 = min(p[::2]), max(p[::2]), min(p[1::2]), max(p[1::2]); g = 0; wt = wetland(M, q['c'], 260000); ln = [] if M['vl'] else bylane(out, q['c'], 260000)
        for t in range(40):
            if g >= m: break
            x, y = x0 + (x1 - x0) * (h32(t, i, K + 41) % 1000) // 1000, y0 + (y1 - y0) * (h32(t, i, K + 42) % 1000) // 1000
            if clear and hyp(x - cx, y - cy) < clear or not room(i, x, y, 8000) or not dry(wt, x, y, 9000) or not clear9(ln, x, y, 8500) or not free(x, y, 8500) or clash(x, y, gap): continue
            dx, dy = unit(cx - x, cy - y) if clear else q['ax'] if h32(t, i, K + 43) & 1 else (-q['ax'][1], q['ax'][0]); put(x, y, dx, dy, vk, i); g += 1
    for i, j, h in vil: farmhouse(i, 7 if j < 1 else 5 if j < 3 else 2 + h32(i, 51, K) % 3, 17000 if j < 3 else 24000, h['x'], h['y'], 34000)
    for i in lone: farmhouse(i, 1 + h32(i, 52, K) % 3, 16000, 0, 0, 0)
    out['ha'] = got; return outer(M, sp, out, lim - got) if N > n and big is not None else out
PARK = (0, 0, 2, 4, 4, 6, 12, 30); FV = (1, 6, 14, 20, 23, 23, 18, 15); HV = (6, 14, 34, 48, 60, 62, 60, 46)   # 街區裡百分之幾是空地、一個村子開幾塊田、幾間房子
def outer(M, sp, out, rest):
    """老城裝不下的，一個街區一個街區往外蓋；城外的村子照人口開到第幾個。街區裡的房子太多，要看的時候才用 houses() 排。"""
    P = M['plots']; K, k = M['K'], out['k']; st, use, off = out['st'], out['use'], out['off']; act = set()
    if sp['k'] > 0:
        for i in range(M['b0'], len(P)):
            if rest <= 0: break
            a, b, m = P[i]['g']; pk = h32(i, 71, K) % 100 < PARK[k]; st[i] = 0 if pk else 2; use[i] = 4 if pk else 5; off[i] = 0; out['bk'].append(i); rest -= P[i]['a']; out['ha'] += P[i]['a']; act |= {(a + x, b + y) for x in range(m) for y in range(m)}
    for n, (a, b) in enumerate(M['vs'][:sp.get('nv') or 0]):
        q = P[a]
        if tuple(q['g'][:2]) in act: continue
        st[a] = 3; use[a] = 5; off[a] = 0; mart = int(k > 1 and n % 12 == 1); out['vil'].append([a, mart])
        for i in range(a + 1, b):
            if P[i]['fr'] < FV[k] and tuple(P[i]['g'][:2]) not in act: use[i] = P[i]['t']; off[i] = 0
        hamlet(M, out, a, n, mart)
    if sp['k'] > 0:   # 大城要很多田養：近郊一塊接一塊，直到夠了或遇到村子
        need = min(120, max(0, out['ha'] - 1000000) * (0, 3, 4, 4, 3, 1, 0, 0)[k] // 81796); busy = act | {tuple(P[i]['g'][:2]) for i in range(M['n0'], M['b0']) if not off[i]}
        for i in range(M['b0'] + len(out['bk']), len(P)):
            if need < 1: break
            a, b, m = P[i]['g']
            if m < 2 or any((a + x, b + y) in busy for x in (0, 1) for y in (0, 1)): continue
            e = h32(i, 74, K) % 100; use[i] = 1 if e < 60 else 2 if e < 82 else 3; off[i] = 0; need -= 1
    return out
def wetland(M, c, lim):
    """離 c 不到 lim 的河段。房子不蓋在河裡，也不貼著水。"""
    return [g for g in M.get('rv') or () if seg(c[0], c[1], *g[:4]) < lim + g[4]]
def bylane(out, c, lim): return [l for l in out['trk'] + out['lanes'] if near(l, c[0], c[1], lim + 1) <= lim]
def clear9(L, x, y, r): return all(near(l, x, y, r + 1) > r for l in L)
def dry(L, x, y, r): return all(seg(x, y, *g[:4]) >= g[4] + r for g in L)
def hamlet(M, out, i, n, mart):
    """一個村子的房子：從中間一間一間往外添。每十二個村子有一個是市鎮，中間多一條街。"""
    q = M['plots'][i]; K, k = M['K'], out['k']; cx, cy = q['c']; S = sides(q['p']); rl = [l for l in M['roads'] if near(l, cx, cy, 160001) <= 160000] + bylane(out, q['c'], 160000); B = []; gap = (11, 12, 13, 14, 14, 14, 16, 18)[k] * 1000; ax, ay = q['ax']; vk = (0, 1, 1, 2, 2, 2, 4, 4)[k]; wt = wetland(M, q['c'], 160000)
    ok = lambda x, y, r: inside(q['p'], x, y) and dry(wt, x, y, 9000) and all(seg(x, y, *e) >= 7000 for e in S) and all(near(l, x, y, 8501) > 8500 for l in rl) and all((a - x) ** 2 + (b - y) ** 2 >= r * r for a, b in B)
    def put(x, y, dx, dy, kd): out['hs'].append((x, y, dx, dy, kd, i)); out['n'][i] += 1; B.append((x, y))
    if mart:
        for a in range(-7, 8):
            for g in (-1, 1):
                X, Y = a * 8200, g * 8000; x, y = cx + (ax * X - ay * Y) // 1024, cy + (ay * X + ax * Y) // 1024
                if ok(x, y, 7000): put(x, y, ay * g, -ax * g, 3 if k < 5 else 4)
    m = HV[k] * (60 + h32(i, 53, K) % 81) // 100 + len(B); t = 0
    while len(B) < m and t < 4 * HV[k] + 40:
        r = gap * math.isqrt(t * 256) // 40; dx, dy = unit(h32(t, i, K + 44) % 2001 - 1000, h32(t, i, K + 45) % 2001 - 1000); x, y = cx + dx * r // 1024, cy + dy * r // 1024
        if ok(x, y, gap): dx, dy = (ax, ay) if h32(t, i, K + 46) % 3 else (-ay, ax); put(x, y, dx, dy, vk)
        t += 1
def houses(M, out, i):
    """第 i 塊街區裡的房子，現排。"""
    q = M['plots'][i]; K, k = M['K'], out['k']; e = h32(i, 71, K) % 100
    if e < PARK[k]: return []
    e = h32(i, 72, K) % 100; far = hyp(q['c'][0] - M['town'][0], q['c'][1] - M['town'][1]) > 2200000; k1 = (3 if e < 22 else 2) if k < 5 else (5 if e < 24 else 4) if k == 5 else (4 if far and e < 36 else 5 if far and e < 50 else 6) if k == 6 else 7
    px, py, bk = {2: (17000, 35000, 15500), 3: (9000, 30000, 12000), 4: (15000, 32000, 13500)}.get(k1) or LOT[k1]; h = 143000 if q['g'][2] == 2 else 45000; mg = 15000 if k1 > 4 else 7000; ax, ay = M['u']; cx, cy = q['c']; rl = [l for l in M['roads'] if near(l, cx, cy, 230001) <= 230000] + bylane(out, q['c'], 230000); wt = wetland(M, q['c'], 230000); o = []; r = 15000 if k1 > 4 else 8000; b = 0; Y = mg - h
    while Y + bk <= h - mg:
        for s in (0, 1) if bk else (0,):
            X = mg - h; a = 0
            while X <= h - mg:
                y9 = Y + s * bk; x, y = cx + (ax * X - ay * y9) // 1024, cy + (ay * X + ax * y9) // 1024; X += px; a += 1
                if h32(a + 60 * b, i * 2 + s, K + 73) % 100 < 7 or not dry(wt, x, y, 14000) or not all(near(l, x, y, r + 1) > r for l in rl): continue
                g = 1 if s or not bk and b & 1 else -1; o.append((x, y, -ay * g, ax * g, k1, i))
        Y += py; b += 1
    return o
def fill(l, P, n):
    """四面都被圍住的地也算進來。"""
    S = set(l); l = list(l)
    for i in range(n):
        if i not in S and not P[i]['open'] and P[i]['nb'] and all(j in S for j in P[i]['nb']): l.append(i)
    return l


# ---------- 墓地 ----------
YARD = ('cairn', 'jar', 'row', 'tower', 'mound', 'church', 'stele', 'stone', 'sky', 'cliff', 'tree')   # 外面看得到的幾種。葬在屋裡的、不留記號的，不在這裡
SPC = dict(cairn=(13000, 14000, 5000), jar=(5200, 6400, 1400), row=(3600, 5200, 200), tower=(26000, 26000, 0), mound=(10500, 12500, 2600), church=(3400, 5000, 500), stele=(7600, 9000, 900), stone=(3000, 4600, 200), sky=(1, 1, 0), cliff=(9000, 9000, 1500), tree=(9000, 9000, 1800))   # 左右隔多遠、前後隔多遠、歪多少
TOMB = (5, 16, 40, 70, 80, 110, 90, 60)          # 看得到幾座，照面貌
def tombs(M, sp, o, kind, big):
    """墓地在哪一塊、每一座在哪裡。城外、離路不遠、地勢高一點，不佔城和村子。
    回傳 i 哪一塊地（沒有是 -1）、g 每一座 (x, y, 朝向, 朝向, 大小百分之幾)、big 當家的大墓 (哪一塊, x, y) 或 None。只看資料和雜湊，不抽籤。"""
    P = M['plots']; n = len(P); K = M['K']; tx, ty = M['town']; r = dict(k=kind, i=-1, g=[], big=None); k = max(0, sp['k'])
    def pick(want, need, skip):
        for l9 in (range(M.get('n0', n)), range(M.get('b0', n), n)):   # 先找原本的地塊；全蓋滿了才用還沒蓋的街區
            best = None
            for i in l9:
                q = P[i]
                if o['st'][i] or i in skip or q['a'] < need or q['h'] < 1500 or q['sd'] != P[s0]['sd']: continue
                d = hyp(q['c'][0] - tx, q['c'][1] - ty); rd = min([near(l, *q['c'], 260000) for l in o['roads']] + [260000]); z = abs(d - want) // 400 + rd // 700 - min(q['h'], 40000) // 160 + (0 if o['use'][i] in (0, 4) else 160) + h32(i, 61, K) % 60
                if best is None or (z, i) < best: best = (z, i)
            if best: return best[1]
        return -1
    if not n: return r
    s0 = min(range(M.get('n0', n)), key=lambda i: (hyp(P[i]['c'][0] - tx, P[i]['c'][1] - ty), i)); edge = max([hyp(P[i]['c'][0] - tx, P[i]['c'][1] - ty) for i in o['town'] + o.get('bk', [])] + [60000])
    if kind in YARD:
        i = pick(edge + (60000 if kind == 'church' else 420000 if kind in ('sky', 'cliff') else 190000), 2500, ()); r['i'] = i
        if i >= 0:
            if o.get('off'): o['off'][i] = 0
            q = P[i]; p = q['p']; ax, ay = q['ax']; px, py, jt = SPC[kind]; cx, cy = q['c']; m = 6500; cap = 1 if kind == 'sky' else 1 + (k > 5) + (k > 6) if kind == 'tower' else min(7, TOMB[k]) if kind == 'cliff' else TOMB[k]
            fine = lambda x, y, w: inside(p, x, y) and all(seg(x, y, *e) >= w for e in sides(p)) and all(near(l, x, y, 9001) > 9000 for l in o['roads'])
            if kind == 'sky': r['g'] = [(cx, cy, ax, ay, 100)]
            else:
                c = []
                for b in range(-24, 25):
                    for a in range(-24, 25):
                        X, Y = a * px, b * py; x, y = cx + (ax * X - ay * Y) // 1024, cy + (ay * X + ax * Y) // 1024
                        if jt: x += h32(a + 50 * b, 62, K) % (2 * jt + 1) - jt; y += h32(a + 50 * b, 63, K) % (2 * jt + 1) - jt
                        if a * a * px * px + b * b * py * py < 130000 ** 2 and fine(x, y, m): c.append((a * a * px // 1000 * px + b * b * py // 1000 * py, b, a, x, y))
                c.sort(); r['g'] = [(x, y, -ay, ax, 82 + h32(a + 50 * b, 64, K) % 37) for _, b, a, x, y in c[:cap]]
    if big:
        i = pick(edge + 620000, 9000, (r['i'],))
        if i >= 0:
            r['big'] = (i, *P[i]['c'])
            if o.get('off'): o['off'][i] = 0
    return r
YNAME = dict(cairn='石堆', jar='放甕的山坡', row='公墓', tower='骨灰塔', mound='祖墳', church='廟邊的墓園', stele='路邊的墓碑', stone='白石墓園', sky='山頂的平台', cliff='放船棺的地方', tree='樹葬林')


CH = '柳石楊李白青高下大小東西南北新舊長橋井松竹梅槐桃馬牛羊鹿泉沙'; NV = '村莊屯塘坪寮埔灣'
def vname(M, n, mart=0):
    """第 n 個村子叫什麼：照編號固定，不隨年份改；市鎮的字尾是鎮。"""
    a, b = CH[h32(n, 5, M['K'] + 81) % len(CH)], CH[h32(n, 9, M['K'] + 81) % len(CH)]; return a + ('' if a == b else b) + ('鎮' if mart else NV[h32(n, 3, M['K'] + 81) % len(NV)])
def title(P, i):
    """第 i 塊地是什麼。"""
    if i in P.get('bk', ()): return ('園子', '公園')[P['k'] > 4] if not P['st'][i] else '城外的街' if P['k'] < 5 else '街區'
    return ('草屋', '夯土屋', '城裡的街坊', '城裡的街坊', '城裡的街坊', '工人街', '住宅區', '生態社區')[P['k']] if P['st'][i] == 1 else ('', '', '城外的街', '村莊', '單獨的農家')[P['st'][i]] or ('荒地', '稻田', '菜地', '休耕', '林地')[P['use'][i]]
NAMES = ('草屋', '夯土屋', '農家', '店鋪', '磚房', '廠房', '樓房', '生態住宅')
def words(o):
    """城防現在是什麼，一句話。"""
    w = o['wall']; l = []
    if not w or not w['t'] and not w['road']: return ''
    if w['t']: l.append(('', '壕溝和木柵', '夯土牆', '磚包的城牆', '稜堡')[w['t']] + ('，拆了一半' if w['gone'] else ''))
    else: l.append('城牆拆了，改成環城路')
    if w['t'] > 1 and o['moat']: l.append('護城河')
    if any(not q[4] for q in w['tow']): l.append('馬面')
    if w['barb']: l.append('甕城')
    if w['hollow']: l.append('空心敵台')
    return '、'.join(l + [n for k, n in (('fort', '砲台'), ('wire', '鐵絲網'), ('shelt', '防空洞'), ('sam', '防空飛彈')) if any(q[0] == k for q in o['posts'])])

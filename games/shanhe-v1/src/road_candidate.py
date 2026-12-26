"""道路和水路：哪裡有路、誰修的、現在還能不能走。

地圖上 664 條縣和縣之間的路線，從公元前四千年算到三千年，每十年一步。只讀地圖的資料，不寫回去。

想法只有三條：
1. 路有兩層。路面壞得快，沒有人修，幾年就長草；路基壞得慢。普通的路基幾十年就平了，
   花大錢夯得又寬又厚的路基，兩千年後還看得出來。秦直道就是這樣留下來的。
2. 路要人做，也要人養。每一縣每年只拿得出一定的工，先養舊的，剩下的才修新的。
   國家垮了、兩國交界、剛受過大災，養路的人就不夠。
3. 用什麼路只看當地會什麼、有沒有國家、雨多不多，不看公元幾年。

數字的單位：工＝一個人做一天。史料和假設寫在 docs/map/ROAD_RULES.md。
全部整數，只用標準函式庫。網頁版 page/road_core.js 逐函式對應，tests/test_road.py 比對兩邊。
"""
from . import world_candidate as X
d2, isqrt = X.d2, __import__('math').isqrt

STEP, ONE = 10, 1000000
#            路寬 修一公里 養一公里 路面 路基   一天走 運一噸一公里
#            公尺 要幾個工 一年幾工 撐幾年剩一半 幾公里 要幾公克糧
KIND = (dict(k='none',   n='沒有路',   w=0,  b=0,     u=0,   t=1,  d=1,   v=12,  c=14000),
        dict(k='path',   n='小徑',     w=1,  b=0,     u=0,   t=20, d=30,  v=18,  c=9000),
        dict(k='cart',   n='車路',     w=4,  b=400,   u=25,  t=3,  d=15,  v=22,  c=4600),
        dict(k='great',  n='夯土大道', w=12, b=6000,  u=60,  t=8,  d=80,  v=30,  c=3700),
        dict(k='stone',  n='石板路',   w=6,  b=30000, u=40,  t=60, d=600, v=32,  c=3300),
        dict(k='gravel', n='碎石路',   w=7,  b=4000,  u=90,  t=6,  d=100, v=45,  c=2200),
        dict(k='paved',  n='柏油路',   w=9,  b=3000,  u=30,  t=12, d=60,  v=500, c=450),
        dict(k='motor',  n='高速公路', w=25, b=30000, u=120, t=15, d=120, v=800, c=300))
THICK = {3: dict(n='直道', w=22, b=100000, d=1500), 4: dict(n='厚石大道', w=8, b=90000, d=1600)}   # 花大錢的那一種
RAIL = (None, dict(k='rail', n='鐵路', b=15000, u=300, t=10, v=400, c=180), dict(k='hsr', n='高速鐵路', b=60000, u=500, t=12, v=2400, c=180))
CANAL = dict(k='canal', n='運河', w=30, b=60000, u=3000, t=12, v=30, c=600)
TER = (100, 160, 320)            # 平地、丘陵、山地，工要乘幾倍（百分比）
WET = (0, 2, 6)                  # 雨多的地方：路面壞得快，也比較常鋪石頭
P2 = tuple(int(65536 * 2 ** (-i / 1024) + .5) for i in range(1024))
G24 = tuple(int(1000 * 2 ** ((i - 60) / 24) + .5) for i in range(160))
#  每個大人每年為大路出幾分之一天的工（千分比）：沒有國家；有國家時照面貌 0 到 7。蒸汽以後有機器，一個人抵很多人
DAYS0, DAYS = 40, (60, 120, 200, 250, 250, 1200, 9000, 15000)
TECH = ('wheel', 'iron', 'road', 'brick', 'rammed', 'canal', 'mill', 'rail', 'engine', 'concrete', 'hsr', 'canoe', 'sail', 'ship', 'steams', 'cont', 'horse')
LOG = ('path', 'cart', 'great', 'stone', 'gravel', 'paved', 'motor', 'thick', 'rail', 'hsr', 'canal', 'bad', 'back', 'gone', 'silt', 'norail')


def fade(v, yrs, half):
    """過了 yrs 年還剩多少；half 年剩一半。"""
    n = yrs * 1024 // max(1, half); return 0 if n >= 1024 * 20 else v * P2[n % 1024] // 65536 // 2 ** (n // 1024)


class Roads:
    def __init__(s, w, way=None):
        """way 是 page/way.json 的 l：每條路照真的高低怎麼走、幾公里、多難修。沒有給就照兩縣的地勢估。"""
        s.w = w; s.Y = w.Y; s.n = w.n; P = w.D['P']; H = w.H; k = w.R['k']; s.E = []; s.nb = [[] for _ in range(s.n)]
        s.trunk = set()
        for t in w.D['T']:
            if not t['s']:
                for a, b in zip(t['id'], t['id'][1:]): s.trunk.add((min(a, b) - 1, max(a, b) - 1))
        s.ru = [s.rough(c) for c in range(s.n)]; s.wet = [int(P[c]['y'] in WET) for c in range(s.n)]
        for i, r in enumerate(H['road']):
            a, b = r[0], r[1]; m = 0; cs = k[a] + k[b]
            for j in range(2, len(r) - 3, 2): dx = (r[j + 2] - r[j]) * 16 * cs // 131072; dy = (r[j + 3] - r[j + 1]) * 16; m += isqrt(dx * dx + dy * dy)
            s.E.append(dict(i=i, a=a, b=b, km=max(1, m * 1223 * 12 // 160000), f=TER[max(s.ru[a], s.ru[b])] // 1, wet=int(s.wet[a] or s.wet[b]), tr=int((min(a, b), max(a, b)) in s.trunk), up=0, st=0))
            if way: s.E[i].update(km=max(1, way[i][0]), f=way[i][1], up=way[i][2], st=way[i][3])
            s.nb[a].append(i); s.nb[b].append(i)
        base = lambda c: P[c]['p'] or 60
        s.order = sorted(range(len(s.E)), key=lambda i: (-s.E[i]['tr'], -(base(s.E[i]['a']) + base(s.E[i]['b'])), i))
        s.adj = sorted({(min(e[0], e[1]) - 1, max(e[0], e[1]) - 1) for e in w.D['C'] if e[0] > 0 and e[1] > 0}); s.coast = sorted({max(e[0], e[1]) - 1 for e in w.D['C'] if min(e[0], e[1]) < 1})
        s.water(); s.seen(); s.run()

    # ---------- 不會變的東西 ----------
    def rough(s, c):
        """地勢多崎嶇：隔壁兩格平均差幾公尺。0 平地、1 丘陵、2 山地。"""
        g = s.w.R['g'][c]; h = [d2(g, i) - 2500 for i in range(0, 270, 2)]; t = n = 0
        for r in range(2, 7):
            for q in range(3, 11):
                a, b = h[r * 15 + q], h[r * 15 + q + 1]
                if a > -3 and b > -3: t += abs(a - b); n += 1
        m = t // n if n else 0; return 0 if m < 70 else 1 if m < 230 else 2
    def far(s, a, b):
        """兩縣主聚落直線幾公里。"""
        x, y = s.w.H['site'][a][:2]; u, v = s.w.H['site'][b][:2]; dx = (x - u) * 16 * (s.w.R['k'][a] + s.w.R['k'][b]) // 131072; dy = (y - v) * 16; return max(1, isqrt(dx * dx + dy * dy) * 1223 // 16000)
    def water(s):
        """天生的水路：大河一站一站，和海邊的港。河從下游往上游記。"""
        s.RV, s.SEA = [], []; seen = set()
        for i, r in enumerate(s.w.Z['riv']):
            for a, b in zip(r[2], r[2][1:]):
                if (a, b) not in seen and (b, a) not in seen and s.far(a, b) < 1100: seen.add((a, b)); s.RV.append((a, b, s.far(a, b) * 14 // 10, i))
        co = s.coast; got = set()
        for a in co:
            l = sorted((s.far(a, b), b) for b in co if b != a and s.far(a, b) < 900)[:6]
            for d, b in l:
                if (min(a, b), max(a, b)) not in got: got.add((min(a, b), max(a, b))); s.SEA.append((min(a, b), max(a, b), d * 12 // 10))
        s.SEA.sort()

    # ---------- 每一段年代，各縣的條件 ----------
    def seen(s):
        w = s.w; Q = len(s.Y); s.look = [[w.look(c, y) for c in range(s.n)] for y in s.Y]; s.own = [[w.own(c, y) for c in range(s.n)] for y in s.Y]
        s.has = {t: [[int(w.on(t, c, y)) for c in range(s.n)] for y in s.Y] for t in TECH}
        F, pi, gr = w.C['F'], w.C['pi'], w.E['gr']; s.folk = [[max(1, (w.D['P'][c]['p'] or 60) * pi[F[c]][q] // 1000 * G24[min(159, ord(gr[c][q]))] // 1000 * w.lift(c, s.Y[q]) // 1000) for c in range(s.n)] for q in range(Q)]   # 千人
        s.size = [{g: o.count(g) for g in set(o)} for o in s.own]; s.T = []; s.TQ = []
        for q in range(Q):
            y = s.Y[q]; e = s.Y[q + 1] if q + 1 < Q else y + 1
            while y < e: s.T.append(y); s.TQ.append(q); y += STEP
        ix = {}; s.hit = {}
        for c in range(s.n):
            for i, j in w.by[c]:
                e = w.Z['ev'][i]
                if w.kind[e['k']] == 'plague' or not s.Y[0] <= e['y']: continue
                b = min(900, d2(e['h'], j + 7))
                if b >= 30: t = s.tick(e['y']); s.hit[t, c] = max(s.hit.get((t, c), 0), b)
    def tick(s, y):
        lo, hi = 0, len(s.T) - 1
        while lo < hi:
            m = (lo + hi + 1) // 2
            if s.T[m] <= y: lo = m
            else: hi = m - 1
        return lo
    def both(s, t, e, q): h = s.has[t][q]; return h[e['a']] and h[e['b']]
    def want(s, e, q):
        """這兩縣現在會想要哪一種路。"""
        a, b = e['a'], e['b']; lo = min(s.look[q][a], s.look[q][b]); g = s.own[q][a]; same = g and g == s.own[q][b]
        if lo < 0: return 0
        if lo >= 6 and s.both('engine', e, q): return 7 if s.both('concrete', e, q) and (e['tr'] or min(s.folk[q][a], s.folk[q][b]) >= 4000) else 6
        if lo >= 5 and s.both('mill', e, q): return 5
        if lo >= 1 and same and s.both('rammed', e, q) and (lo >= 2 or s.size[q][g] >= 12): return 4 if e['wet'] and lo >= 3 and s.both('brick', e, q) else 3
        if lo >= 1 and s.both('wheel', e, q): return 2
        return 1
    def railwant(s, e, q):
        lo = min(s.look[q][e['a']], s.look[q][e['b']]); p = min(s.folk[q][e['a']], s.folk[q][e['b']])
        if lo >= 6 and s.both('hsr', e, q) and (e['tr'] or p >= 8000): return 2
        return int(lo >= 5 and bool(s.both('rail', e, q)) and (e['tr'] or p >= 300))
    def spec(s, k, z): return dict(KIND[k], **THICK[k]) if z and k in THICK else KIND[k]
    def build(s, e, k, z, old=0, q=None):
        """修這一段要幾個工。舊路基還在，可以省下大半；沒有鐵鍬鐵鎬，多花六成。"""
        return s.spec(k, z)['b'] * e['km'] * e['f'] // 100 * (1000 - old * 6 // 10) // 1000 * (100 if q is None or s.both('iron', e, q) else 160) // 100
    def life(s, e, h, y=None):
        """路撐幾年：濕的地方短。改過氣候的話，雨多就壞得快，雨少就壞得慢（w.clim 是改過的氣候，沒改就沒有）"""
        v = h * (75 if e['wet'] else 130) // 100; K = getattr(s.w, 'clim', None)
        return max(1, v if y is None or not K or not K.L else v * 2000 // (1000 + (K.edit(e['a'], y)[1] + K.edit(e['b'], y)[1]) // 2))

    # ---------- 一步十年 ----------
    def run(s):
        m = len(s.E); K, Zk, T, B, W, R, RT, M = [0] * m, [0] * m, [0] * m, [0] * m, [0] * m, [0] * m, [0] * m, [0] * m; bad = [0] * m; s.log = [[] for _ in s.E]; s.S = []; s.big = []; done = {}; s.CN = []; pq = -1
        for i, y in enumerate(s.T):
            q = s.TQ[i]; L = (s.T[i + 1] if i + 1 < len(s.T) else y + 1) - y; lk, ow, fk = s.look[q], s.own[q], s.folk[q]; left = [0] * s.n
            for c in range(s.n):
                left[c] = fk[c] * (DAYS[max(0, lk[c])] if ow[c] else DAYS0) // 2      # 千人的一半是大人，乘千分之幾天，剛好是工
                if s.hit.get((i, c), 0) >= 150: left[c] //= 2
            if q != pq:
                for g in sorted({x for x in ow if x}): s.grand(g, q, y, K, Zk, T, B, bad, done)
                pq = q
            wt = [s.want(e, q) for e in s.E]
            for j in s.order:      # 先養舊的
                e = s.E[j]; a, b = e['a'], e['b']
                if K[j] < 2: M[j] = 1000 if K[j] else 0; continue
                need = max(1, s.spec(K[j], Zk[j])['u'] * e['km'] * e['f'] // 100); h = need // 2; x, z = min(h, left[a]), min(need - h, left[b]); left[a] -= x; left[b] -= z; v = (x + z) * 1000 // need
                if K[j] >= 3 and not (ow[a] and ow[a] == ow[b]): v = min(v, 200 if not ow[a] or not ow[b] else 300 if K[j] < 5 else 1000)
                M[j] = v
            for j, e in enumerate(s.E):      # 路面和路基在裡面放大一千倍算，慢慢壞的路基才不會被四捨五入吃掉
                a, b = e['a'], e['b']; k = K[j]; d = max(s.hit.get((i, a), 0), s.hit.get((i, b), 0)); rk = s.railwant(e, q)
                if R[j]:
                    if ow[a] and ow[b] and min(lk[a], lk[b]) >= 5: RT[j] = min(1000, RT[j] + 40 * L); RT[j] -= RT[j] * d // 2000
                    else: RT[j] = fade(RT[j], L, RAIL[R[j]]['t'])
                    if RT[j] < 200: R[j] = 0; RT[j] = 0; s.log[j].append((y, 'norail', 0))
                if rk > R[j] and ow[a] and ow[b]: R[j] = rk; RT[j] = 1000; s.log[j].append((y, ('', 'rail', 'hsr')[rk], RAIL[rk]['b'] * e['km'] * e['f'] // 100))
                if k:
                    p = s.spec(k, Zk[j]); v = M[j]
                    T[j] = min(ONE, T[j] + 30000 * L) if v >= 900 else fade(T[j], L * (1000 - v), s.life(e, p['t'], y) * 1000)
                    B[j] = min(ONE, B[j] + 3000 * L) if v >= 900 else fade(B[j], L * (1000 - v), s.life(e, p['d'], y) * 1000)
                    if k > 1: T[j] -= T[j] * d // 1500
                    if k > 1 and T[j] < 250000 and not bad[j]: bad[j] = 1; s.log[j].append((y, 'bad', v))
                    elif bad[j] and T[j] >= 700000: bad[j] = 0; s.log[j].append((y, 'back', 0))
                    if k > 1 and T[j] < 60000 and (B[j] < 120000 or wt[j] < 2): K[j] = 1 if wt[j] else 0; T[j] = 500000; Zk[j] = 0; B[j] = 0; bad[j] = 0; W[j] = 0; s.log[j].append((y, 'gone', 0)); continue
                if not wt[j]:
                    if K[j] == 1: K[j] = T[j] = B[j] = 0
                    continue
                if not K[j]: K[j] = 1; T[j] = 600000; s.log[j].append((y, 'path', 0))
            for j in s.order:      # 有剩的工才修新的
                e = s.E[j]; a, b = e['a'], e['b']; k = K[j]
                if wt[j] < 2 or k >= wt[j] and T[j] >= 500000: continue
                up = max(wt[j], k); z = Zk[j] if up == k else 0; t0, b0 = T[j] // 1000, B[j] // 1000
                cost = max(1, s.build(e, up, z, b0, q) if up > k else s.build(e, k, z, 0, q) * (1000 - t0) // 1000 * (1000 - b0 * 8 // 10) // 1000 * 35 // 100); x, v = min(left[a], cost), min(left[b], cost)
                left[a] -= x; left[b] -= v; W[j] += (x + v) * L
                if W[j] < cost: continue
                W[j] = 0; T[j] = ONE; was = bad[j]; bad[j] = 0
                if up > k: K[j] = up; Zk[j] = z; B[j] = ONE; s.log[j].append((y, KIND[up]['k'], cost))
                else:
                    B[j] = min(ONE, B[j] + 400000)
                    if was: s.log[j].append((y, 'back', cost))
            s.ditch(i, y, L, q)
            s.S.append((K[:], Zk[:], [x // 1000 for x in T], [x // 1000 for x in B], M[:], R[:], RT[:]))
    def realm(s, g, q): return [c for c in range(s.n) if s.own[q][c] == g]
    def reach(s, g, q, src):
        """國境裡，從 src 沿著路線走，每一縣最近幾公里、從哪一條來。"""
        ow = s.own[q]; D, V, fr, todo = {src: 0}, set(), {}, {src}
        while todo:
            c = min(todo, key=lambda x: (D[x], x)); todo.discard(c); V.add(c)
            for i in s.nb[c]:
                e = s.E[i]; o = e['a'] + e['b'] - c
                if ow[o] != g or o in V: continue
                d = D[c] + e['km'] * e['f'] // 100
                if o not in D or d < D[o]: D[o] = d; fr[o] = i; todo.add(o)
        return D, fr
    def path(s, fr, src, c):
        o = []
        while c != src: i = fr[c]; o.append(i); c = s.E[i]['a'] + s.E[i]['b'] - c
        return o[::-1]
    def grand(s, g, q, y, K, Zk, T, B, bad, done):
        """大國剛站穩，從都城往最遠的邊境修一條直的大路；水不通都城，就挖運河。一個國家四百年最多各一次。"""
        cap = s.w.H['pol'][str(g)]['cap'] - 1; ow = s.own[q]
        if ow[cap] != g or not 1 <= s.look[q][cap] <= 4 or s.has['engine'][q][cap]: return
        l = s.realm(g, q)
        if len(l) < 12: return
        men = sum(s.folk[q][c] for c in l) * 500; D, fr = s.reach(g, q, cap); edge = {c for a, b in s.adj for c, o in ((a, b), (b, a)) if ow[c] == g and ow[o] != g}
        if s.has['rammed'][q][cap] and y - done.get(('r', g), -9999) >= 400:
            f = sorted(((D[c], c) for c in D if c in edge and c != cap), reverse=True)
            for d, c in f[:12]:
                p = s.path(fr, cap, c); cost = 0
                for i in p: e = s.E[i]; cost += s.build(e, s.fine(e, q), 1, B[i] // 1000, q)
                if len(p) < 3 or cost > men * 60: continue
                yrs = max(2, -(-cost // (men * 6))); done['r', g] = y; s.big.append(dict(y=y, g=g, k='thick', p=p, a=cap, b=c, cost=cost, yrs=yrs, men=cost // (yrs * 300), km=sum(s.E[i]['km'] for i in p)))
                for i in p: K[i] = max(K[i], s.fine(s.E[i], q)); Zk[i] = 1; T[i] = B[i] = ONE; bad[i] = 0; s.log[i].append((y, 'thick', s.build(s.E[i], K[i], 1, 0, q)))
                break
        if s.has['canal'][q][cap] and len(l) >= 16 and y - done.get(('c', g), -9999) >= 400 and not any(c['g'] == g and c['t'] >= 200 for c in s.CN):
            wet = s.basin(q, g); home = wet.get(cap, -1); pop = {}
            for c in l:
                if c in wet and wet[c] != home: pop[wet[c]] = pop.get(wet[c], 0) + s.folk[q][c]
            if pop:
                t = min(pop, key=lambda x: (-pop[x], x)); src = [(D[c], c) for c in D if wet.get(c) == t]
                for d, c in sorted(src)[:3]:
                    p = s.path(fr, cap, c); r = []
                    for i in reversed(p):
                        r.append(i); e = s.E[i]
                        if home >= 0 and (wet.get(e['a']) == home or wet.get(e['b']) == home): break
                    r = r[::-1]; cost = sum(CANAL['b'] * s.E[i]['km'] * s.E[i]['f'] // 100 for i in r); km = sum(s.E[i]['km'] for i in r)
                    if not r or any(s.E[i]['f'] > 160 for i in r) or cost > men * 60 or km > 1800: continue
                    yrs = max(2, -(-cost // (men * 6))); done['c', g] = y; s.CN.append(dict(g=g, y=y, p=r, t=1000, end=0, km=km, cost=cost, u=sum(CANAL['u'] * s.E[i]['km'] for i in r), h=[(y, 1000)])); s.big.append(dict(y=y, g=g, k='canal', p=r, a=cap, b=c, cost=cost, yrs=yrs, men=cost // (yrs * 300), km=km)); [s.log[i].append((y, 'canal', cost)) for i in r]; break
    def fine(s, e, q): return 4 if e['wet'] and s.both('brick', e, q) else 3
    def basin(s, q, g):
        """坐船到得了彼此的縣，算同一片水。"""
        o = {}
        for a, b, _, _ in s.RV:
            if s.own[q][a] != g or s.own[q][b] != g: continue
            x, z = o.setdefault(a, a), o.setdefault(b, b)
            if x != z:
                for c in o:
                    if o[c] == max(x, z): o[c] = min(x, z)
        return o
    def ditch(s, i, y, L, q):
        """運河每年要挖泥。管它的國家不在了，十幾年就淤掉。"""
        for c in s.CN:
            if c['end']: continue
            gs = {s.own[q][s.E[j][x]] for j in c['p'] for x in 'ab'}; g = min(gs) if len(gs) == 1 else 0
            ok = g and sum(s.folk[q][x] for x in range(s.n) if s.own[q][x] == g) * 500 >= c['u']; c['t'] = min(1000, c['t'] + 30 * L) if ok else fade(c['t'], L, CANAL['t'])
            if g: c['g'] = g
            if c['t'] != c['h'][-1][1]: c['h'].append((y, c['t']))
            if c['t'] < 100: c['end'] = y; [s.log[j].append((y, 'silt', 0)) for j in c['p']]

    # ---------- 問 ----------
    def at(s, j, y):
        """第 j 段路，那一年的樣子。"""
        i = s.tick(y); K, Z, T, B, M, R, RT = (x[j] for x in s.S[i]); e = s.E[j]; p = s.spec(K, Z)
        return dict(i=j, a=e['a'], b=e['b'], km=e['km'], k=K, z=Z, t=T, d=B, m=M, r=R, rt=RT, w=p['w'], st=s.state(K, T, B), need=p['u'] * e['km'] * e['f'] // 100, cn=s.canal(j, y), po=int(K >= 3 and T >= 400 and bool(s.both('road', e, s.w.q(y)))))
    def state(s, k, t, b): return 0 if not k else 4 if k == 1 else 3 if t >= 700 else 2 if t >= 400 else 1 if t >= 150 else 0 if b < 200 else -1      # 3 好走 2 有坑 1 很難走 0 認不出來 −1 只剩路基 4 小徑
    def canal(s, j, y):
        o = 0
        for c in s.CN:
            if j in c['p'] and y >= c['y']:
                for a, t in c['h']:
                    if a <= y: v = t
                o = max(o, v)
        return o
    def speed(s, r, v=None):
        """這段路一天走幾公里。路壞了，好路就跟小路一樣慢。"""
        k = r['k']; b = KIND[1]['v'] if k else KIND[0]['v']; f = KIND[k]['v']; t = r['t'] if k > 1 else 1000
        return b + (f - b) * min(1000, t * 5 // 4) // 1000
    def fee(s, r):
        k = r['k']; b = KIND[1]['c'] if k else KIND[0]['c']; f = KIND[k]['c']; t = r['t'] if k > 1 else 1000
        return b - (b - f) * min(1000, t * 5 // 4) // 1000
    def county(s, c, y):
        """這一縣的大路：每一條、一年要多少工、平均每個大人幾天（千分之一天）。"""
        l = [s.at(j, y) for j in s.nb[c]]; q = s.w.q(y); n = sum(r['need'] for r in l if r['k'] > 1) // 2; return dict(l=l, need=n, men=s.folk[q][c] * 500, per=n * 1000 // max(1, s.folk[q][c] * 500), days=(DAYS[max(0, s.look[q][c])] if s.own[q][c] else DAYS0))
    def legs(s, y):
        """那一年能走的每一段：陸路、河、運河、海。[a, b, 種類, 公里, 一天幾公里, 一噸一公里幾公克, 第幾段]"""
        q = s.w.q(y); H = s.has; o = []; rd = {}
        for j, e in enumerate(s.E):
            r = s.at(j, y); rd[min(e['a'], e['b']), max(e['a'], e['b'])] = 1
            if not r['k'] and min(s.look[q][e['a']], s.look[q][e['b']]) < 0: pass
            o.append((e['a'], e['b'], 'road', e['km'], s.speed(r), s.fee(r), j)); o.append((e['b'], e['a'], 'road', e['km'], s.speed(r), s.fee(r), j))
            if r['r']: x = RAIL[r['r']]; [o.append((a, b, 'rail', e['km'], x['v'], x['c'], j)) for a, b in ((e['a'], e['b']), (e['b'], e['a']))]
            if r['cn'] >= 200: [o.append((a, b, 'canal', e['km'], CANAL['v'], CANAL['c'], j)) for a, b in ((e['a'], e['b']), (e['b'], e['a']))]
        for a, b in s.adj:
            if (a, b) in rd: continue
            d = s.far(a, b) * 15 // 10; o.append((a, b, 'wild', d, KIND[0]['v'], KIND[0]['c'], -1)); o.append((b, a, 'wild', d, KIND[0]['v'], KIND[0]['c'], -1))
        for a, b, d, i in s.RV:
            if not (H['canoe'][q][a] and H['canoe'][q][b]): continue
            st = H['steams'][q][a] and H['steams'][q][b]; sl = H['sail'][q][a] and H['sail'][q][b]; o.append((b, a, 'river', d, 200 if st else 55, 110 if st else 360 if sl else 700, i)); o.append((a, b, 'river', d, 150 if st else 18, 140 if st else 720 if sl else 1600, i))
        for a, b, d in s.SEA:
            z = min(H['ship'][q][a], H['ship'][q][b]); sl = min(H['sail'][q][a], H['sail'][q][b]); st = min(H['steams'][q][a], H['steams'][q][b]); ct = min(H['cont'][q][a], H['cont'][q][b])
            if not (z or sl and d <= 400): continue
            v, f = (700, 8) if ct else (350, 30) if st else (120, 60) if z else (70, 90); o.append((a, b, 'sea', d, v, f, -1)); o.append((b, a, 'sea', d, v, f, -1))
        return o
    def trip(s, a, b, y, by='fee', only=None):
        """從 a 到 b 怎麼走。by 是 fee（最省糧）或 day（最快）。回傳每一段和總數：公里、百分之幾天、每噸公克。"""
        G = {}
        for l in s.legs(y):
            if only and l[2] not in only: continue
            G.setdefault(l[0], []).append(l)
        cost = (lambda l: l[3] * l[5] + 20000) if by == 'fee' else (lambda l: l[3] * 1000 // l[4] + 50); D, fr, V, todo = {a: 0}, {}, set(), {a}
        while todo:
            c = min(todo, key=lambda x: (D[x], x)); todo.discard(c)
            if c == b: break
            V.add(c)
            for l in G.get(c, ()):
                d = D[c] + cost(l)
                if l[1] not in V and (l[1] not in D or d < D[l[1]]): D[l[1]] = d; fr[l[1]] = l; todo.add(l[1])
        if b not in D: return None
        o = []; c = b
        while c != a: o.append(fr[c]); c = fr[c][0]
        o.reverse(); return dict(l=o, km=sum(l[3] for l in o), day=sum(l[3] * 100 // l[4] for l in o), fee=sum(l[3] * l[5] for l in o))
    def spread(s, a, y, by='day'):
        """從 a 出去，到每一縣要多少：[公里, 百分之幾天, 每噸公克]。到不了是 None。"""
        G = [[] for _ in range(s.n)]
        for l in s.legs(y): G[l[0]].append(l)
        cost = (lambda l: l[3] * l[5] + 20000) if by == 'fee' else (lambda l: l[3] * 1000 // l[4] + 50); D, o, V, todo = {a: 0}, [None] * s.n, set(), {a}; o[a] = [0, 0, 0]
        while todo:
            c = min(todo, key=lambda x: (D[x], x)); todo.discard(c); V.add(c)
            for l in G[c]:
                d = D[c] + cost(l); b = l[1]
                if b not in V and (b not in D or d < D[b]): D[b] = d; o[b] = [o[c][0] + l[3], o[c][1] + l[3] * 100 // l[4], o[c][2] + l[3] * l[5]]; todo.add(b)
        return o
    def plan(s, j, y, k, z, keep, men):
        """試算：這一段修成第 k 種（z=1 是花大錢），每年養護做到千分之 keep。回傳要多少工、男女老少裡多少人做幾年、以後每隔一段時間還剩多少。"""
        e = s.E[j]; c = s.build(e, k, z, 0, s.w.q(y)); p = s.spec(k, z); t = b = 1000; o = [(0, 1000, 1000)]; n = 0
        for w in (10, 40, 50, 100, 300, 500, 1000):
            n += w
            if keep < 900: t, b = (fade(ONE, n * (1000 - keep), s.life(e, p[x]) * 1000) // 1000 for x in 'td')
            o.append((n, t, b))
        return dict(cost=c, up=p['u'] * e['km'] * e['f'] // 100, yrs=-(-c // max(1, men * 300)), life=o, km=e['km'], f=e['f'], w=p['w'], v=p['v'], c=p['c'])


def load(page): return Roads(X.load(page), __import__('json').loads((__import__('pathlib').Path(page) / 'way.json').read_text('utf-8'))['l'])

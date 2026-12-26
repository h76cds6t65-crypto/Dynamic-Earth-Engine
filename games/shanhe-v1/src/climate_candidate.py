"""氣候：每一縣每個月多熱、下多少雨；七千年冷暖怎麼變；改了以後，收成、天災和路會差多少。

底是真的資料（page/climate.json，tools/clim.py 產生）。這裡全部用整數，網頁的 climate_core.js 逐函式相同。
溫度的單位是十分之一度，雨是毫米，倍數是千分比。

「改氣候」是在真的氣候上加一段：從哪一年到哪一年、哪個範圍、多暖幾度、多濕幾成。
沒有改的地方和年份，每一個倍數都剛好是 1000，所以原本的歷史一個字都不會變。
"""
MON = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
DAY0 = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365)
Y0, Y1 = -4000, 3000
GDD = ((800, 0), (1600, 230), (2400, 430), (3400, 640), (4500, 840), (5500, 1000), (6500, 1140), (7500, 1220), (9000, 1240), (11000, 1170))   # 一年的積溫（十度以上）→ 種得出多少
WAT = ((0, 0), (200, 130), (350, 350), (500, 590), (650, 790), (800, 930), (1000, 1000))                                        # 作物要的水有幾成 → 收幾成
GRA = ((0, 0), (100, 20), (250, 70), (400, 130), (700, 180), (1500, 200))                                                      # 一年的雨 → 草能養多少（和田用同一把尺）
P = dict(HOT=300, HEAT=6, SOIL=90, RUN=850, DOWN=5, UP=14, WONT=8, LOW=150, TOP=2500, DRY=3500, COLD=5, ICE=-50, ICES=-15, SNOW=5, MELT=30)
AREA = ('all', 'lat', 'at', 'c')                                                    # 全部、緯度帶、一個點周圍、指定的縣
LIM = dict(t=(-100, 100), p=(-900, 2000))
def two(s, i): return (ord(s[2 * i]) - 35) * 90 + ord(s[2 * i + 1]) - 35
def clamp(x, a, b): return max(a, min(b, x))
def tab(t, x):
    if x <= t[0][0]: return t[0][1]
    for (a, u), (b, v) in zip(t, t[1:]):
        if x < b: return u + (v - u) * (x - a) // (b - a)
    return t[-1][1]
def h32(x, y, k):
    h = (x * 374761393 + y * 668265263 + k * 2246822519) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return h ^ (h >> 16)
def isqrt(n):
    import math; return math.isqrt(n)
def check(L, n):
    """改法的格式：[{a: 起年, b: 迄年, t: 暖幾個十分之一度, p: 濕千分之幾, w: 範圍}]。不對就丟出來。"""
    if type(L) is not list or len(L) > 60: raise ValueError('改法太多')
    o = []
    for e in L:
        a, b, t, p, w = e.get('a'), e.get('b'), e.get('t', 0), e.get('p', 0), e.get('w', ['all'])
        if not all(type(v) is int for v in (a, b, t, p)) or not Y0 <= a < b <= Y1 or not LIM['t'][0] <= t <= LIM['t'][1] or not LIM['p'][0] <= p <= LIM['p'][1]: raise ValueError('年份或度數超出範圍')
        if type(w) is not list or not w or w[0] not in AREA or not all(type(v) is int for v in w[1:]) or len(w) != {'all': 1, 'lat': 3, 'at': 3, 'c': len(w)}[w[0]] or w[0] == 'c' and not 2 <= len(w) <= 80: raise ValueError('範圍不對')
        if w[0] == 'lat' and not -900 <= w[1] < w[2] <= 900 or w[0] == 'at' and not (0 <= w[1] < n and 50 <= w[2] <= 4000) or w[0] == 'c' and not all(0 <= c < n for c in w[1:]): raise ValueError('範圍不對')
        o.append(dict(a=a, b=b, t=t, p=p, w=w))
    return o
class Climate:
    """J 是 climate.json；pt 是每縣主聚落的 [x, y]（world 的座標）；river 是靠大河的縣；L 是改法。"""
    def __init__(s, J, pt, river=(), L=None, chill=()):
        s.J, s.pt, s.n = J, pt, len(J['t']); s.T = [[two(q, m) - 500 for m in range(12)] for q in J['t']]; s.R = [[two(q, m) for m in range(12)] for q in J['p']]; s.F = [[two(q, m) for m in range(12)] for q in J['f']]
        s.irr = [400 if c in river else 120 for c in range(s.n)]; s.lat = J['lat']; s.mon = J['mon']; s.L = check(L or [], s.n); s.chill = chill; s.amp = [1000 + clamp(abs(v) - 150, 0, 450) * 4 // 3 for v in s.lat]; s.wt = [s.weigh(e['w']) for e in s.L]; s.path_ = {}; s.cap_ = {}; s.wy = {}
    def km(s, a, b):
        """兩縣大概隔幾公里，平面算法，夠用就好。"""
        (x, y), (u, v) = s.pt[a][:2], s.pt[b][:2]; m = 1000 - (abs(s.lat[a] + s.lat[b]) // 2) ** 2 * 122 // 1000000; m = max(300, m); d = abs(x - u); d = min(d, 32768 - d); dx, dy = d * 12217 * m // 10000000, abs(y - v) * 12217 // 10000; return isqrt(dx * dx + dy * dy)
    def weigh(s, w):
        """這一段改法對每一縣算幾成。邊上慢慢變淡，不會隔一條縣界就差五度。"""
        k = w[0]
        if k == 'all': return [1000] * s.n
        if k == 'lat': return [clamp(min(v - w[1], w[2] - v) * 25 + 1000, 0, 1000) for v in s.lat]
        if k == 'at': return [clamp((w[2] * 3 // 2 - s.km(w[1], c)) * 2000 // max(1, w[2]), 0, 1000) for c in range(s.n)]
        z = set(w[1:]); return [1000 if c in z else 0 for c in range(s.n)]
    # ---------- 那一年差多少 ----------
    def real(s, c, y):
        """真的那一年比十九世紀後半暖多少，百分之一度。兩條緯度帶中間拉直線，離赤道越遠越明顯。"""
        i = clamp((y - Y0) // 10, 0, 699); f = clamp(y - Y0 - i * 10, 0, 10); a, b = (q[i] * (10 - f) + q[i + 1] * f for q in s.J['c']); k = clamp((abs(s.lat[c]) - 150) * 1000 // 300, 0, 1000); return (a * (1000 - k) + b * k) // 10000 * s.amp[c] // 1000
    def wetr(s, c, y):
        """真的那一年比現在濕多少，千分之幾。"""
        W = s.J['wet']; y = clamp(y, Y0, Y1); v = 0
        for (a, u), (b, w) in zip(W, W[1:]):
            if a <= y <= b: v = u + (w - u) * (y - a) // (b - a); break
        return v * s.mon[c] // 1000
    def edit(s, c, y):
        """改了多少：(百分之一度, 千分之幾)。頭尾慢慢來，最多二十年。"""
        t = 0; p = 1000
        for e, w in zip(s.L, s.wt):
            if not w[c] or not e['a'] <= y < e['b']: continue
            r = max(1, min(20, (e['b'] - e['a']) // 4)); k = min(1000, (y - e['a'] + 5) * 1000 // r, (e['b'] - y) * 1000 // r) * w[c] // 1000; t += e['t'] * k // 100; p = p * (1000 + e['p'] * k // 1000) // 1000
        return t, clamp(p, 50, 4000)
    def year(s, c, y, mine=True):
        """那一年十二個月的溫度（十分之一度）和雨（毫米）。mine=False 是沒改過的樣子。冬天比夏天變得多。"""
        t, p = s.edit(c, y) if mine and s.L else (0, 1000); d = s.real(c, y) - s.J['ref'] * s.amp[c] // 1000 + t; w = (1000 + s.wetr(c, y)) * p // 1000; o = []
        for m in range(12): k = (m if s.lat[c] >= 0 else m + 6) % 12; o.append(s.T[c][m] + d * (1250 if k in (11, 0, 1) else 800 if k in (5, 6, 7) else 975) // 10000)
        return o, [v * w // 1000 for v in s.R[c]]
    # ---------- 種得出多少 ----------
    def crop(s, c, T, R):
        """(積溫, 水夠幾成, 能養多少人的指數)。田和草挑大的那一邊，再加一點另一邊。"""
        g = sum(t * MON[m] // 10 for m, t in enumerate(T) if t >= 100); need = have = 0; soil = 0; irr = s.irr[c]
        for m in range(12):
            t = T[m]; r = R[m] * P['RUN'] // 1000
            if t < 50: soil = min(P['SOIL'], soil + r // 2); continue
            q = t // 2; got = min(q, r + soil); soil = clamp(soil + r - q, 0, P['SOIL']); need += q; have += got
        w = have * 1000 // need if need else 0; w = w + (1000 - w) * irr // 1000; hot = sum(t - P['HOT'] for t in T if t > P['HOT']); f = tab(GDD, g) * tab(WAT, w) // 1000; f = f * max(300, 1000 - hot * P['HEAT']) // 1000; h = tab(GRA, sum(R)); return g, w, max(f, h) + min(f, h) // 3
    def cap(s, c, y, mine=True):
        k = (c, y, mine)
        if k not in s.cap_: s.cap_[k] = s.crop(c, *s.year(c, y, mine))
        return s.cap_[k]
    def on(s, c): return any(w[c] for w in s.wt)
    def ratio(s, c, y):
        """改了以後，養得活的人是原本的千分之幾。"""
        if not s.L or not s.on(c) or s.edit(c, y) == (0, 1000): return 1000
        return clamp((s.cap(c, y)[2] + 15) * 1000 // (s.cap(c, y, False)[2] + 15), P['LOW'], P['TOP'])
    def path(s, c):
        """每五年一步：(人跟著變到哪裡, 官府習慣收到哪裡)。糧少了，二三十年就少人；糧多了，要七八十年才生得滿。"""
        if c not in s.path_:
            x = w = 1000; X, W = [], []; q = 1000
            for i in range((Y1 - Y0) // 5 + 1):
                if i % 2 == 0: q = s.ratio(c, Y0 + i * 5)
                d = q - x; x += d // P['DOWN'] if d < 0 else (d + P['UP'] - 1) // P['UP']; e = x - w; w += e // P['WONT'] if e < 0 else (e + P['WONT'] - 1) // P['WONT']; X.append(x); W.append(w)
            s.path_[c] = (X, W)
        return s.path_[c]
    def food(s, c, y): return 1000 if not s.L or not s.on(c) else s.path(c)[0][clamp((y - Y0) // 5, 0, 1400)]
    def wont(s, c, y): return 1000 if not s.L or not s.on(c) else s.path(c)[1][clamp((y - Y0) // 5, 0, 1400)]
    # ---------- 天災的機會 ----------
    def dry(s, c, y):
        """旱災的機會是原本的幾倍：看一年的雨夠不夠蒸掉的。"""
        if not s.L or not s.on(c) or s.edit(c, y) == (0, 1000): return 1000
        def bal(m): T, R = s.year(c, y, m); return sum(R) * 1000 // max(60, sum(t // 2 for t in T if t > 0))
        a, b = bal(False), max(20, bal(True)); q = clamp(a * 1000 // b, 200, 3000); return clamp(q * q // 1000 * 3 // 4 + q // 4, 80, P['DRY'])
    def wet(s, c, y):
        """大水的機會是原本的幾倍。"""
        if not s.L or not s.on(c): return 1000
        p = s.edit(c, y)[1]; return clamp(p * p // 1000, 50, 3500)
    def world(s, y):
        """天下平均改了幾度，千分之一度。"""
        if not s.L: return 0
        if y not in s.wy: s.wy[y] = sum(s.edit(c, y)[0] for c in range(s.n)) * 10 // s.n if any(e['a'] <= y < e['b'] for e in s.L) else 0
        return s.wy[y]
    def cold(s, y):
        """這一年算不算冷的年代：原本就冷的，改暖半度以上就不算；原本不冷的，改冷半度以上就算。"""
        a = any(p <= y < q for p, q in s.chill); return a if not s.L else -s.world(y) + (500 if a else 0) >= 500 if s.world(y) else a
    # ---------- 哪一天 ----------
    def month(s, d):
        """一年的第幾天（0 到 364）在哪個月、那個月過了千分之幾。"""
        d %= 365; m = 11
        while DAY0[m] > d: m -= 1
        return m, (d - DAY0[m]) * 1000 // MON[m]
    def day(s, c, y, d, seed=0):
        """那一天：(溫度, 雨, 積雪公分, 地有多爛 0 到 1000)。月平均中間拉直線，再加上天天不同的起伏。"""
        T, R = s.year(c, y); m, f = s.month(d); a, b = (m, (m + 1) % 12) if f >= 500 else ((m + 11) % 12, m); g = f - 500 if f >= 500 else f + 500; t = (T[a] * (1000 - g) + T[b] * g) // 1000; wd = clamp(R[m] // 9 + 1, 1, 26)
        k = lambda j: h32((d + j) // 1 + 400 * (y & 1023), c, 71 + seed); spell = h32((d + 3) // 4 + 131 * (y & 1023), c, 77 + seed) % 1000; rain = 0; hit = (k(0) % 1000 + spell) // 2 < wd * 1000 // MON[m] * 11 // 10
        if hit and R[m]: rain = max(1, R[m] * (400 + k(1) % 1300) // 1000 // wd)
        t += (k(2) % 61 - 30) + (h32((d + 5) // 6 + 97 * (y & 1023), c, 79 + seed) % 71 - 35) - (15 if rain else 0); return t, rain, s.snow(T, R, m, f), s.mud(T, R, m, t)
    def snow(s, T, R, m, f):
        """積雪大概幾公分：冷的月份攢起來，暖了就化。"""
        d = 0
        for j in range(7, -1, -1):
            q = (m - j) % 12; w = f if j == 0 else 1000
            if T[q] < P['SNOW']: d += R[q] * w // 1000 * min(1000, (P['SNOW'] + 10 - T[q]) * 20) // 1000 * 8 // 10
            else: d = max(0, d - (T[q] - P['SNOW']) * 3 * w // 1000)
        return min(200, d)
    def mud(s, T, R, m, t):
        """路有多爛：雨多、剛化雪最爛；凍硬了反而好走。"""
        if T[m] < -20: return 60
        b = clamp(R[m] * 5 - max(0, T[m]) // 2, 0, 900); a = (m + 11) % 12
        if T[a] < 0 <= T[m] + 20: b = max(b, 620)
        return clamp(b, 0, 1000)
    def ice(s, c, y, m, big=1):
        """河結冰了沒有：大河要更冷。"""
        return s.year(c, y)[0][m] < (P['ICE'] if big else P['ICES'])
    # ---------- 說給人聽 ----------
    def kind(s, T, R):
        """幾種氣候：0 熱帶 1 副熱帶 2 溫帶季風 3 半乾草原 4 沙漠 5 寒溫帶 6 高寒"""
        a, r, lo, hi = sum(T) // 12, sum(R), min(T), max(T); dry = 200 + max(0, a) * 2
        if hi < 130: return 6
        if r * 2 < dry: return 4
        if r < dry: return 3
        if lo >= 180: return 0
        if lo >= 0: return 1
        return 2 if lo >= -130 else 5
    def harvest(s, g, w):
        """一年種幾次：0 種不了 1 一年一熟 2 兩年三熟 3 一年兩熟 4 一年三熟"""
        if w < 330 or g < 1300: return 0
        return 1 if g < 3500 else 2 if g < 4300 else 3 if g < 6300 else 4
    def out(s):
        """改過的縣，人跟著變到平常的千分之幾：每縣一串，四個字一筆（年 2、千分之幾 2），中間拉直線。沒改就是空的。"""
        o = []
        for c in range(s.n):
            if not s.L or not s.on(c): o.append(''); continue
            X = s.path(c)[0]; q = ''; last = None
            for i in range(0, 1401, 4):
                v = X[i]; nx = X[min(1400, i + 4)]
                if last is None or v != last or nx != v: q += chr(35 + (i * 5) // 90) + chr(35 + (i * 5) % 90) + chr(35 + v // 90) + chr(35 + v % 90)
                last = v
            o.append('' if all(v == 1000 for v in X) else q)
        return o
def lift(q, y):
    """讀 out() 那一串：這一年是平常的千分之幾。"""
    n = len(q) // 4
    if not n: return 1000
    lo, hi = 0, n; at = lambda i: (two(q, 2 * i) + Y0, two(q, 2 * i + 1))
    while lo < hi:
        m = (lo + hi) // 2
        if at(m)[0] <= y: lo = m + 1
        else: hi = m
    if not lo: return at(0)[1]
    a, u = at(lo - 1)
    if lo == n: return u
    b, v = at(lo); return u + (v - u) * (y - a) // (b - a)
def load(page, L=None):
    """從 page 資料夾讀。"""
    import json, pathlib
    page = pathlib.Path(page); g = lambda f: json.loads((page / f).read_text('utf-8')); H, Z = g('history.json'), g('haz_world.json'); return Climate(g('climate.json'), [v[:2] for v in H['site']], {c for r in Z['riv'] for c in r[2]}, L, Z['chill'])

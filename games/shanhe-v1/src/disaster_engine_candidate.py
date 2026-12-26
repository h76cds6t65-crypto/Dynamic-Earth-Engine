"""天災機制：給它一個世界、一組數字和一顆種子，算出七千年的大災，和人口、買賣、國家受到的影響。

只用標準庫。不讀時鐘、不讀寫檔案。同樣的輸入一定得到同樣的結果；網頁的 haz_engine.js 逐步相同。
「哪裡容易發生」來自世界檔（真實的地震、颱風、河、火山、雨量）；「死多少、斷多少買賣、國家撐不撐得住」照 disaster_rules_candidate.py。
每一次抽籤只看自己的年份和編號，所以把某個數字調大，原本的災還在，只是多出新的。
"""
import base64
import heapq
import math

try:
    from . import disaster_rules_candidate as X, tech_engine_candidate as TE
except ImportError:
    import disaster_rules_candidate as X
    import tech_engine_candidate as TE

# 可以改的數字。代號: (名稱, 平常的值, 最小, 最大, 單位, 一句話)。1000 = 照真實紀錄
DIALS = {
    'quake': ('地震次數', 1000, 0, 5000, '千分比', '多久震一次'),
    'big': ('大地震的比例', 1000, 500, 1500, '千分比', '越大，八級以上的越多'),
    'erupt': ('火山次數', 1000, 0, 5000, '千分比', '多久噴一次'),
    'storm': ('颱風次數', 1000, 0, 4000, '千分比', '一年幾個掃過來'),
    'wind': ('颱風強度', 1000, 500, 1400, '千分比', '風速乘幾倍'),
    'flood': ('決堤次數', 1000, 0, 5000, '千分比', '大河多久決一次'),
    'drought': ('乾旱次數', 1000, 0, 4000, '千分比', '多久旱一次'),
    'plague': ('瘟疫次數', 1000, 0, 4000, '千分比', '多久流行一次'),
    'solar': ('太陽風暴次數', 1000, 0, 5000, '千分比', '多久一次'),
    'warm': ('多暖幾度', 0, -20, 60, '十分之一度', '1900 年以後再多暖多少'),
    'house': ('房子多容易倒', 1000, 0, 3000, '千分比', '越大，地震壓死越多人'),
    'dyke': ('堤防多容易破', 1000, 0, 3000, '千分比', '越大，淹死越多人'),
    'alarm': ('警報漏掉多少', 1000, 0, 3000, '千分比', '越大，颱風、海嘯、火山死越多人'),
    'germ': ('病有多兇', 1000, 0, 2500, '千分比', '越大，瘟疫死越多人'),
    'store': ('存糧', 1000, 0, 4000, '千分比', '倉裡的糧'),
    'haul': ('運糧', 1000, 0, 4000, '千分比', '災時運得進多少'),
    'trade': ('平常的買賣', 1000, 100, 3000, '千分比', '越多，救得快，瘟疫也傳得遠'),
    'relief': ('官府賑災', 1000, 0, 3000, '千分比', '國庫願意拿出多少'),
    'tax': ('稅', 1000, 500, 2000, '千分比', '重稅國庫滿，民心低'),
    'tough': ('國家多耐得住', 1000, 200, 5000, '千分比', '越大，越不容易倒'),
    'heal': ('人口補回來多快', 1000, 200, 4000, '千分比', '越大，越快'),
    'ahead': ('防災技術提早幾年', 0, -1000, 1000, '年', '負數是延後'),
}
KK = list(X.KINDS)
KI = {k: i for i, k in enumerate(KK)}
GK = list(X.GUARDS)
SEED = 35                                      # 平常用的種子：四十顆裡挑的，各種大災的次數最像真實紀錄、又有一場像黑死病的新瘟疫
STD = frozenset({'brick'})
NAMES = '靖熙祥嘉寧康昌隆延景承啟弘德通建定貞豐盛朔桓湛彥衡岳澄翊徽瀚榮裕穆慶徵璟毓睿曜霖琮紹沛淳頤謙篤崇儀宣敬肅憲懿章'
SLOT = dict(quake=60, erupt=2, storm=12, flood=30, drought=4, plague=1, solar=1)          # 一年分成幾次抽籤
RATE = dict(e5=29, e6=8, e7=1, storm=4000, drought=200, plague=16, solar=7)                # 一千年幾次。颱風照 1980 年以後的強颱，再補上沒那麼強的
M32 = 0xFFFFFFFF
DRAWN = dict(quake=1, erupt=2, storm=3, flood=4, drought=5, plague=6, solar=7, rule=8)
FLOODED = {1: 200, 2: 700, 3: 1000}                                                       # 決堤淹到河邊低地的千分之幾
LUCK = (350, 500, 700, 900, 1100, 1500, 2200, 3500)                                        # 地震剛好在什麼時候：白天在田裡，半夜在屋裡
BIG = (1000, 10000, 100000, 1000000)


def mix(h, v):
    h = ((h ^ (v & M32)) * 0x9E3779B1) & M32
    h = ((h ^ (h >> 15)) * 0x85EBCA77) & M32
    return h ^ (h >> 13)


def key(*a):
    """把幾個整數揉成一個 0 到 2^32−1 的數，當作抽籤。"""
    h = 0x2545F491
    for v in a:
        h = mix(h, v)
    return h


def num(v):
    """只留兩位有效數字。"""
    if v < 100:
        return v
    p = 10 ** (len(str(v)) - 2)
    return (v + p // 2) // p * p


def ch(v):
    return chr(35 + max(0, min(89, v)))


def ch2(v):
    v = max(0, min(8099, v))
    return ch(v // 90) + ch(v % 90)


def o1(s, i):
    return ord(s[i]) - 35


def o2(s, i):
    return (ord(s[i]) - 35) * 90 + ord(s[i + 1]) - 35


def oN(s, i):
    v = o2(s, i)
    return v if v < 100 else (100 + (v - 100) % 900) * 10 ** ((v - 100) // 900)


def dials(d=None):
    """補上沒寫的，檢查範圍。"""
    o = {k: v[1] for k, v in DIALS.items()}
    for k, v in (d or {}).items():
        if k not in DIALS:
            raise ValueError('不認得的數字：' + k)
        if v != int(v) or not DIALS[k][2] <= v <= DIALS[k][3]:
            raise ValueError(DIALS[k][0] + '超出範圍')
        o[k] = int(v)
    return o


class World:
    """世界檔解開以後的樣子。算一次就好，不同的數字可以共用。"""

    def __init__(self, W):
        self.W = W
        self.Y = Y = W['Y']
        self.n = n = len(W['pt'])
        self.nq = len(Y)
        self.B = [[oN(s, c * 2) for c in range(n)] for s in W['B']]
        self.T = [[oN(s, c * 2) for c in range(n)] for s in W['T']]
        self.lk = [[int(a) * 100 for a in s] for s in W['lk']]
        ed = W['ed']
        self.ed = [(ed[i], ed[i + 1], ed[i + 2]) for i in range(0, len(ed), 3)]
        self.nb = [[] for _ in range(n)]
        for i, (a, b, k) in enumerate(self.ed):
            self.nb[a].append((b, k, i))
            self.nb[b].append((a, k, i))
        self.S = [round(math.sin(i * math.pi / 16384) * 1000000) for i in range(32768)]
        self.D10 = [6931 * X.lg(k * k + 225) // 100000 for k in range(1200)]
        self.DEC = [1000 if d <= 45 else round(1000 * (45 / d) ** 0.62) for d in range(500)]
        self.P = [[self.xyz(p[i], p[i + 1]) for i in range(0, len(p), 2)] for p in W['pt']]
        self.rad = [max(km(p[0], q) for q in p) for p in self.P]              # 縣裡最遠的人離中心幾公里
        self.co = W['co']
        self.onr = [[] for _ in range(n)]
        for i, r in enumerate(W['riv']):
            for k, c in enumerate(r[2]):
                self.onr[c].append((i, k))
        c_ = W['cell']
        self.cell = [c_[i:i + 7] for i in range(0, len(c_), 7)]
        self.cum = []
        t = 0
        for c in self.cell:
            t += c[6]
            self.cum.append(t)
        self.own = []
        for o in W['own']:
            v, j, cur = [0] * self.nq, 0, 0
            for q in range(self.nq):
                while j < len(o) and o[j] <= q:
                    cur = o[j + 1]
                    j += 2
                v[q] = cur
            self.own.append(v)
        self.pol = {int(k): v for k, v in W['pol'].items()}
        self.dw = []
        t = 0
        for c in self.co:
            t += c[9]
            self.dw.append(t)
        m = W['mask']
        self.mask = (m['w'], m['h'], m['s'], m['lo0'], m['la0'], base64.b64decode(m['d']))
        self.prof = {}
        self.nearc = {}

    def xyz(self, x, y):
        """圖上的位置換成地球裡的座標，單位十分之一公里。"""
        S = self.S
        x %= 32768
        y = max(0, min(16384, y))
        cl = S[(8192 - y + 8192) % 32768]
        return (cl * S[(x + 8192 - 16384) % 32768] // 1000000 * 63710 // 1000000, cl * S[(x - 16384) % 32768] // 1000000 * 63710 // 1000000, S[(8192 - y) % 32768] * 63710 // 1000000)

    def sea(self, x, y):
        w, h, s, lo0, la0, d = self.mask
        i, j = int((90 - y / 16384 * 180 - la0) / s), int((x / 32768 * 360 - 180 - lo0) / s)
        if not (0 <= i < h and 0 <= j < w):
            return 1
        k = i * w + j
        return d[k >> 3] >> (7 - (k & 7)) & 1


def km(a, b):
    """直線距離，公里。"""
    x, y, z = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return math.isqrt(x * x + y * y + z * z) // 10


def near2(p, S):
    """離一串點最近的那個有多遠，單位平方（十分之一公里）。"""
    a, b, c = p
    m = 1 << 60
    for x, y, z in S:
        x -= a
        y -= b
        z -= c
        v = x * x + y * y + z * z
        if v < m:
            m = v
    return m


def find(cum, v):
    """第一個大於 v 的位置。"""
    a, b = 0, len(cum) - 1
    while a < b:
        m = (a + b) // 2
        if cum[m] > v:
            b = m
        else:
            a = m + 1
    return a


class Run:
    """跑一次。cfg：dial（要改的數字）、seed、add（自己加的災）、off（不要的東西：'guard' 不防災、'chain' 不連鎖、'state' 國家不受災影響、'trade' 買賣不受災影響、'cast' 世界檔裡寫定的那幾場）。"""

    def __init__(self, world, cfg=None):
        cfg = cfg or {}
        self.w = w = world
        self.d = dials(cfg.get('dial'))
        self.seed = int(cfg.get('seed', SEED))
        self.off = frozenset(cfg.get('off', ()))
        self.K = cfg.get('clim')                       # 改過的氣候（climate_candidate.Climate）。沒有就是原本的樣子，結果一個字都不變
        self.K = self.K if self.K and self.K.L else None
        self.kq = (None, None, 1000, 1000)
        n, Y = w.n, w.Y
        self.y0, self.y1 = Y[0], Y[-1]
        self.y = self.y0
        self.q = 0
        self.m = [1000] * n
        self.my = [self.y0] * n
        self.ml = [0] * n
        self.t = [1000] * n
        self.ty = [self.y0] * n
        self.tl = [0] * n
        self.MS = [''] * n
        self.TS = [''] * n
        self.imm = [0] * n
        self.imy = [self.y0] * n
        self.lost = [(0, 0)] * n                       # (到哪一年, 本來是哪一國)
        self.LO = []
        self.LOG = []
        self.MV = []
        self.ST = []
        self.BL = []                                   # 哪一年、哪一國、掉了多少民心、哪一場災；不輸出，核對用
        self.R = {}
        self.wait = {}
        self.tiny = {}
        self.seen = {}
        self.cnt = {}
        self.era = {}
        self.mood = {r: '' for r in sorted(w.pol)}
        self.REBUILD = X.P['REBUILD']
        self.S = TE.Tech(self, cfg.get('tech'), int(cfg.get('tseed', TE.SEED if self.seed == SEED else self.seed)), self.off, cfg.get('hard')) if 'tw' in w.W and 'tech' not in self.off else None      # 世界檔有材料的，科技跟著一起跑；沒有的照世界檔寫好的年份
        self.tch = None if self.S else [self._tech(c) for c in range(n)]
        self.E = {}
        self.aid = {}
        self.world_t = []
        b = w.W['b'] * 1000 // self.d['big'] / 1000
        self.G = [0] * 65 + [round(10 ** (-b * (m - 65) / 10) * 1000000000) for m in range(65, 96)]
        self.warm_ = lambda y: max(-2000, min(8000, 0 if y < 1900 else min(2500, (y - 1900) * 1200 // 126) + self.d['warm'] * 100 * min(126, y - 1900) // 126) + self.heat(y))
        top = sum(X.levee(s, w.W['riv'][i][1], 1000, 0) for c in range(n) for i, _ in w.onr[c] for s in (1, 2, 3) if w.co[c][4] >= 200)
        self.RL = []
        self.RC = []
        a = 0
        for i, r in enumerate(w.W['riv']):
            for k, c in enumerate(r[2]):
                if w.co[c][4] >= 200:
                    for s in (1, 2, 3):
                        v = X.levee(s, r[1], 1000, 0)
                        if v:
                            a += v
                            self.RL.append((i, k, s, v))
                            self.RC.append(a)
        self.RT = top
        for e in [dict(v, cast=v.get('cast', 'mine')) for v in ([] if 'cast' in self.off else list(w.W['cast'])) + list(cfg.get('add', ()))]:
            self.wait.setdefault(max(self.y0, int(e['y'])) or 1, []).append(e)

    # ---------- 這一年、這一縣 ----------
    def _tech(self, c):
        w, a = self.w, self.d['ahead']
        cut = {self.y0 - 9999}
        on = {}
        for k, v in w.W['tech'].items():
            on[k] = [(v[c] - a, 1 << 40)] if v[c] < 9000 else []
            for t, i, p, q in w.W['loss']:
                if t == k and i == c:
                    on[k] = [z for s, e in on[k] for z in ((s, min(e, p)), (max(s, q), e)) if z[0] < z[1]]
        on['frame'] = [(s + X.P['REBUILD'], e) for s, e in on['electric'] if s + X.P['REBUILD'] < e]
        for v in on.values():
            for s, e in v:
                cut.add(s)
                cut.add(e)
        o = []
        for y in sorted(cut):
            t = {k for k, v in on.items() if any(s <= y < e for s, e in v)}
            if 'brick' in t and w.co[c][0] >= 700:
                t.add('wood')
            if 'brick' in t and w.co[c][0] < 580:
                t.add('earth')
            o.append((y, frozenset(t)))
        return o

    def tech(self, c):
        if self.S:
            return self.S.tags[c]
        a = self.tch[c]
        i = len(a) - 1
        while a[i][0] > self.y:
            i -= 1
        return a[i][1]

    def gt(self, t):
        return t & {'brick', 'wood', 'earth'} if 'guard' in self.off else t

    def heat(self, y):
        return self.K.world(y) if self.K else 0

    def risk(self, y):
        """改過的氣候：這十年每一縣旱和水的機會是平常的幾倍，還有最大的那一個。"""
        a = y // 10
        if self.kq[0] != a:
            v = [(self.K.dry(c, a * 10), self.K.wet(c, a * 10)) for c in range(self.w.n)]
            self.kq = (a, v, max(1000, max(x[0] for x in v)), max(1000, max(x[1] for x in v)))
        return self.kq

    def base(self, c):
        v = self.base0(c)
        return max(1, v * self.K.food(c, self.y) // 1000) if self.K else v

    def base0(self, c):
        w, q, y = self.w, self.q, self.y
        if q >= w.nq - 1:
            return max(1, w.B[q][c])
        a, b = w.B[q][c], w.B[q + 1][c]
        return max(1, a + (b - a) * (y - w.Y[q]) // (w.Y[q + 1] - w.Y[q]))

    def now(self, c):
        k = (self.y - self.my[c]) // 5
        if k > 0:
            h = self.d['heal']
            self.m[c] = X.heal(self.m[c], k * 5, self.ml[c], X.P['HEAL'] * 1000 // h, X.P['HEAL_HUB'] * 1000 // h)
            self.my[c] += k * 5
        return self.m[c]

    def tr(self, c):
        k = (self.y - self.ty[c]) // 5
        if k > 0:
            self.t[c] = X.mend(self.t[c], k * 5, self.tl[c])
            self.ty[c] += k * 5
        return self.t[c]

    def setm(self, c, v):
        l = self.w.lk[self.q][c] * (500 + self.tr(c) // 2) // 1000
        self.m[c] = max(20, min(1500, v))
        self.my[c] = self.y
        self.ml[c] = l // 100 * 100
        self.MS[c] += ch2(self.y + 4000) + ch2(self.m[c]) + ch(l // 100)

    def sett(self, c, v):
        if 'trade' in self.off:
            return
        self.t[c] = max(50, min(1000, v))
        self.ty[c] = self.y
        self.tl[c] = self.w.lk[self.q][c]
        self.TS[c] += ch2(self.y + 4000) + ch2(self.t[c]) + ch(self.tl[c] // 100)

    def people(self, c):
        return max(1, self.base(c) * self.now(c) // 1000)

    def realm(self, c):
        r = self.w.own[c][self.q]
        l = self.lost[c]
        return 0 if l[1] == r and self.y < l[0] else r

    def edge(self, i):
        q = self.q
        if self.E.get('q') != q:
            s, V = self.w.W['E'][q], self.w.W['EV']
            self.E = dict(q=q, v=[V[o1(s, j)] for j in range(len(s))])
        return self.E['v'][i]

    def safe(self, c, bad):
        """往來的對象有幾成沒受災"""
        t = b = 0
        for j, _, i in self.w.nb[c]:
            v = self.edge(i)
            t += v
            if j in bad:
                b += v
        return 1000 - 1000 * b // t if t else 0

    def helped(self):
        """遠方送得來多少救濟：看天下有幾成的地方有電"""
        if self.q not in self.aid:
            y, self.y = self.y, self.w.Y[self.q]
            self.aid[self.q] = sum(400 * ('electric' in self.tech(c)) + 300 * ('net' in self.tech(c)) for c in range(self.w.n)) // self.w.n
            self.y = y
        return 0 if 'guard' in self.off else self.aid[self.q]

    # ---------- 國家 ----------
    def found(self, r, luck):
        p = self.R.get(r)
        k = p['k'] + 1 if p else 1
        self.R[r] = dict(k=k, since=self.y, order=700 + luck % 200, pot=300, down=0, hurt=[], cs=[], who=(r * 17 + k * 7) % len(NAMES))

    def fall(self, r, why, ref, till, dead=0):
        s = self.R[r]
        self.ST.append([r, s['k'], s['since'], self.y, why, ref, till, num(dead), s['order'], s['pot'], s['who']])
        s['down'] = till

    def govern(self, y):
        """每五年：收稅、民心、改朝換代、收回地方。"""
        w, q = self.w, self.q
        base = {}
        for c in range(w.n):
            r = w.own[c][q]
            if r:
                base.setdefault(r, []).append(c)
        for r in sorted(self.R):
            if r not in base and self.R[r]['down'] == 0:
                self.fall(r, 9, -1, 1 << 30)
        for r in sorted(base):
            cs = base[r]
            s = self.R.get(r)
            u = key(self.seed, DRAWN['rule'], y, r)
            if s is None or s['down'] and y >= s['down'] or s['down'] == 1 << 30:
                self.found(r, u >> 8)
                s = self.R[r]
            if s['down']:
                continue
            s['cs'] = own = [c for c in cs if self.realm(c)]
            if not own:
                continue
            P_ = usual = hit = 0
            for c in own:
                b = self.base(c)
                v = b * self.now(c) // 1000
                P_ += v
                hit += v * self.tr(c) // 1000
            for c in cs:
                usual += self.base0(c) * self.K.wont(c, y) // 1000 if self.K else self.base(c)
            got = X.income(P_, usual, 1000 * hit // max(1, P_)) * self.d['tax'] // 1000
            if 'state' in self.off:
                got = 1000
            s['pot'] = X.purse(s['pot'], got, 5)
            age = y - s['since']
            s['order'] = X.calm(s['order'], age, s['pot'], self.d['tax'])
            cap = w.pol[r][1] - 1
            if any(a == r and b <= y < e for a, b, e in w.W['hold']):
                continue
            if u % 1000000 * self.d['tough'] // 1000 < X.topple(s['order'], age, 'electric' in self.tech(cap)):
                hurt = [h for h in s['hurt'] if y - h[0] <= 25]
                tot = sum(h[1] for h in hurt)
                top = max(hurt, key=lambda h: h[1]) if hurt else None
                why = 1 if top and tot >= 90 else 2 if s['pot'] < 0 else 0
                n_, die, left = X.ruin(s['order'], key(u, 1) % 1000)
                nxt = min([b for a, b, e in w.W['hold'] if a == r and b > y], default=1 << 30)
                n_ = min(n_, max(0, nxt - 25 - y))
                dead = 0
                if n_ >= 5:
                    for c in own:
                        f = die * (600 + key(u, 2, c) % 800) // 1000
                        N = self.people(c)
                        dead += N * f // 1000
                        self.sett(c, self.tr(c) * left // 1000)
                        if self.S:
                            self.S.hit(c, 'war', N * f // 1000, 0, N, min(1000, (1000 - left) * (1400 if c == cap else 1000) // 1000), len(self.ST))
                        if f >= 8:
                            self.setm(c, self.now(c) * (1000 - f) // 1000)
                    far = sorted(own, key=lambda c: (km(w.P[c][0], w.P[cap][0]), c))
                    for i, c in enumerate(far):
                        self.lose(c, y + n_ + (0 if i * 2 < len(far) else 5 * (key(u, 3, c) % 7)), r, -2 - len(self.ST))
                self.fall(r, why, top[2] if why == 1 else -1, y + n_ if n_ >= 5 else y, dead)
                if n_ < 5:
                    self.found(r, u >> 8)

    def snap(self):
        """到了有存檔的年份，記下各國的民心和國庫，還有天下的人和買賣是平常的千分之幾、還管得住幾成的縣。"""
        w, q = self.w, self.q
        there = {w.own[c][q] for c in range(w.n)}
        for r in self.mood:
            s = self.R.get(r)
            self.mood[r] += ('  ' if r not in there or s and s['down'] and s['down'] != 1 << 30 else ch(66) + ch(36) if not s or s['down'] else ch(s['order'] // 12) + ch((s['pot'] + 1500) // 50))
        a = b = t = u = 0
        for c in range(w.n):
            v = self.base0(c)
            a += v
            b += (self.base(c) if self.K else v) * self.now(c) // 1000
            t += w.T[q][c]
            u += w.T[q][c] * self.tr(c) // 1000
        k = sum(w.own[c][q] > 0 for c in range(w.n))
        if self.S:
            self.S.snap()
        self.world_t.append([1000 * b // a, 1000 * u // max(1, t), 1000 * sum(self.realm(c) > 0 for c in range(w.n)) // k if k else 0])

    def lose(self, c, till, r, ref):
        if till > self.y and 'state' not in self.off:
            self.lost[c] = (till, r)
            self.LO.append([c, self.y, till, r, ref])

    # ---------- 記下一場災 ----------
    def settle(self, e, hits, **ref):
        """hits: {縣: ([(死法, 十萬分之幾)], 走千分之幾, 靠什麼擋, 停電幾天, 賠幾天工, 買賣受災千分之幾)}"""
        w, y = self.w, self.y
        i = len(self.LOG)
        lk = w.lk[self.q]
        bad = {c for c, h in hits.items() if sum(v for _, v in h[0]) >= 1000 or h[1] >= 20}
        rec, out, room, loss = [], [], {}, {}
        for c in sorted(hits):
            parts, fl, how, off, dmg, hard = hits[c]
            N = self.people(c)
            left, o = X.toll(N, parts)
            dead = N - left
            go = left * fl // 1000
            per = go * (1000 - X.P['BACK']) // 1000
            if per:
                ring = [j for j in w.W['adj'][c] if j not in bad] or sorted({k for j in w.W['adj'][c] for k in w.W['adj'][j]} - bad - {c})
                rs = []
                for j in ring:
                    if j not in room:
                        room[j] = self.people(j) * X.P['ROOM'] // 1000
                    rs.append((j, room[j]))
                rs.sort(key=lambda r: (-r[1], r[0]))
                got, rest = X.shelter(per, rs)
                per -= rest
                for j in got:
                    room[j] -= got[j]
                    out.append((j, got[j], c))
            cut = X.cut(e['k'], hard)
            rec.append((c, N, dead, per, how, off, dmg, cut))
            r = self.realm(c)
            if r:
                a = loss.setdefault(r, [0, 0, 0])
                a[0] += dead
                a[1] += per
            if self.S and (dead or per or hard >= 100):
                self.S.hit(c, e['k'], dead, per, N, hard, i)
            chg = 1000 * (dead + per) // N
            if chg >= 8:
                self.setm(c, self.now(c) * (1000 - chg) // 1000)
            if cut >= 20:
                self.sett(c, self.tr(c) * (1000 - cut) // 1000)
        src = {h[0]: h[1] for h in rec}
        for j, v, c in out:
            if self.S:
                self.S.move(c, j, v, src[c])
            N = self.people(j)
            s = 1000 * v // N
            if s >= 8:
                self.setm(j, self.now(j) + max(1, self.now(j) * s // 1000))
            if s >= 5:
                self.MV.append((y, c, j, s, i))
        self.blame(i, loss, e.get('fed', {}))
        for c, N, dead, per, *_ in rec:
            r = self.realm(c)
            s = self.R.get(r)
            if r and s and dead * 1000 >= N * 80 and s['order'] < 640 and c != w.pol[r][1] - 1 and key(e['key'], 9, c) % 1000 < (700 - s['order']) and not self.held(r):
                self.lose(c, y + 5 + 5 * (key(e['key'], 10, c) % 12), r, i)
        self.count(e['k'], sum(h[2] for h in rec))
        self.LOG.append(dict(e, hit=rec, ref=ref))
        return i

    def held(self, r):
        return any(a == r and b - 60 <= self.y < e for a, b, e in self.w.W['hold'])

    def blame(self, i, loss, fed):
        if 'state' in self.off:
            return
        for r in sorted(set(loss) | set(fed)):
            s = self.R.get(r)
            if not s or s['down'] or not s['cs']:
                continue
            P_ = sum(self.people(c) for c in s['cs'])
            d = loss.get(r, (0, 0))
            v = X.anger(1000 * d[0] // max(1, P_), fed.get(r, 0))
            if v:
                s['order'] = max(50, s['order'] - v)
                self.BL.append((self.y, r, v, i))
                s['hurt'] = [h for h in s['hurt'] if self.y - h[0] <= 25] + [(self.y, v, i)]

    def count(self, k, dead):
        a = self.cnt.setdefault((k, (self.y - self.y0) // 50), [0, 0, 0, 0, 0, 0])
        a[4] += 1
        a[5] += dead
        for j, b in enumerate(BIG):
            if dead >= b:
                a[j] += 1

    def small(self, k, dead):
        """太小、不單獨記的災，只加總"""
        self.tiny[k] = self.tiny.get(k, 0) + 1
        self.count(k, dead)

    def kid(self, src, y, kind, **a):
        if 'chain' in self.off:
            return
        y = y or 1
        self.wait.setdefault(y, []).append(dict(a, k=kind, y=y, frm=src, key=key(self.LOG[src]['key'], KI[kind], 77)))

    # ---------- 缺糧 ----------
    def starve(self, L, years, kept=None, e=None):
        """L: {縣: 一年少收千分之幾}。回傳 {縣: (死十萬分之幾, 走千分之幾)}。官府拿國庫的錢替自己的縣補糧。"""
        w, d = self.w, self.d
        bad = {c for c in L if L[c] >= 150}
        o, want = {}, {}
        for c in sorted(L):
            N, t = self.people(c), self.gt(self.tech(c))
            r = self.realm(c)
            s = self.R.get(r)
            br = X.haul(w.T[self.q][c] * self.tr(c) // 1000 * d['trade'] // 1000 * d['haul'] // 1000, N, t, self.safe(c, bad), self.helped() * d['haul'] // 1000)
            k = kept if kept is not None else X.store(t | {'write'} if r else t, bool(r), False) * (400 + 600 * s['order'] // 800 if s else 1000) // 1000
            br = min(1000, br)
            k = k * d['store'] // 1000
            short = max(0, max(0, L[c] - br) * X.LAST[min(7, years)] // 1000 - k)
            o[c] = [N, L[c], br, k, r]
            if r and short:
                a = want.setdefault(r, [0, 0])
                cap = X.P['REACH'] * years * (6 if 'electric' in t else 3 if 'rail' in t else 1)
                a[0] += N * min(short, cap)
                a[1] += N * short
        fed, un = {}, {}
        for r in sorted(want):
            s = self.R[r]
            P_ = max(1, sum(self.people(c) for c in s['cs']))
            a, b = want[r][0] // P_ * d['relief'] // 1000, want[r][1] // P_
            sh, cost = X.relief(s['pot'], s['order'], a) if 'state' not in self.off else (0, 0)
            sh = sh * d['relief'] // 1000
            s['pot'] -= cost
            fed[r] = min(1000, sh)
            un[r] = max(0, b - a * sh // 1000)
        out = {}
        for c in sorted(o):
            N, l, br, k, r = o[c]
            t = self.gt(self.tech(c))
            if r and fed.get(r):
                br = min(1000, br + X.P['REACH'] * (6 if 'electric' in t else 3 if 'rail' in t else 1) * fed[r] // 1000)
            s, dead, fl = X.hunger(l, years, k, br)
            out[c] = (dead, fl, s)
        if e is not None:
            e['fed'] = un
        return out

    # ---------- 抽這一年的災 ----------
    def draw(self, y):
        w, d, sd = self.w, self.d, self.seed
        o = []
        U = 4294967296
        n = SLOT['quake']
        p = w.cum[-1] / 1000000 * d['quake'] / 1000 / n * U
        for j in range(n):
            k = key(sd, 1, y, j)
            if k < p:
                o.append(dict(k='quake', y=y, key=k))
        for j, (v, r) in enumerate(((5, 'e5'), (6, 'e6'), (7, 'e7'))):
            k = key(sd, 2, y, j)
            if k < RATE[r] * d['erupt'] / 1000 / 1000 * U:
                o.append(dict(k='erupt', y=y, key=k, vei=v))
        n = SLOT['storm']
        for j in range(n):
            k = key(sd, 3, y, j)
            if k < RATE['storm'] * d['storm'] / 1000 / 1000 / n * U:
                o.append(dict(k='storm', y=y, key=k))
        n = SLOT['flood']
        for j in range(n):
            k = key(sd, 4, y, j)
            h = self.RT * 125 // 100 * d['flood'] / 1000 / 10000 / n * U
            if k < (h * self.risk(y)[3] / 1000 if self.K else h):
                o.append(dict(k='flood', y=y, key=k, **({'lim': h} if self.K else {})))
        cold = self.K.cold(y) if self.K else any(a <= y < b for a, b in w.W['chill'])
        z = 1000 * 1000 // X.P['COLD'] if not cold else 1000
        n = SLOT['drought']
        for j in range(n):
            k = key(sd, 5, y, j)
            h = RATE['drought'] * d['drought'] / 1000 * z / 1000 / 1000 / n * U
            if k < (h * self.risk(y)[2] / 1000 if self.K else h):
                o.append(dict(k='drought', y=y, key=k, **({'lim': h} if self.K else {})))
        k = key(sd, 6, y, 0)
        if y >= -2600 and k < RATE['plague'] * d['plague'] / 1000 * z / 1000 / 1000 * U:
            o.append(dict(k='plague', y=y, key=k))
        k = key(sd, 7, y, 0)
        if k < RATE['solar'] * d['solar'] / 1000 / 1000 * U:
            o.append(dict(k='solar', y=y, key=k))
        return o

    # ---------- 一種一種算 ----------
    def quake(self, e):
        w, k = self.w, e['key']
        mine = 'c' in e
        if mine:
            x, y = w.W['pt'][e['c']][:2]
            mg, az, land, near = e['mag'], e.get('az', key(k, 5) % 180), 1, 0
            i = -1
        else:
            i = find(w.cum, key(k, 1) % w.cum[-1])
            x, y, mx, az, land, near, _ = w.cell[i]
            G = self.G
            t = G[mx + 1] + key(k, 2) * (1000000000 - G[mx + 1]) // 4294967296
            mg = 65
            while mg < mx and G[mg + 1] >= t:
                mg += 1
            if not (az >= 0 and mx > 80):
                az = key(k, 5) % 180
            x += key(k, 3) % 47 - 23
            y += key(k, 4) % 47 - 23
        for j, b in enumerate((65, 70, 75, 80)):
            if mg >= b:
                a = self.cnt.setdefault(('m%d' % b, (e['y'] - self.y0) // 50), [0, 0, 0, 0, 0, 0])
                a[4] += 1
        L = X.rupture(mg)
        reach = 0
        while reach < 1190 and 13 * mg + 536 - w.D10[reach] >= 700:
            reach += 10
        if near > reach + 40 + L // 2 and mg < 86:
            return
        dp = 8 + key(k, 6) % 15 if land else 12 + key(k, 6) % 49
        S = w.S
        az_ = az * 32768 // 360
        cl = max(200000, S[(8192 - y + 8192) % 32768])
        hx, hy = L * 8188 * S[az_] // cl // 20000, -L * 8188 * S[(az_ + 8192) % 32768] // 1000000 // 20000
        seg = [w.xyz(x + hx * j // 4, y + hy * j // 4) for j in range(-4, 5)]
        lim = reach + 30
        if i >= 0 and i in w.nearc:
            cs = w.nearc[i]
        else:
            o = w.xyz(*w.cell[i][:2]) if i >= 0 else seg[4]
            cs = [c for c in range(w.n) if km(w.P[c][0], o) < 1300]
            if i >= 0:
                w.nearc[i] = cs
        H, lv, best = {}, {}, 0
        luck = 1000 if mine else LUCK[key(k, 9) % 8]
        for c in cs:
            P_ = w.P[c]
            if math.isqrt(near2(P_[0], seg)) // 10 > lim + w.rad[c]:
                continue
            tot = mxl = 0
            for p in P_:
                l = max(0, min(1200, 13 * mg + 536 - w.D10[min(1199, math.isqrt(near2(p, seg)) // 10)]))
                tot += X.ramp(X.QUAKE_DEAD, l)
                if l > mxl:
                    mxl = l
            avg = tot // len(P_)
            if avg >= 60:
                t = self.gt(self.tech(c))
                g, how = X.guard('quake', t)
                g = g * self.d['house'] // 1000
                v = min(60000, avg * g // 1000 * luck // 1000)
                lv[c] = mxl
                best = max(best, avg)
                ru = (min(900, avg * 1000 // 12000) + (60 if mxl >= 800 else 0)) * min(1000, g) // 1000
                H[c] = ([('quake', v)], min(120, v // 60), how, X.outage(min(1000, avg // 9), t), X.damage(ru, t), min(1000, (min(900, avg // 12) + (150 if mxl >= 850 else 0)) * (300 + 7 * min(1000, g) // 10) // 1000))
        dead = sum(self.people(c) * H[c][0][0][1] // 100000 for c in H)
        if not (mine or best >= 3000 or dead >= 20000 or not land and mg >= 86):
            if dead:
                self.small('quake', dead)
            return
        e.update(xy=[x, y], g=[x - hx, y - hy, x, y, x + hx, y + hy], s=mg)
        r = self.settle(e, H, mag=mg, depth=dp)
        if not H and land:
            return
        hub = max(lv, key=lambda c: (lv[c], -c)) if lv else None
        t = self.tech(hub) if hub is not None else frozenset()
        st = [w.co[c][1] // 10 for c in lv if w.onr[c]]
        f = X.follow('quake', sea=not land, mag=mg, depth=dp, level=lv[hub] if lv else 0, tech=t, steep=max(st, default=0), river=bool(st))
        if 'wave' in f:
            self.kid(r, self.y, 'wave', seg=seg, mag=mg, xy=[x, y])
        if 'fire' in f and (mine or key(k, 7) % 1000 < 350):
            z = {c: lv[c] for c in lv if lv[c] >= 850 and 'brick' in self.tech(c)}
            if z:
                self.kid(r, self.y, 'fire', z=z, xy=[x, y])
        if 'slide' in f:
            z = [c for c in lv if w.onr[c] and w.co[c][1] >= 100 and lv[c] >= 800]
            if z:
                self.kid(r, self.y, 'slide', c=max(z, key=lambda c: (lv[c], -c)), days=20 + key(k, 8) % 250)

    def wave(self, e):
        w = self.w
        H, std = {}, 0
        for c in range(w.n):
            low = w.co[c][2]
            if not low:
                continue
            p = w.P[c][0]
            d, j = min((km(p, s), j) for j, s in enumerate(e['seg']))
            cm = X.runup(e['mag'], d)
            if cm < 500 or d > 150 and not self.open(w.W['pt'][c], e['xy']):
                continue
            t = self.gt(self.tech(c))
            v = X.drown(cm, low, STD, 'wave')
            std = max(std, v)
            g, how = X.guard('wave', t)
            H[c] = ([('wave', min(60000, v * min(1500, g * self.d['alarm'] // 1000) // 1000))], 30, how, X.outage(min(900, low * cm // 900), t), X.damage(min(700, low * min(1000, cm) // 1000), t), min(900, low * min(1500, cm) // 1000))
        if std < 800:
            return
        e['s'] = e['mag']
        self.settle(e, H, mag=e['mag'])

    def open(self, p, q):
        n = 0
        for j in range(14):
            t = 12 + 76 * j / 13
            n += self.w.sea(p[0] + (q[0] - p[0]) * t / 100, p[1] + (q[1] - p[1]) * t / 100)
        return n >= 11

    def fire(self, e):
        H = {}
        for c in sorted(e['z']):
            t = self.gt(self.tech(c))
            g, how = X.guard('fire', t)
            l = e['z'][c]
            H[c] = ([('fire', X.blaze(l, 300 if 'electric' in t else 200 if 'steam' in t else 120, t))], 10, how, 0, X.damage((l - 700) * g // 2000, t), (l - 700) * g // 1500)
        e['s'] = max(e['z'].values()) - 700
        self.settle(e, H, share=e['s'])

    def slide(self, e):
        c = e['c']
        e['xy'] = self.w.W['pt'][c][:2]
        e['s'] = e['days']
        r, p = self.w.onr[c][0]
        i = self.settle(e, {c: ([], 0, None, 0, 0, 250)}, days=e['days'])
        if p >= 1:
            self.kid(i, self.y + (1 if e['days'] > 200 else 0), 'flood', riv=r, i=p - 1, size=2, burst=1)

    def erupt(self, e):
        w, k = self.w, e['key']
        if 'vol' not in e:
            if 'c' in e:
                o = w.xyz(*w.W['pt'][e['c']][:2])
                e['vol'] = min(range(len(w.W['vol'])), key=lambda j: (km(w.xyz(w.W['vol'][j][1], w.W['vol'][j][2]), o), j))
            else:
                L = [v[3] if v[4] >= e['vei'] else 0 for v in w.W['vol']]
                a = key(k, 1) % sum(L)
                j = 0
                while a >= L[j]:
                    a -= L[j]
                    j += 1
                e['vol'] = j
        v = w.W['vol'][e['vol']]
        V = w.xyz(v[1], v[2])
        H = {}
        for c in range(w.n):
            if km(w.P[c][0], V) >= 900:
                continue
            P_ = w.P[c]
            a = sum(X.ash(e['vei'], km(p, V)) for p in P_) // len(P_)
            if a >= 4:
                t = self.gt(self.tech(c))
                g, how = X.guard('erupt', t)
                H[c] = ([('erupt', min(60000, a * 12 * g // 1000 * self.d['alarm'] // 1000))], min(300, a // 3), how, X.outage(min(1000, a * 2), t), X.damage(a * 8 // 10, t), a)
        if not H and e['vei'] < 6 and not e.get('cast'):
            return
        e['xy'] = [v[1], v[2]]
        e['s'] = e['vei']
        i = self.settle(e, H, vei=e['vei'], vol=e['vol'])
        if 'cold' in X.follow('erupt', vei=e['vei'], sea=True):
            self.kid(i, self.y + 1, 'cold', vei=e['vei'], years=1 if e['vei'] == 6 else 2, xy=e['xy'])

    def cold(self, e):
        w = self.w
        L = {c: X.chill(e['vei'], w.co[c][6]) for c in range(w.n)}
        F = self.starve(L, e['years'], None, e)
        H = {c: ([('cold', F[c][0])], F[c][1], None, 0, 0, min(900, L[c] + F[c][2] // 2)) for c in range(w.n) if F[c][0] >= 300 or L[c] >= 150}
        e['s'] = e['years']
        i = self.settle(e, H, years=e['years'], vei=e['vei'])
        if H:
            c = max(sorted(H), key=lambda c: (H[c][0][0][1], -c))
            if H[c][0][0][1] >= 3000 and key(e['key'], 1) % 1000 < 150:
                self.kid(i, self.y + 1, 'plague', c=c, fresh=0)

    def profile(self, trk, dx, dy):
        """這條路徑掃過哪些縣：[(縣, 平均風速千分比, 最大風速千分比)]，和路徑"""
        w = self.w
        a = (trk, dx, dy)
        if a in w.prof:
            return w.prof[a]
        tr = w.W['trk'][trk]
        Q = [(tr[i] + dx, tr[i + 1] + dy, tr[i + 2]) for i in range(0, len(tr), 3)]
        pts = []
        for j in range(len(Q) - 1):
            for s in range(4):
                pts.append(tuple(Q[j][z] + (Q[j + 1][z] - Q[j][z]) * s // 4 for z in range(3)))
        pts.append(Q[-1])
        S = [w.xyz(p[0], p[1]) for p in pts]
        o = []
        rough = S[::6] + [S[-1]]
        for c in range(w.n):
            P_ = w.P[c]
            if near2(P_[0], rough) > 81000000:                            # 離路徑九百公里以上
                continue
            near = [j for j in range(len(S)) if km(P_[0], S[j]) < 420]
            if not near:
                continue
            tot = top = 0
            for p in P_:
                v = 0
                for j in near:
                    d = km(p, S[j])
                    if d < 500:
                        v = max(v, pts[j][2] * w.DEC[d])
                tot += v
                top = max(top, v)
            if top >= 45000:
                o.append((c, tot // len(P_), top))
        w.prof[a] = (o, pts)
        return w.prof[a]

    def storm(self, e):
        w, k, d = self.w, e['key'], self.d
        if 'c' in e:                                      # 指定地點：挑經過最近的一條，搬到正上方
            x, y = w.W['pt'][e['c']][:2]
            best = None
            for j, tr in enumerate(w.W['trk']):
                for i in range(0, len(tr), 3):
                    a = (abs(tr[i] - x) + abs(tr[i + 1] - y), j, i)
                    if best is None or a < best:
                        best = a
            _, trk, i = best
            tr = w.W['trk'][trk]
            dx, dy = x - tr[i], y - tr[i + 1]
            K = e['wind'] * 1000 // max(tr[max(0, i - 6) + 2:i + 9:3])
        else:
            trk = key(k, 1) % len(w.W['trk'])
            dx, dy = (key(k, 2) % 5 - 2) * 91, (key(k, 3) % 3 - 1) * 91
            K = (750 + key(k, 4) % 451) * d['wind'] // 1000 * (1000 + 35 * self.warm_(self.y) // 1000) // 1000
        o, pts = self.profile(trk, dx, dy)
        tide = e.get('tide', 250) if 'c' in e else key(k, 5) % 501 - 250             # 指定的颱風沒寫就當作剛好漲潮
        H, best, dead, L = {}, (0, -1), 0, {}
        for c, mean, top in o:
            wc, tp = min(175, mean * K // 1000000), min(175, top * K // 1000000)
            if tp < 64:
                continue
            t = self.gt(self.tech(c))
            low = w.co[c][2]
            cm = X.surge(tp, w.co[c][3], tide) if w.co[c][7] else 0
            g, how = X.guard('storm', t)
            std = X.drown(cm, low, STD) + X.gale(wc, STD)
            v = min(60000, std * min(2000, g * d['alarm'] // 1000) // 1000)
            dead += self.people(c) * v // 100000
            best = max(best, (std, c))
            H[c] = [v, how, X.outage(min(900, max(0, wc - 50) * 12), t), X.damage(min(500, max(0, wc - 60) * 4 + low * min(900, cm) // 2500), t), min(900, max(0, tp - 64) * 6 + low * min(900, cm) // 1500)]
            L[c] = min(400, max(0, wc - 60) * 4)
        if not ('c' in e or best[0] >= 700 or dead >= 20000):
            if dead:
                self.small('storm', dead)
            return
        F = self.starve(L, 1, None, e)
        H = {c: ([('storm', h[0]), ('hunger', F[c][0])], min(200, F[c][1] + h[0] // 50), *h[1:]) for c, h in H.items()}
        if best[1] < 0:
            return
        p0 = w.P[best[1]][0]
        j = min(range(len(pts)), key=lambda j: (km(w.xyz(pts[j][0], pts[j][1]), p0), j))
        e['xy'] = [pts[j][0], pts[j][1]]
        ix = sorted({(len(pts) - 1) * i // 8 for i in range(9)} | {j})
        e['g'] = [v for i in ix for v in pts[i][:2]]
        e['s'] = min(175, max(p[2] for p in pts[max(0, j - 4):j + 4]) * K // 1000)
        r = self.settle(e, H, wind=e['s'])
        for c in sorted(H):
            if w.onr[c] and w.co[c][4] >= 250 and key(k, 6, c) % 1000 < 170:
                i, p = w.onr[c][0]
                self.kid(r, self.y, 'flood', riv=i, i=p, size=1)
                break

    def flood(self, e):
        w, k, d = self.w, e['key'], self.d
        free = 'c' in e
        if free:
            c = e['c']
            r, p = w.onr[c][0] if w.onr[c] else (None, None)
        elif 'riv' in e:
            r, p = e['riv'], e['i']
        else:
            j = find(self.RC, key(k, 1) % self.RC[-1])
            r, p, e['size'], top = self.RL[j]
            up = w.W['riv'][r][2][p:p + 6]
            c = w.W['riv'][r][2][p]
            if 'lim' in e and k >= e.pop('lim') * self.risk(self.y)[1][c][1] / 1000:      # 改過的氣候：這裡沒有那麼容易淹
                return
            pl = sum(min(1000, self.people(u) * 1000 // max(1, w.co[u][8]) // 55) if 'water' in self.tech(u) else 0 for u in up) // len(up)
            s = self.R.get(self.realm(c))
            od = s['order'] if s else 700
            v = X.levee(e['size'], w.W['riv'][r][1], pl, 1000 if 'state' in self.off else min(1000, od + 150)) * (1000 + X.P['WARM'] * self.warm_(self.y) // 1000) // 1000
            if key(k, 2) % (top * 5 // 4) >= v:
                return
        sz = e['size']
        cs = [c] if p is None else [w.W['riv'][r][2][x] for x in range(p, max(-1, p - {1: 1, 2: 3, 3: 6}[sz]), -1)]
        H, std, dead = {}, 0, 0
        for j, c in enumerate(cs):
            t = self.gt(self.tech(c))
            pl = max(w.co[c][4], 300 if free else 0) * (100 - 12 * j) // 100
            g, how = X.guard('flood', t)
            g = min(2000, g * d['dyke'] // 1000)
            a = X.breach(sz, pl * FLOODED[sz] // 1000, frozenset()) * (3 if e.get('burst') and j == 0 else 1)
            std = max(std, a)
            v = min(60000, a * g // 1000)
            dead += self.people(c) * v // 100000
            H[c] = ([('flood', v)], min(300, {1: 15, 2: 50, 3: 120}[sz] * min(1000, g) // 1000), how, X.outage(pl * sz // 3 * 2, t), X.damage(pl * {1: 20, 2: 45, 3: 80}[sz] // 100 * min(1000, g) // 1000, t), min(900, pl * {1: 250, 2: 500, 3: 1000}[sz] // 600 * (300 + 7 * min(1000, g) // 10) // 1000))
        self.cnt.setdefault(('riv%s' % r, (self.y - self.y0) // 50), [0, 0, 0, 0, 0, 0])[sz - 1] += 1
        if not (e.get('cast') or std >= 900 or dead >= 20000):
            if dead:
                self.small('flood', dead)
            return
        e['xy'] = w.W['pt'][cs[0]][:2]
        e['g'] = cs
        e['s'] = sz
        if r is not None:
            e['r'] = r
        i = self.settle(e, H, size=sz)
        c = cs[-1]
        if w.co[c][5] and key(k, 3) % 1000 < 240 and 'electric' not in self.tech(c) and X.follow('flood', marsh=True, years=1):
            self.kid(i, self.y + 1, 'locust', c=c, years=1)
        if H[c][0][0][1] >= 600 and key(k, 4) % 1000 < 60:
            self.kid(i, self.y + 1, 'plague', c=c, fresh=0)

    def drought(self, e):
        w, k = self.w, e['key']
        if 'c' in e:
            c0, sz, yr, R = e['c'], e['size'], e['years'], e.get('R') or {1: 420, 2: 850, 3: 1200}[e['size']]
            az = e.get('az', 80)
        else:
            c0 = find(w.dw, key(k, 1) % w.dw[-1])
            if 'lim' in e and k >= e.pop('lim') * self.risk(self.y)[1][c0][0] / 1000:
                return
            u = key(k, 2) % 100
            sz = 1 if u < 62 else 2 if u < 93 else 3
            yr = {1: 1, 2: 2, 3: 3}[sz] + key(k, 3) % {1: 2, 2: 2, 3: 3}[sz]
            az = key(k, 4) % 180
            R = {1: 420, 2: 850, 3: 1200}[sz] * (800 + key(k, 5) % 401) // 1000
        S = w.S
        a = az * 32768 // 360
        sn, cs = S[a] / 1000000, S[(a + 8192) % 32768] / 1000000
        x0, y0 = w.W['pt'][c0][:2]
        cl = S[(8192 - y0 + 8192) % 32768] / 1000000
        L, core = {}, 0
        for c in range(w.n):
            x, y = w.W['pt'][c][:2]
            dx, dy = (x - x0) * 1.2213 * cl, (y0 - y) * 1.2213
            u, v = (dx * sn + dy * cs) / R, (dx * cs - dy * sn) / (R * 0.62)
            q = 1000 - (u * u + v * v) * 1000
            if q >= 150:
                L[c] = X.dry(sz, int(q), w.co[c][0])
        std = max(X.hunger(L[c], yr, 260, 0)[1] for c in L)
        F = self.starve(L, yr, None, e)
        dead = sum(self.people(c) * F[c][0] // 100000 for c in F)
        if not (e.get('cast') or std >= 4000 or dead >= 50000):
            if dead:
                self.small('drought', dead)
            return
        H = {}
        for c in L:
            if F[c][0] >= 200 or L[c] >= 200:
                H[c] = ([('drought', F[c][0])], F[c][1], None, 0, X.damage(L[c] // 20, self.gt(self.tech(c))), min(900, L[c] // 3 + F[c][2]))
        e.update(xy=[x0, y0], g=[R, az], s=yr, z=sz)
        i = self.settle(e, H, years=yr, size=sz)
        z = [c for c in H if w.co[c][5] and L[c] >= 180 and 'electric' not in self.tech(c)]
        if z and X.follow('drought', marsh=True, years=yr) and key(k, 6) % 1000 < 650:
            self.kid(i, self.y + yr - 1, 'locust', c=max(z, key=lambda c: (L[c], -c)), years=min(3, yr - 1))
        if H:
            c = max(sorted(H), key=lambda c: (H[c][0][0][1], -c))
            if H[c][0][0][1] >= 6000 and key(k, 7) % 1000 < 220:
                self.kid(i, self.y + yr, 'plague', c=c, fresh=0)

    def locust(self, e):
        w = self.w
        R = 230 + 130 * e['years']
        o = w.P[e['c']][0]
        L = {}
        for c in range(w.n):
            d = km(w.P[c][0], o)
            if d < R and 150 <= w.co[c][0] <= 960 and w.co[c][1] < 140:
                L[c] = X.swarm(e['years']) * (1000 - 600 * d * d // (R * R)) // 1000
        F = self.starve(L, 1, 60, e)
        H = {c: ([('locust', F[c][0])], F[c][1], None, 0, 0, L[c]) for c in L if F[c][0] >= 100 or L[c] >= 150}
        if not H:
            return
        e.update(xy=w.W['pt'][e['c']][:2], g=[R], s=e['years'])
        self.settle(e, H, years=e['years'])

    def plague(self, e):
        w, k, d = self.w, e['key'], self.d
        if 'c' in e:
            c0 = e['c']
        else:
            W_ = [min(1000000, w.T[self.q][c]) * (2 if w.co[c][0] < 500 else 1) for c in range(w.n)]
            s = sum(W_)
            if s <= 0:
                return
            a = key(k, 1) * s // 4294967296
            c0 = 0
            while a >= W_[c0]:
                a -= W_[c0]
                c0 += 1
        fresh = e.get('fresh', int(key(k, 2) % 1000 < (130 if self.y > -600 else 40)))
        K = 2200 if fresh else 16000
        lim = 8000 if fresh else 3000
        D, via, Q, done = {c0: 0}, {c0: -1}, [c0], []
        fin = set()
        while Q:
            v = heapq.heappop(Q)
            t0, a = v // 1000, v % 1000
            if a in fin:
                continue
            fin.add(a)
            done.append(a)
            ta = self.tech(a)
            for b, l, i in w.nb[a]:
                g = self.edge(i) * d['trade'] // 1000
                if key(k, 3, min(a, b), max(a, b)) % 1000 >= 1000 * g // (g + K):
                    continue
                tb = self.tech(b)
                sp = 20000 if 'electric' in ta and 'electric' in tb else 8000 if 'rail' in ta and 'rail' in tb else 1600 if w.co[a][7] and w.co[b][7] and 'ship' in ta else 520
                t1 = t0 + 1000 * l // sp + 50
                if t1 <= lim and t1 < D.get(b, 99999):
                    D[b] = t1
                    via[b] = a
                    heapq.heappush(Q, t1 * 1000 + b)
        if len(done) < 4 and not e.get('cast') and 'frm' not in e:
            return
        H = {}
        for c in done:
            t = self.gt(self.tech(c))
            if self.helped() >= 100:
                t = t | {'electric'}
            v = min(70000, X.sick(fresh, 600 + key(k, 4, c) % 801, X.fade(self.imm[c], self.y - self.imy[c]), t) * d['germ'] // 1000)
            H[c] = ([('plague', v)], min(60, v // 150), X.guard('plague', t)[1], 0, 0, min(500, (150 if fresh else 60) + v // 80))
        e.update(xy=w.W['pt'][c0][:2], s=fresh, way={c: (via[c], min(89, D[c] // 100)) for c in done})
        self.settle(e, H, fresh=fresh)
        for c in done:
            self.imm[c] = X.P['IMMUNE']
            self.imy[c] = self.y

    def solar(self, e):
        w = self.w
        u = key(e['key'], 1) % 100
        f = e.get('force') or (1 if u < 60 else 2 if u < 90 else 3)
        H = {}
        for c in range(w.n):
            t = self.tech(c)
            if 'electric' in t:
                l = f * (70 + abs(8192 - w.W['pt'][c][1]) * 40 // 1000)
                if l >= 100:
                    a = X.outage(l, t)
                    H[c] = ([('solar', a * l // 4000)], 0, None, a, X.damage(l // 12, t), l)
        e.update(xy=None, s=f)
        self.settle(e, H, force=f)

    # ---------- 從頭跑到尾 ----------
    def steps(self, every=100):
        """一段一段跑，每 every 年交回一次現在的年份，讓網頁可以更新進度。"""
        w = self.w
        at = set(w.Y)
        for y in range(self.y0, self.y1 + 1):
            self.y = y
            while self.q < w.nq - 1 and w.Y[self.q + 1] <= y:
                self.q += 1
            if (y - self.y0) % 5 == 0:
                self.govern(y)
                if self.S and (y - self.y0) % (20 if y < 1500 else 10 if y < 1800 else 5) == 0:
                    self.S.step()
            if y in at:
                self.snap()
            if y < self.y1 and y:
                L = self.wait.pop(y, [])
                for j, e in enumerate(L):
                    e.setdefault('key', key(self.seed, 99, y, j))
                L += self.draw(y)
                while L:
                    for e in L:
                        getattr(self, e['k'])(dict(e))
                    L = self.wait.pop(y, [])
            if (y - self.y0) % every == 0:
                yield y
        for r in sorted(self.R):
            s = self.R[r]
            if not s['down']:
                self.fall(r, 8, -1, 1 << 30)

    def run(self):
        for _ in self.steps():
            pass
        return self.result()

    def hits(self, e):
        """每一縣十個字：縣 2、死十萬分之幾 2（四千以上十個一格）、走千分之幾除以四 1、靠什麼擋 1、停電幾天 1、賠幾天工 2、買賣少掉幾成 1（十個千分比一格）。
        瘟疫的停電和賠工三個字換成從哪一縣傳來 2、第幾個月 1（一年十格）。"""
        o = ''
        way = e.get('way')
        for c, N, dead, gone, how, off, dmg, cut in sorted(e['hit'], key=lambda h: (way[h[0]][1], h[0]) if way else (0, h[0])):
            d = 100000 * dead // N
            o += ch2(c) + ch2(d if d < 4000 else 4000 + (d - 4000) // 10) + ch(1000 * gone // N // 4) + ch(GK.index(how) + 1 if how else 0)
            o += (ch2(way[c][0] + 1) + ch(way[c][1]) if way else ch(off) + ch2(dmg)) + ch(cut // 10)
        return o

    def result(self):
        w = self.w
        ev = []
        for e in self.LOG:
            tot = sum(h[2] for h in e['hit'])
            c = e['c'] if e.get('cast') else max(e['hit'], key=lambda h: (h[2], -h[0]))[0] if tot else (min(range(w.n), key=lambda c: (km(w.P[c][0], w.xyz(*e['xy'])), c)) if e.get('xy') else -1)
            o = dict(y=e['y'], k=KI[e['k']], s=e['s'], c=c, d=num(tot), f=e.get('frm', -1), x=e.get('xy'), h=self.hits(e))
            for a, b in (('g', 'g'), ('vol', 'v'), ('z', 'z'), ('r', 'r')):
                if a in e and not isinstance(e[a], dict):
                    o[b] = e[a]
            if e.get('cast'):
                o['p'] = e['cast']
            ev.append(o)
        return dict(ev=ev, ms=self.MS, ts=self.TS, mv=''.join(ch2(y + 4000) + ch2(c) + ch2(j) + ch2(s) + ch2(i) for y, c, j, s, i in self.MV), st=self.ST, lo=self.LO, mo=[self.mood[r] for r in sorted(self.mood)], stat=self.stat(), cfg=dict(dial=self.d, seed=self.seed), **(dict(cl=self.K.out(), clim=self.K.L) if self.K else {}), **(dict(tc=self.S.result()) if self.S else {}))

    def stat(self):
        """各時代每十萬人一年死幾個（乘一百）、各種規模的次數、朝代"""
        w = self.w
        bp = [sum(b) for b in w.B]
        era = []
        for a, b in ((-4000, -2000), (-2000, -500), (-500, 500), (500, 1500), (1500, 1800), (1800, 1950), (1950, 2050), (2050, 3000)):
            q = 0
            while q < w.nq - 1 and w.Y[q + 1] <= (a + b) // 2:
                q += 1
            p = bp[q]
            v = [sum(self.cnt.get((k, i), (0,) * 6)[5] for i in range((a - self.y0) // 50, (b - self.y0) // 50)) for k in KK]
            era.append([a, b, 10000000 * sum(v) // p // (b - a)] + [10000000 * x // p // (b - a) for x in v])
        cn = {k: [[(self.y0 + i * 50), *self.cnt[k, i]] for i in range(115, 121) if (k, i) in self.cnt] for k in KK + ['m70', 'm75', 'm80']}
        yr = [sum(self.cnt.get(('riv0', i), (0,) * 6)[j] for i in range(68, 118)) for j in range(3)]
        ln = sorted(s[3] - s[2] for s in self.ST if s[4] < 8)
        return dict(era=era, now=self.world_t, big=cn, river=[sum(yr), yr[2]], tiny={k: self.tiny[k] for k in sorted(self.tiny)}, n={k: sum(e['k'] == k for e in self.LOG) for k in KK}, kid={k: sum(e['k'] == k and 'frm' in e for e in self.LOG) for k in KK}, life=[len(ln), sum(ln) // max(1, len(ln)), ln[len(ln) // 2] if ln else 0, ln[-1] if ln else 0], why=[sum(s[4] == i for s in self.ST) for i in (0, 1, 2, 8, 9)])


def run(world, cfg=None):
    """一次跑完。world：世界檔（dict）或 World。"""
    return Run(world if isinstance(world, World) else World(world), cfg).run()

"""科技機制：每一縣、每一樣東西，各有幾個人會、有幾本書。跟著天災機制一起跑，互相影響。

會的人會老、會帶徒弟、會死在大災裡，也會跟著逃難的人走；書會爛、會燒，也要有人讀得懂。
突破看四件事：底子齊不齊、材料到不到得了、有沒有那種想法、有多少人在想。
沒有人會、書也讀不到的時候，就是忘了；靠它吃飯的別的東西跟著停。
只用標準庫。每一次抽籤只看種子、年份、哪一格、哪一縣。
"""
import math

try:
    from . import tech_rules_candidate as T
except ImportError:
    import tech_rules_candidate as T

SEED = 8                                       # 平常用的種子：六十四顆裡挑的，第一次出現的年份整體很接近真實，青銅、鐵器到電腦、網路的先後也沒有顛倒。所以準不準要看 tech_compare.json 整批的結果，不能看這一顆
M32 = 0xFFFFFFFF
NODES, KEYS, KI, P = T.NODES, T.KEYS, T.KI, T.P
NK = len(KEYS)
TAG = {'water': 'canal', 'brick': 'brick', 'paper': 'print', 'ship': 'ship', 'steam': 'steam', 'rail': 'rail', 'electric': 'electric', 'net': 'net'}      # 天災機制認得的名字
ks_ = lambda L: [[KI[p] for p in q] for q in L]
ND = [dict(NODES[k], k=k, i=i, need=ks_(NODES[k]['need']), live=ks_(NODES[k]['live']), mode=KI[NODES[k]['mode']] if NODES[k]['mode'] else -1, stuff=[T.SK.index(s) for s in NODES[k]['stuff']],
           aid=[(KI.get(a, a), v) for a, v in NODES[k]['aid'].items()], odd=[(KI.get(a, a), v) for a, v in NODES[k]['odd'].items()], think=NODES[k]['lane'] == 0,
           by=(KI[T.BY[k][0]], T.BY[k][1]) if k in T.BY else None, hurt=T.HURT.get(k), coast=k in T.COAST, given=k in T.GIVEN, court=k in T.COURT) for i, k in enumerate(KEYS)]
NEEDM = [T.STUFF[k][1] for k in T.SK]


def mix(h, v):
    h = ((h ^ (v & M32)) * 0x9E3779B1) & M32
    h = ((h ^ (h >> 15)) * 0x85EBCA77) & M32
    return h ^ (h >> 13)


def ch(v):
    return chr(35 + max(0, min(89, v)))


def ch2(v):
    v = max(0, min(8099, v))
    return ch(v // 90) + ch(v % 90)


def levels(h=None):
    """每一格多難。h：要改的幾格，{代號: 難度乘十}，半級一格，0 到 90。"""
    o = [d['hard'] for d in ND]
    for k, v in (h or {}).items():
        if k not in KI:
            raise ValueError('樹上沒有：' + k)
        if v != int(v) or not 0 <= v <= 90 or v % 5:
            raise ValueError(NODES[k]['name'] + '的難度要在 0 到 9，半級一格')
        o[KI[k]] = v / 10
    return o


def dials(d=None):
    o = {k: v[1] for k, v in T.DIALS.items()}
    for k, v in (d or {}).items():
        if k not in T.DIALS:
            raise ValueError('不認得的數字：' + k)
        if v != int(v) or not T.DIALS[k][2] <= v <= T.DIALS[k][3]:
            raise ValueError(T.DIALS[k][0] + '超出範圍')
        o[k] = int(v)
    return o


def whole(x, u):
    """小數抽籤取整。u：0..999"""
    if x <= 0:
        return 0
    a = math.floor(x)
    return a + (1 if (x - a) * 1000 > u else 0)


class Tech:
    """run：天災機制的 Run。off：'loss' 忘不掉（會的人不會死光）、'mind' 不用想法、'ore' 不缺材料、'book' 沒有書。"""

    def __init__(self, run, dial, seed, off, hard=None):
        self.hard = levels(hard)
        self.r, self.d, self.seed, self.off = run, dials(dial), seed, off
        w = run.w
        n = self.n = w.n
        tw = self.tw = w.W['tw']
        z = lambda v=0: [[v] * n for _ in range(NK)]
        self.men, self.book, self.on, self.since, self.tool, self.dry, self.st, self.wh, self.wr = z(), z(), z(False), z(), z(), z(), z(), z(), z(-1)
        self.had = z(False)
        self.skill = z()                                       # 一開始有多熟，看怎麼學會的
        self.known = [0] * NK                                  # 幾縣曾經會過
        self.ev = [[''] * n for _ in range(NK)]
        self.odd = z()
        self.cut = [1.0] * n
        self.burn = [1.0] * n
        self.bad = [(1.0, 0, -1)] * n                          # 這一步裡最傷的一次：(剩幾成, 5 天災或 6 國家垮, 哪一場)
        self.come = [[] for _ in range(n)]
        self.sick = [-99999] * n                               # 上一次大瘟疫
        self.shook = [-99999] * n                              # 上一次大地震
        self.fell = [-1] * n                                   # 上一次國家垮，是哪一次
        self.mess = [0] * n                                    # 這一步裡垮過幾次
        self.have = [set() for _ in range(n)]
        self.tags = [frozenset()] * n
        self.n_on = [0] * NK
        self.n_men = [0] * NK
        self.first = [None] * NK
        self.world = []                                        # 天下第一次、天下失傳、重新想出來
        self.count = [[] for _ in range(NK)]
        self.lost_n = [0] * NK                                 # 縣裡忘了幾次
        self.q = -1
        self.last = run.y0 - 20
        self.dead = [False] * NK
        self.gone = (-1, -1, 0, -1)

    # ---------- 材料到不到得了 ----------
    def reach(self, q):
        """每一縣拿得到多少：從產地到這裡，一路上最窄的那一段一年過幾馱。"""
        w, n = self.r.w, self.n
        V = w.W['EV']
        s = w.W['E'][q]
        ore = self.tw['ore']
        up = list(range(n))
        kids = [[c] for c in range(n)]
        own = list(ore)
        o = [[999999999 if ore[c] >> m & 1 else 0 for c in range(n)] for m in range(len(T.SK))]
        L = sorted(((ord(s[i]) - 35, i) for i in range(len(w.ed)) if s[i] != '#'), key=lambda x: (-x[0], x[1]))
        for v, i in L:
            a, b, _ = w.ed[i]
            a, b = up[a], up[b]
            if a == b:
                continue
            for x, y in ((a, b), (b, a)):
                g = own[x] & ~own[y]
                m = 0
                while g:
                    if g & 1:
                        for c in kids[y]:
                            o[m][c] = V[v]
                    g >>= 1
                    m += 1
            if len(kids[a]) < len(kids[b]):
                a, b = b, a
            for c in kids[b]:
                up[c] = a
            kids[a] += kids[b]
            own[a] |= own[b]
        return o

    # ---------- 天災和亂世帶走什麼 ----------
    def hit(self, c, kind, dead, gone, people, hard, ref):
        """這一縣死了幾個、走了幾個；hard：受災多重，千分比。"""
        if 'loss' in self.off:
            return
        a = max(0.0, 1 - min(1000, 1000 * dead * P['TOLL'].get(kind, 1000) // 1000 // people) / 1000 - gone / people)
        self.cut[c] *= a
        self.burn[c] *= 1 - P['BURN'][kind] * min(1000, hard) / 1000000
        if a < self.bad[c][0]:
            self.bad[c] = (a, 6 if kind == 'war' else 5, ref)
        if kind == 'plague':
            self.sick[c] = self.r.y
        if kind == 'quake':
            self.shook[c] = self.r.y
        if kind == 'war':
            self.mess[c] += 1
            self.fell[c] = ref

    def move(self, c, j, v, people):
        """逃難的人帶著手藝走。"""
        self.come[j].append((c, v / people))

    # ---------- 走一步 ----------
    def tag(self, c):
        return self.tags[c]

    def old(self, d, c):
        """已經被新的東西取代了：剩不到一半的人在做"""
        return bool(d['by']) and d['by'][1] < 500 and self.on[d['by'][0]][c]

    def want(self, d, c, pop):
        """這裡養得起幾個人專門做這個。被別的東西取代以後變少"""
        v = pop * d['share'] / 1000000
        if d['court'] and not self.r.realm(c):
            v = v * .15
        return v * d['by'][1] / 1000 if d['by'] and self.on[d['by'][0]][c] else v

    def usable(self, d, c, pop, tr, was):
        """底子、材料、人口。回傳 0 可以、7 缺材料、8 缺底子、14 人太少養不起"""
        for q in d['live'] if was else d['need']:
            if not any(self.on[p][c] for p in q):
                return 8
        if d['coast'] and not self.r.w.co[c][7]:
            return 8
        if pop < d['pop'] * (600 if was else 1000) or not was and self.want(d, c, pop) < 2:
            return 14
        if 'ore' not in self.off:
            for m in d['stuff']:
                v = max(2, pop * NEEDM[m] // 1000000)
                if self.mat[m][c] * tr // 1000 * self.d['ore'] // 1000 < (v // 3 or 1 if was else v):
                    return 7
        return 0

    def step(self):
        r, n, y = self.r, self.n, self.r.y
        w, D = r.w, self.d
        dt = y - self.last
        self.last = y
        if self.q != r.q:
            self.q = r.q
            self.mat = self.reach(r.q)
        men, book, on, st, have = self.men, self.book, self.on, self.st, self.have
        pop = [r.people(c) for c in range(n)]
        tr = [r.tr(c) for c in range(n)]
        lk = w.lk[r.q]
        # 來往：每縣和鄰縣多密
        r.edge(0)
        V = r.E['v']
        wire = [1 + sum(v for k, v in T.WIRE if on[KI[k]][c]) for c in range(n)]
        near = []
        for c in range(n):
            a = []
            for j, _, i in w.nb[c]:
                v = V[i] * min(tr[c], tr[j]) // 1000
                if v > 0:
                    a.append((j, T.meet(math.isqrt(v)) * min(wire[c], wire[j]) * D['talk'] / 1000000))
            near.append(a)
        lit, craft, wise, calm, pen = [], [], [], [], []
        W_ = KI['write']
        for c in range(n):
            v = T.pick(T.LIT, have[c]) if on[W_][c] else 0
            lit.append(pop[c] * v // 1000)
            craft.append(math.isqrt(pop[c] * P['CRAFT'] // 1000))
            wise.append(math.isqrt(lit[c]))
            pen.append(lit[c] * T.pick(T.COPY, have[c]) * D['copy'])
            z = w.own[c][r.q]
            s = r.R.get(r.realm(c)) if z else None
            calm.append((1000 if not z else 600 + s['order'] // 2 if s and not s['down'] else 600) * (500 + lk[c]) // 1000)
        # 逃難的人：先看他們走以前會什麼
        bring = [{} for _ in range(n)]
        for c in range(n):
            for a, f in self.come[c]:
                for i in range(NK):
                    m = men[i][a]
                    if m:
                        bring[c][i] = bring[c].get(i, 0) + m * f
            self.come[c] = []
        nomind, nobook, noloss = 'mind' in self.off, 'book' in self.off, 'loss' in self.off
        for d in ND:
            i, k = d['i'], d['k']
            M, B, O, S_, H = men[i], book[i], on[i], st[i], self.had[i]
            seen = self.known[i] > 0
            if not d['given'] and not seen and (any(all(self.n_on[p] == 0 for p in q) for q in d['need']) or y < -3990):
                continue
            head = 1000 if d['think'] else 700 if d['mode'] >= 0 else 300 if d['hand'] == 0 else 0
            go = T.GO[d['go']] / 1000
            spread = P['ODD'] * max(1, self.hard[i]) if d['odd'] else 0
            tot = 0
            for c in range(n):
                m, was = M[c], O[c]
                if d['given'] and not H[c]:
                    if k == 'write':
                        if y < self.tw['write'][c]:
                            continue
                    elif k != 'myth' and y < self.tw['farm'][c]:
                        continue
                    M[c] = max(3, pop[c] * d['share'] // 1000000)
                    v = max(r.y0, self.tw['write'][c] if k == 'write' else self.tw['farm'][c] if k != 'myth' else r.y0)
                    self.turn(d, c, 12 if k == 'write' else 11, True, v)
                    self.mark(i, c, 3, 12 if k == 'write' else 11, -1, v)
                    tot += M[c]
                    continue
                if k == 'farm':
                    continue
                ready = -1
                u = mix(mix(self.seed + 1000 * i, y), c)
                cause, ref = 0, -1
                if m == 0:
                    # ---------- 沒有人會：學、看書、自己想 ----------
                    if not H[c] and not B[c]:
                        ok = all(any(on[p][c] for p in q) for q in d['need'])
                        if not ok:
                            if S_[c] == 0 and seen:
                                x = 0
                                for j, v in near[c]:
                                    if O[j]:
                                        x += v
                                if x > 0 and T.odds(go * 8 * x, dt) * 1000 > u % 1000:
                                    self.mark(i, c, 1, 0, -1)
                            continue
                    ready = self.usable(d, c, pop[c], tr[c], False)
                    x = 0
                    if seen:
                        for j, v in near[c]:
                            if M[j] > 0 and O[j]:
                                x += v
                    if S_[c] == 0 and x > 0 and T.odds(go * 8 * x, dt) * 1000 > u % 1000:
                        self.mark(i, c, 1, 0, -1)
                    b = bring[c].get(i, 0)
                    if b and whole(b, mix(u, 1) % 1000):
                        m, cause = whole(b, mix(u, 1) % 1000), 4
                    elif ready == 0 and not (d['think'] and not lit[c]):
                        g = go * x * (D['open'] / 1000 if d['think'] else 1)
                        if spread:                                      # 自己也看過怪事的地方，比較快信
                            g = g * (400 + 600 * min(1, self.odd[i][c] / spread)) / 1000
                        if x > 0 and T.odds(g, dt) * 4294967296 > mix(u, 2):
                            m, cause = 2 + mix(u, 3) % 3, 2
                        elif B[c] > 0 and lit[c] > 0 and T.odds(T.READ[d['hand']] / 1000 * P['STUDY'] / 1000 * min(3, B[c]) / 3, dt) * 4294967296 > mix(u, 4):
                            m, cause = 1 + mix(u, 3) % 3, 3
                        elif not d['given']:
                            aid = 0
                            for a, v in d['aid']:
                                if a == 'plague':
                                    aid += v if y - self.sick[c] < 60 else 0
                                elif a == 'quake':
                                    aid += v if y - self.shook[c] < 60 else 0
                                elif on[a][c]:
                                    aid += v
                            full = 1000
                            if spread:
                                a = self.odd[i][c] + self.puzzle(d, c, dt, lk) * (1 + wise[c] / P['EYES'])
                                self.odd[i][c] = a
                                a = min(1000, 1000 * a // spread)
                                full = a * a // 1000
                            p_ = T.spark(craft[c], wise[c], head, self.hard[i], aid, nomind or d['mode'] < 0 or on[d['mode']][c], S_[c] > 0, full) * D['spark'] / 1000 * calm[c] / 1000 * (D['open'] / 1000 if d['think'] else 1) * self.able(d, c)
                            if T.odds(p_, dt) * 4294967296 > mix(u, 5):
                                m, cause = 2 + mix(u, 6) % 3, 1
                    if m == 0:
                        if spread and ready:
                            self.odd[i][c] = self.odd[i][c] * self.burn[c]
                        if B[c]:
                            v = pen[c] * T.WROTE[d['hand']] / 5000000000
                            B[c] = 0 if nobook else whole(T.shelf(T.rot(B[c] * self.burn[c], dt, D['keep']), v, dt) if lit[c] else T.rot(B[c] * self.burn[c], dt, D['keep']), mix(u, 7) % 1000)
                        self.settle_(d, c, 0, was, ready, cause, ref, near, lit, y, dt)
                        continue
                else:
                    # ---------- 有人會：大災帶走一些，剩下的帶徒弟 ----------
                    b = bring[c].get(i, 0)
                    v = m * self.cut[c] + b
                    if noloss:
                        v = max(1, v)
                    ready = self.usable(d, c, pop[c], tr[c], was)
                    want = self.want(d, c, pop[c])
                    if ready:
                        want = want * P['IDLE'] / 1000
                    if k == 'write':
                        want = want * (1000 if w.own[c][r.q] else 350) / 1000
                    if want < 1:
                        want = want if ready or self.old(d, c) else 1
                    hurt = self.cut[c] < .97
                    v = T.pupils(v, want, dt, d['hand'], B[c], D['teach'], d['think'])
                    m = whole(T.shake(v, dt, mix(u, 8) % 1000, B[c]), mix(u, 9) % 1000)
                    if noloss and m < 1:
                        m = 1
                    if m == 0:
                        cause, ref = (self.bad[c][1], self.bad[c][2]) if hurt else (6, self.fell[c]) if d['court'] and not r.realm(c) and self.fell[c] >= 0 else (self.wh[i][c] or (13 if self.old(d, c) else 9), -1)
                M[c] = m
                if lit[c] and not nobook:
                    v = pen[c] * T.WROTE[d['hand']] / 1000000000 if m else 0
                    a = T.shelf(T.rot(B[c] * self.burn[c], dt, D['keep']), v, dt)
                    if a > v * 3 and v > 20 and not on[KI['electric']][c]:
                        a = a - (a - v) * dt / (dt + 10)                    # 沒有電，存在機器裡的讀不到
                    B[c] = whole(a, mix(u, 7) % 1000)
                elif B[c]:
                    B[c] = whole(T.rot(B[c] * self.burn[c], dt, D['keep']), mix(u, 7) % 1000)
                self.settle_(d, c, m, was, ready, cause, ref, near, lit, y, dt)
                tot += m
            was_ = self.n_men[i]
            self.n_men[i] = tot
            if was_ and not tot and k != 'farm':
                c = self.gone[1] if self.gone[0] == i else -1
                self.world.append([y, i, 1, c, self.gone[2], self.gone[3], sum(B)])
                self.dead[i] = True
            self.n_on[i] = sum(O)
        for c in range(n):
            self.cut[c] = self.burn[c] = 1.0
            self.bad[c] = (1.0, 0, -1)
            self.mess[c] = 0
            t = {a for a, b in TAG.items() if on[KI[b]][c]}
            if 'electric' in t and y - self.since[KI['electric']][c] >= r.REBUILD:
                t.add('frame')
            if 'brick' in t and w.co[c][0] >= 700:
                t.add('wood')
            if 'brick' in t and w.co[c][0] < 580:
                t.add('earth')
            if t != self.tags[c]:
                self.tags[c] = frozenset(t)

    def able(self, d, c):
        """底子夠不夠熟，撐不撐得起這一樣。0..1"""
        g = P['ABLE']
        for q in d['need']:
            b = 0
            for p in q:
                if self.on[p][c]:
                    v = T.grade(self.r.y - self.since[p][c], self.skill[p][c], ND[p]['hand'], self.d['ripe'])
                    if v > b:
                        b = v
            if b < g:
                g = b
        return g / P['ABLE']

    def puzzle(self, d, c, dt, lk):
        """這幾年又多了多少舊說法解釋不了的事"""
        a = 0
        for e, v in d['odd']:
            if e == 'chaos':
                a += v * 25 * self.mess[c]
            elif e == 'trade':
                a += v * dt * lk[c] / 1000
            elif self.on[e][c]:
                a += v * dt
        return a

    def settle_(self, d, c, m, was, ready, cause, ref, near, lit, y, dt):
        """人和書都算完了，看用不用得起來；沒有人會的，做倒退判定。"""
        i = d['i']
        O = self.on[i]
        use = was
        if m > 0:
            self.tool[i][c] = 0
            if ready == 0:
                self.dry[i][c] = 0
                self.wh[i][c] = 0
                use = was or m >= 2
            elif was:
                if ready == 7:
                    if not self.dry[i][c]:
                        self.dry[i][c] = y or 1
                    if y - self.dry[i][c] + dt >= P['SLACK']:
                        use = False
                else:
                    use = False
                if not use:
                    cause = cause or ready
                    self.wh[i][c], self.wr[i][c] = ready, -1
            elif not self.wh[i][c] in (7, 8, 14):
                self.wh[i][c], self.wr[i][c] = ready, -1
        elif was:
            if not self.tool[i][c]:
                self.tool[i][c] = y + d['life'] or -1
                self.wh[i][c], self.wr[i][c] = cause, ref
            if y >= self.tool[i][c] or ready in (8, 14):
                use = False
        if m == 0 and (self.had[i][c] or was):
            near_ = any(self.men[i][j] > 0 for j, _ in near[c])
            v = T.judge(0, self.book[i][c], lit[c], near_, 1 if use else 0)
            s = dict(run=5, book=6, near=7, lost=7)[v]
        elif m == 0:
            s = self.st[i][c]
        else:
            s = (4 if self.book[i][c] else 3) if use else 2
        if use != was or m > 0 and not self.had[i][c]:
            self.turn(d, c, cause, use)
        if s != self.st[i][c]:
            if s >= 5 and self.st[i][c] in (2, 3, 4):
                self.gone = (i, c, cause or self.wh[i][c], ref)
            if s in (6, 7) and self.st[i][c] in (2, 3, 4, 5):
                self.lost_n[i] += 1
                if not cause:
                    cause, ref = self.wh[i][c], self.wr[i][c]
            if s == 7 and self.st[i][c] == 6:
                cause = 10
            self.mark(i, c, s, cause, ref)

    def turn(self, d, c, cause, use, year=None):
        """用得起來，或者停了"""
        i, r = d['i'], self.r
        y = r.y if year is None else year
        if use and not self.on[i][c]:
            self.since[i][c] = y
            self.skill[i][c] = P['START'].get(cause, 450)
            self.have[c].add(d['k'])
        if not use and self.on[i][c]:
            self.have[c].discard(d['k'])
            if d['hurt'] and not (d['by'] and self.on[d['by'][0]][c]):
                a, b = d['hurt']
                if a:
                    r.setm(c, r.now(c) * (1000 - a) // 1000)
                r.sett(c, r.tr(c) * (1000 - b) // 1000)
        self.on[i][c] = use
        if not self.had[i][c]:
            self.had[i][c] = True
            self.known[i] += 1
        if self.first[i] is None and self.men[i][c] > 0:
            self.first[i] = [y, c, cause, [[KEYS[e] if isinstance(e, int) else e, y - self.since[e][c] if isinstance(e, int) else 0] for e, _ in d['odd'] if not isinstance(e, int) or self.on[e][c]], [KEYS[a] for a, _ in d['aid'] if isinstance(a, int) and self.on[a][c]]]
            self.world.append([y, i, 0, c, cause, -1, 0])
        elif self.dead[i] and self.men[i][c] > 0:
            self.dead[i] = False
            self.world.append([y, i, 2, c, cause, -1, self.book[i][c]])

    def mark(self, i, c, s, cause, ref, year=None):
        """寫下這一縣的狀態變了：年 2、狀態 1、原因 1；天災和國家垮再加哪一場 2。"""
        self.st[i][c] = s
        self.ev[i][c] += ch2((self.r.y if year is None else year) + 4000) + ch(s) + ch(cause) + (ch2(ref + 1) if cause in (5, 6) else '')

    def snap(self):
        for i in range(NK):
            self.count[i] += [self.n_on[i], self.n_men[i], sum(self.book[i])]

    def result(self):
        return dict(ev=self.ev, first=self.first, world=self.world, count=[[num(v) for v in a] for a in self.count], lost=self.lost_n, dial=self.d, seed=self.seed)


def num(v):
    """只留兩位有效數字。"""
    if v < 100:
        return v
    p = 10 ** (len(str(v)) - 2)
    return (v + p // 2) // p * p

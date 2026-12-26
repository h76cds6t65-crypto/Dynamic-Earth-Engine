"""權力交接：當家的人走了，位子給誰。

地圖上的一縣一年 → 這裡是哪一種政體、哪個時代 → 照哪一套規矩交接 → 從公元前四千年到三千年，一任一任推下來。
規矩的文字和比例在 content/world/heir.txt，這支只做挑選和計算。只讀地圖的資料，不寫回去。

想法：
1. 規矩看政體和時代，一共十九套。每一套寫好：誰能接、誰決定、位子空幾天、小孩能不能接、不得善終的有多少。
2. 規矩只是底。真正的結果還要看那天的情況：有幾個孩子、多大、定好了沒有、有沒有功高的將軍、民心好不好。odds() 就算這個。
3. 地圖上的朝代不能改。朝代中間換人，換來換去還是這一家；朝代結束那年，這一家就沒有了，中間空著的年份是大家在搶。
4. 親戚關係會傳到長相：兒子女兒像上一位，弟弟和上一位同父母，推舉出來的不是一家人。

全部整數，只用標準函式庫。網頁版 page/heir_core.js 逐函式對應，tests/test_heir.py 比對兩邊。史料和假設寫在 docs/map/HEIR_RULES.md。
"""
import json, pathlib
from . import world_candidate as X
CODE = 'son any bro kin queen pick lot vote vice fight coup'.split()
HOLD = dict(son=90, any=80, bro=76, kin=68, queen=56, pick=80, lot=86, vote=92, vice=86, fight=38, coup=30)   # 十年以後還是這個人（或照規矩換）的機會，百分比，設計值
LIFE = dict(stone=(36, 22, 20), iron=(36, 22, 22), song=(38, 22, 22), clean=(46, 22, 22), now=(58, 18, 20))   # 當家的人活到幾歲：底、兩次抽
def clamp(v, a, b): return max(a, min(b, v))

class Heir:
    def __init__(s, w, F):
        s.w, s.F = w, F; s.by = {(r['form'], e): k for k, r in F['set'].items() for e in r['era']}; s.ch = {}
    def key(s, c, y): return s.by[s.w.form(c, y), s.w.era(c, y)]
    def home(s, k): w = s.F['set'][k]['w']; return w['son'] + w['any'] + w['bro'] + w['kin'] >= 500     # 位子留在一家人裡
    def odds(s, k, o):
        """那天的情況 → 每一種結果的千分比。o：kids 孩子幾歲（大到小）、named 定好了沒有、bro 有沒有成年的兄弟、mom 太后強不強、gen 有沒有功高的將軍、mood 民心 0–100"""
        S = s.F['set'][k]; w = dict(S['w']); L = o['kids']; G = [a for a in L if a >= 18]; md = clamp(o['mood'], 0, 100)
        if w['son'] + w['any']:
            if not L:
                t = w['son'] + w['any']; w['son'] = w['any'] = 0; b = t * 55 // 100 if o['bro'] else 0; w['bro'] += b; w['kin'] += t - b
            else:
                if not G and not S['kid']:
                    t = (w['son'] + w['any']) * 70 // 100; a = min(t, w['any']); w['any'] -= a; w['son'] -= t - a; w['bro' if o['bro'] else 'kin'] += t
                if o['named']: t = w['any'] * 70 // 100; w['any'] -= t; w['son'] += t; w['fight'] = w['fight'] * 55 // 100
                else: t = w['son'] * 60 // 100; w['son'] -= t; w['any'] += t; w['fight'] = w['fight'] * 16 // 10
                if len(G) > 2: w['fight'] = w['fight'] * (6 + len(G)) // 8
                if not G: w['coup'] = w['coup'] * (5 if o['gen'] else 3) // 2
                if o['mom'] and not G: w['queen'] = w['queen'] * 3 + 10
            if not o['bro']: t = w['bro']; w['bro'] = 0; w['any' if L else 'kin'] += t
        if o['gen']: w['coup'] = w['coup'] * 25 // 10 + 20
        w['fight'] = w['fight'] * (160 - md) // 100; w['coup'] = w['coup'] * (160 - md) // 100
        T = sum(w.values()); r = {c: w[c] * 1000 // T for c in CODE}; b = max(CODE, key=lambda c: (r[c], -CODE.index(c))); r[b] += 1000 - sum(r.values()); return r
    def hold(s, k, o):
        """十年以後，位子還照規矩坐著的機會（百分比）"""
        r = s.odds(k, o); L = o['kids']; G = [a for a in L if a >= 18]; t = sum(r[c] * HOLD[c] for c in CODE) // 1000; t -= 16 if s.home(k) and L and not G and s.F['set'][k]['kid'] else 0
        return clamp(t - (6 if o['gen'] else 0) + (o['mood'] - 60) // 6, 5, 97)
    def dyn(s, c): r = next((int(i) for i, p in s.w.H['pol'].items() if p['cap'] == c + 1), 0); return r, sorted([d[2], d[3], d[1]] for d in s.w.Z['st'] if d[0] == r and d[2] < d[3]) if r else []
    def chain(s, c):
        """這個縣（或以它為都城的國）歷任當家的人，從公元前四千年起。一人一筆"""
        if c in s.ch: return s.ch[c]
        H = X.h32; r0, D = s.dyn(c); L = []; y = -4120 - H('hr', c) % 25; g = 0; hs = 0; q9 = {}
        def key(y):
            q = s.w.q(clamp(y, -4000, 2990)); return q9.setdefault(q, s.key(c, s.w.Y[q]))
        while y < 3060:
            R = lambda m, *p: H('hr', c, g, *p) % m; k = key(y); S = s.F['set'][k]; era = s.w.era(c, clamp(y, -4000, 2990)); p = L[-1] if L else None
            now = next((d for d in D if d[0] <= y < d[1]), None); nxt = min([d[0] for d in D if d[0] > y] + ([now[1]] if now else []) + [99999]); gap = bool(D) and not now and D[0][0] < y < D[-1][0] and s.w.own(c, clamp(y, -4000, 2990)) == r0   # 都城被別國佔著的年份，不算自己家在搶
            o = dict(kids=[], named=0, bro=0, mom=0, gen=0, mood=60); rel = 'none'; age = 0; sx = int(R(1000, 'sx') < S['fem']); lo, hi = S['age']
            if p is None: how = 'first'
            elif gap: how = 'war'
            elif now and now[0] == y: how = 'new'
            else:
                md = 60 if not now else 72 - 40 * (y - now[0]) // max(1, now[1] - now[0]) - (14 if now[1] - y < 15 else 0); a = y - p['born']; big = k[:7] in ('dynasty', 'nomad.o', 'nomad.s'); m = 1 + R(4, 'n') if p['sex'] else 2 + R(8, 'n') if big else 1 + R(5, 'n'); z = a - 19 - R(11, 'k0')
                for i in range(m):
                    if z > 0 and R(100, 'kl', i) < 74: o['kids'].append(min(z, a - 15))
                    z -= 1 + R(4, 'kd', i)
                o.update(named=int(R(1000, 'nm') < S['nm']), bro=int(R(100, 'br') < 46), mom=int(R(100, 'mm') < 40), gen=int(R(100, 'gn') < 16), mood=clamp(md - (12 if p['reg'] else 0), 0, 100)); w = s.odds(k, o)
                if p['end'] in ('kill', 'out'): w = {i: v * (3 if i in ('fight', 'coup') else 1) for i, v in w.items()}
                r = R(sum(w.values()), 'how'); how = CODE[0]
                for i in CODE:
                    r -= w[i]
                    if r < 0: how = i; break
                K = o['kids'] if S['kid'] else [a for a in o['kids'] if a >= 18]; near = 'bro' if o['bro'] else 'neph'
                if how in ('son', 'any') and not K: how = 'bro' if o['bro'] else 'kin'                             # 這裡不要小孩接，孩子都還小
                if how == 'son': rel, age = 'child', K[0]
                elif how == 'any': G = [a for a in K if a >= 18] or K; rel, age = 'child', G[R(len(G), 'pk')]
                elif how == 'bro': rel = 'bro'
                elif how == 'kin': rel = 'neph'
                elif how == 'queen': rel = 'child' if K and K[0] >= 18 and R(100, 'dq') < 35 else 'wife'; age = K[0] if rel == 'child' else 0; sx = 1
                elif how == 'fight': G = [a for a in K if a >= 18]; j = R(100, 'fw'); rel, age = ('child', G[R(len(G), 'pk')]) if G and j < 62 else (near, 0)
                elif how == 'coup' and (now or s.home(k)): rel, age = ('child', K[-1]) if K and S['kid'] and R(100, 'cw') < 45 else (near, 0)
                if rel == 'bro': age = max(14 if S['kid'] else 18, y - p['born'] - 1 - R(14, 'ag'))
                elif rel == 'neph': age = clamp(y - p['born'] - 18 - R(16, 'ag'), 5 if S['kid'] else 18, 50)
                elif rel == 'wife': age = clamp(y - p['born'] - R(12, 'ag'), 20, 70)
            if not age: age = lo + R(hi - lo + 1, 'ag')
            if how in ('first', 'new', 'war'): age = 28 + R(22, 'ag')
            if rel in ('none', 'wife'): hs += 1
            root = p['root'] if p and rel == 'wife' else g; pa = -1 if rel in ('none', 'wife') else p['root'] if rel == 'child' else L[p['root']]['pa'] if L[p['root']]['pa'] >= 0 else p['root']; h = hs if rel in ('none', 'wife') else L[p['root']]['hs']
            born = y - age; reg = max(0, 18 - age); u, v, x = LIFE[era]; nat = max(y + 1, born + u + R(v, 'd1') + R(x, 'd2')); end = 'die'
            if age < 15 and era in ('stone', 'iron', 'song') and R(100, 'dk') < 20: nat = y + 1 + R(10, 'dy')
            b = nat; kl = S['kill'] * (160 - o['mood']) // 100 * (3 if reg else 2) // 2 if how != 'war' else 700
            if S['term']: t = y + S['term'] * (1 + R(9, 'tm') if S['term'] < 2 else 1 + int(R(100, 'tm') < 42) + int(R(100, 'tm') < 14)); b, end = (t, 'term') if t < nat else (nat, 'die')
            if R(1000, 'kl') < kl: t = y + 1 + R(max(1, min(14, nat - y)), 'kt'); b, end = (t, 'kill' if R(100, 'ko') < 58 else 'out') if t < b else (b, end)
            elif R(1000, 'ab') < S['abd'] and nat - y > 9: t = y + 6 + R(nat - y - 7, 'at'); b, end = (t, 'abd') if t < b else (b, end)
            if how == 'war': b = min(b, y + 3 + R(9, 'wt'))
            if b >= nxt: b, end = nxt, 'fall' if now and nxt == now[1] else 'lost' if gap else 'rise'
            L.append(dict(g=g, a=y, b=b, born=born, sex=sx, how=how, rel=rel, reg=reg, by=('mom' if o['mom'] else 'unc' if o['bro'] else 'min') if reg else '', pa=pa, hs=h, root=root, end=end, k=k, dy=now[2] if now else 0, f=o)); y = b; g += 1
        s.ch[c] = L; return L
    def at(s, c, y):
        """那一年是第幾位。都城的那條線就是這一國的主君"""
        L = s.chain(c); a, b = 0, len(L) - 1
        while a < b:
            m = (a + b) // 2
            if y < L[m]['b']: b = m
            else: a = m + 1
        return L[a]
    def facts(s, c, y):
        """要是他今天就走了：現在有幾個孩子、多大、定好了沒有。孩子的歲數倒著推，不說還沒出生的"""
        L = s.chain(c); p = s.at(c, y); n = L[p['g'] + 1] if p['g'] + 1 < len(L) else None; f = n['f'] if n else dict(kids=[], named=0, bro=0, mom=0, gen=0, mood=60)
        if n and n['how'] in ('new', 'war', 'first'):                                                              # 那一次不是照規矩交接的，照同一套抽法補出孩子
            R = lambda m, *q: X.h32('hr', c, n['g'], *q) % m; S = s.F['set'][p['k']]; z = p['b'] - p['born'] - 19 - R(11, 'k0'); K = []
            for i in range(1 + R(5, 'n')):
                if z > 0 and R(100, 'kl', i) < 74: K.append(z)
                z -= 1 + R(4, 'kd', i)
            f = dict(kids=K, named=int(R(1000, 'nm') < S['nm']), bro=int(R(100, 'br') < 46), mom=int(R(100, 'mm') < 40), gen=int(R(100, 'gn') < 16), mood=60)
        now = next((d for d in s.dyn(c)[1] if d[0] <= y < d[1]), None); md = 60 if not now else 72 - 40 * (y - now[0]) // max(1, now[1] - now[0]) - (14 if now[1] - y < 15 else 0)
        return dict(f, kids=[a - (p['b'] - y) for a in f['kids'] if a > p['b'] - y], mood=clamp(md, 0, 100))
    def path(s, c, g):
        """長相從哪裡來：最多往上五代的編號，由遠到近"""
        L = s.chain(c); o = [g]
        while len(o) < 6 and L[o[0]]['pa'] >= 0: o.insert(0, L[o[0]]['pa'])
        return o
    def tally(s, c, y0, y1):
        """這段時間一共換過幾次人，各是怎麼換的"""
        o = {}; L = [p for p in s.chain(c) if y0 <= p['a'] <= y1]
        for p in L:
            for k in ('h.' + p['how'], *(['h.kid'] if p['reg'] else []), *(['e.' + p['end']] if p['b'] <= y1 else [])): o[k] = o.get(k, 0) + 1
        o['n'] = len(L); o['yr'] = sum(p['b'] - p['a'] for p in L); return o
def load(page):
    p = pathlib.Path(page); return Heir(X.load(page), json.loads((p / 'heir.json').read_text('utf-8')))

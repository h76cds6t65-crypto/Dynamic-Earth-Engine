"""跨地塊的大事：一件事同時占好幾格，每一部分各自在不同的格子裡。

單塊地的事（tile_candidate）在走進去的時候才發生。大事不一樣：開始以後就一直在進行，玩家可以在旁邊看著地圖過時間，
也可以隨時走進它經過的任何一格；走進去看到的，就是這個時候剛好在那一格裡的部分。離開以後場景拆掉，大事繼續走。
四種樣子：voyage 船隊長途、pilgrim 進香（一條路，各部分走走停停，會脫隊），front 大會戰（三塊地同時打），flood 水災（一條河上的每一格）。
時間只有一個：世界的秒數。場景裡過一秒，世界也過一秒。每一分鐘整點才做判斷，所以一次過六十秒和過六十次一秒完全一樣。
全部是整數。web/span_core.js 逐函式對應。
"""
import bisect
from src import valley_candidate as V
need, clamp, roll = V.need, V.clamp, V.roll
T = None  # tile_candidate，載入後由它填進來
HR = 3600
def cid(k): return f'r{k[0]}c{k[1]}'
def K(b): return T.B['big'][b['k']]


# ---------- 路線：格子串起來變成一條線 ----------
def nav(L, k): return L.kind[k]['t'] in ('ocean', 'sea') and L.kind[k]['hi'] < -2500
def soil(L, k): return L.kind[k]['t'] in ('plain', 'hill', 'coast') and L.mid[k] > 1200
def chain(L, stops, ok):
    """依序經過這些格子的最短路。中間有不能走的格子就回 None。"""
    P = [stops[0]]
    for z in stops[1:]:
        nx = L.flow([z], lambda b, a: (12 if ok(L, a) and ok(L, b) else 90000) + abs(L.mid[a] - L.mid[b]) // 3000)
        while P[-1] != z: P.append(nx[P[-1]])
    return P if all(ok(L, k) for k in P) else None
def line(L, P, tag): return L.bend(P, tag)
def lens(p):
    o = [0]
    for a, b in zip(p, p[1:]): o.append(o[-1] + max(1, T.hyp(b[0] - a[0], b[1] - a[1])))
    return o
def at(p, D, s, off=0):
    """沿著線走了 s 公釐，在哪裡、朝哪個方向。off：往右偏多少。"""
    s = clamp(s, 0, D[-1]); i = clamp(bisect.bisect_right(D, s) - 1, 0, len(p) - 2); d = D[i + 1] - D[i]; q = s - D[i]; dx, dy = p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]
    return p[i][0] + dx * q // d - dy * off // d, p[i][1] + dy * q // d + dx * off // d, dx * 1000 // d, dy * 1000 // d
def cells(L, p):
    """這條線經過哪些格子，照順序。"""
    o, D = [], lens(p); st = max(1, L.S // 24)
    for i in range(D[-1] // st + 1):
        x, y, _, _ = at(p, D, i * st); k = cid(L.cell(x, y))
        if k not in o: o.append(k)
    return o
def sites(L):
    """每一種大事放在哪裡。地形算好以後做一次。"""
    o = {}; port = L.place['port']['k']; W = sorted(k for k in L.mid if nav(L, k))
    if W:
        a = min(W, key=lambda k: (max(abs(k[0] - port[0]), abs(k[1] - port[1])) * 10 + abs(k[0] - port[0]) + abs(k[1] - port[1]), k)); nx = L.flow([a], lambda b, c: 10 if nav(L, b) and nav(L, c) else 90000); best = None
        for k in W:
            P = [k]
            while P[-1] != a and nav(L, P[-1]): P.append(nx[P[-1]])
            if P[-1] == a: v = (len(P) * 100 + L.rnd(90, 'far', *k), k, P); best = v if best is None or v[:2] > best[:2] else best
        if best and len(best[2]) >= 3: o['voyage'] = best[2][::-1]
    o['pilgrim'] = [L.place['farm2']['k'], L.place['farm1']['k'], port]
    home = {p['k'] for p in L.place.values()} | {L.site['altar']['k']}; l = []
    for r, c in sorted(L.mid):
        t = [(r - 1, c), (r, c), (r + 1, c)]
        if wide(L, r, c) and not home & set(t): l.append((sum(L.kind[k]['hi'] - L.kind[k]['lo'] + (24000 if L.near.get(k) else 0) for k in t) + L.rnd(9000, 'front', r, c), (r, c)))
    if l: o['front'] = [k for _, k in sorted(l)[:3]]
    fl = max((P for P in L.course), key=lambda P: (len(P), P), default=[]); fl = [k for k in fl if L.mid[k] > -400]
    if len(fl) >= 3: o['flood'] = fl[-9:]
    return o
def wide(L, r, c):
    """左中右三格都是平地或丘陵，前後兩格是乾的，才擺得開。"""
    return all(k in L.kind and L.kind[k]['t'] in ('plain', 'hill') and L.kind[k]['lo'] > 600 for k in ((r - 1, c), (r, c), (r + 1, c))) and all(k in L.kind and L.mid[k] > 800 for k in ((r, c - 1), (r, c + 1)))
def road(L, a, b):
    for w in L.road:
        if (w['a'], w['b']) == (a, b): return list(w['p'])
        if (w['a'], w['b']) == (b, a): return list(w['p'])[::-1]
def route(L, k, via=()):
    """路線。via：玩家自己點的格子，依序經過。"""
    q = L.span.get(k); need(q, 'NOT_SUPPORTED')
    if k == 'voyage': P = chain(L, [q[0], *via, q[-1]], nav) if via else q; need(P, 'NO_WATER'); return line(L, P, 'sea')
    if k == 'pilgrim':
        if not via: a, b = road(L, 'farm2', 'farm1'), road(L, 'farm1', 'port'); return a + b[1:]
        P = chain(L, [q[0], *via, q[-1]], soil); need(P, 'NO_LAND'); a, z = L.place['farm2'], L.place['port']; m = line(L, P, 'walk'); return [(a['x'], a['y'])] + m[5:max(6, len(m) - 6)] + [(z['x'], z['y'])]
def plan(s, k, via=()):
    """還沒開始以前，先看會占到哪些格子。"""
    L = T.L(s); need(k in L.span, 'NOT_SUPPORTED'); q = L.span[k]
    if k in ('voyage', 'pilgrim'): return cells(L, route(L, k, via))
    if k == 'front':
        r, c = via[0] if via else q[0]; t = [(r - 1, c), (r, c), (r + 1, c), (r, c - 1), (r, c + 1)]; need(wide(L, r, c), 'NO_LAND'); return [cid(z) for z in t]
    return [cid(z) for z in q]


# ---------- 開始 ----------
def begin(s, q, al, via=()):
    """把人和東西帶出來，大事就開始走。"""
    k = q['k']; flow(s, max(-s['sec'] % 60, T.B['big'][k]['hour'] * HR - s['sec'])); b = dict(i=q['i'], k=k, id=f'b{q["i"]}', seed=f'{s["seed"]}|big|{q["i"]}', al=al, d0=s['day'], t=0, c0=s['sec'], cells=plan(s, k, via), path=[], gr=[], sec=[], act={}, ask='', aw=0, say=[], out=dict.fromkeys(T.ITEMS, 0), acc={}, fx={}, mk=[], win=-1, hot=-1, end=0, f={})
    START[k](s, b, via); word(b, 'go'); return b
def word(b, c, *a):
    if len(b['say']) < 90: b['say'].append([b['t'], c, *a])
def ask(s, b, k):
    """要有人拿主意。你帶頭就等你十分鐘；不然帶隊的人自己決定。"""
    if k in b['act'] or b['ask']: return
    b['ask'], b['aw'] = k, b['t'] + 600; word(b, 'ask', k)
    if b['al'] != 'lead': choose(s, b, pick(b, k), 0)
def opts(b, k): return [o for o in K(b)['ask'][k]['opt'] if k != 'turn' or o[0] != 'send' or b['f']['res'][0]]  # 沒有預備隊了，就不能再派
def pick(b, k):
    """不是你帶頭的時候，照慣例做，但有三成會做別的。"""
    l = opts(b, k); return l[roll(b, len(l), 'mood', k)][0] if roll(b, 100, 'own', k) < 30 else next(o[0] for o in l if o[3] == 'c')
def choose(s, b, k, mine):
    a = b['ask']; need(a and any(o[0] == k for o in opts(b, a)), 'STALE'); need(not mine or b['al'] == 'lead', 'NO_AUTHORITY'); b['act'][a] = k; b['ask'] = ''; word(b, 'pick' if mine else 'auto', a, k); DO[b['k']](s, b, a, k)
def hour(b): return (b['c0'] + b['t']) // HR % 24
def night(b): h = (b['c0'] + b['t']) % 86400; return h < 5 * HR + 1800 or h >= 18 * HR + 1800
def spread(b): l = [g['s'] for g in b['gr'] if g['st'] in ('sail', 'walk', 'wait', 'port', 'rest', 'astray')]; return max(l) - min(l) if l else 0
def fx(b, p, k, d): b['fx'].setdefault(p, {}); b['fx'][p][k] = b['fx'][p].get(k, 0) + d

def start_voyage(s, b, via):
    L, p = T.L(s), s['pool']['fleet']; n = p['ship']; need(n >= 2 and p['ppl'] >= 30, 'LACK_PEOPLE'); b['path'] = [list(q) for q in route(L, 'voyage', via)]; b['len'] = lens(b['path'])[-1]; T.take(s, b, 'fleet', ppl=p['ppl'], ship=n, cargo=p['cargo'], food=min(p['food'], 2400)); a = b['acc']['fleet']; bt = [0, 0]; u = min(45000, L.S // 40)
    for i in range(n):
        j = 0 if bt[0] <= bt[1] else 1; w = (34 + roll(b, 46, 'load', i)) * 60 * (2 if roll(b, 100, 'heavy', i) < 24 else 1); bt[j] += w
        b['gr'].append(dict(k='ship', p='fleet', n=a['ppl'][0] // n + int(i < a['ppl'][0] % n), n0=a['ppl'][0] // n + int(i < a['ppl'][0] % n), st='port', s=(n - 1 - i) * u, v=0, rd=bt[j] - bt[j] % 60, tr=94 + roll(b, 14, 'trim', i), hull=100 - roll(b, 9, 'hull', i), cargo=a['cargo'][0] // n + int(i < a['cargo'][0] % n), off=(i % 4 * 2 - 3) * min(30000, L.S // 40), tm=0, ta=0, lo=0))
    b['f'] = dict(sq=(3 + roll(b, 11, 'squall')) * HR, mode='', slow=0, moor=-1)
def start_pilgrim(s, b, via):
    L = T.L(s); b['path'] = [list(q) for q in route(L, 'pilgrim', via)]; D = lens(b['path']); b['len'] = D[-1]; a = min(s['pool']['farm2']['ppl'] // 3, 170); c = min(s['pool']['farm1']['ppl'] // 4, 190); need(a + c >= 60, 'LACK_PEOPLE'); T.take(s, b, 'farm2', ppl=a, food=a * 3, goods=8); T.take(s, b, 'farm1', ppl=c, food=c * 3, goods=12); n = a + c; q = dict(flag=min(24, n // 10), seat=min(20, n // 12)); q['old'] = n * 24 // 100; q['kid'] = n * 12 // 100; q['folk'] = n - sum(q.values())
    for k, v, w in (('flag', 1220, 4), ('seat', 1050, 4), ('folk', 1180, 6), ('kid', 1010, 4), ('old', 760, 4)): b['gr'].append(dict(k=k, p='farm2', n=q[k], n0=q[k], st='walk', s=0, v=0, bv=v, w=w, off=0, tm=0, ta=0, hurt=0))
    f1 = L.place['farm1']; st = min(range(len(D)), key=lambda i: (abs(b['path'][i][0] - f1['x']) + abs(b['path'][i][1] - f1['y']), i)); b['f'] = dict(stop=D[st], mode='', slow=0, moor=-1, hot=22 + roll(b, 13, 'heat'), camp=0)
def start_front(s, b, via):
    L = T.L(s); r, c = T.rc(b['cells'][1]); A = [min(s['pool'][h]['ppl'] * 8 // 10, 2200) for h in ('hostA', 'hostB')]; need(min(A) >= 400, 'LACK_PEOPLE')
    A = [min(A)] * 2
    for h, n in zip(('hostA', 'hostB'), A): T.take(s, b, h, ppl=n, food=n)
    b['f'] = dict(res=[n * 18 // 100 for n in A], mv=[], bres=11 + roll(b, 14, 'bres'), n0=A[:], r=r, c=c); w = [30, 30, 30]; e = [30, 30, 30]; j = roll(b, 3, 'bmain'); e[j] += 10; b['f']['bw'] = e; b['f']['aw'] = w
    for i in range(3): b['sec'].append(dict(at=b['cells'][i], n=[0, 0], n0=[1, 1], mo=[66 + roll(b, 16, 'mo', 0), 66 + roll(b, 16, 'mo', 1)], st='wait', go=600 + roll(b, 8, 'go', i) * 60, fl=[0, 0], dn=0, lk=[88 + roll(b, 25, 'luck', i, sd) for sd in (0, 1)]))
    split(b)
def split(b):
    """把兩邊的人分到三塊地。"""
    f = b['f']
    for sd, w in ((0, f['aw']), (1, f['bw'])):
        m = f['n0'][sd] - f['res'][sd]; t = sum(w)
        for i, q in enumerate(b['sec']): q['n'][sd] = m * w[i] // t + (m - sum(m * z // t for z in w) if i == 1 else 0); q['n0'][sd] = max(1, q['n'][sd])
def start_flood(s, b, via):
    L = T.L(s); S = L.S; P = [T.rc(k) for k in b['cells']]; home = {p['k']: n for n, p in L.place.items()}; tm = []
    for p in ('farm1', 'farm2'): n = min(120, s['pool'][p]['ppl'] // 4); T.take(s, b, p, ppl=n, food=n * 2); tm.append((p, n))
    need(sum(n for _, n in tm) >= 40, 'LACK_PEOPLE'); n = sum(n for _, n in tm)
    for i, k in enumerate(P):
        x, y = bank(L, k, L.place.get(home.get(k))); b['sec'].append(dict(at=cid(k), pl=home.get(k, ''), x=x, y=y, lv=0, pk=250 + roll(b, 150, 'peak') + roll(b, 60, 'pk', i), dk=285 + roll(b, 90, 'dike', i), ar=1800 + i * (S // 2000), st='dry', cut=0, hit=0))
    for i in range(3): b['gr'].append(dict(k='team', p='farm1', n=n // 3 + int(i < n % 3), n0=n // 3 + int(i < n % 3), st='walk', j=-1, to=-1, tm=0, s=0))
    b['f'] = dict(warn=0, mode='')
def bank(L, k, p=None):
    """這一格裡，河邊站得住的一點（格子裡的座標）。"""
    r, c = k; S = L.S; best = None; w = 5 if p else 1; X, Y = (p['x'], p['y']) if p else (c * S + S // 2, r * S + S // 2)  # 有村子就挑靠村子的那一岸
    for i in range(3, 22):
        for j in range(3, 22):
            x, y = c * S + j * S // 24, r * S + i * S // 24; q = L.river(x, y)
            if q is None or q[0] < 7000: continue
            v = (abs(q[0] - 27000) + (abs(x - X) + abs(y - Y)) * 24 * 900 * w // S, x - c * S, y - r * S)
            if best is None or v < best: best = v
    if not best: return S // 2, S // 2
    _, X, Y = best; best = None
    for i in range(-10, 11):
        for j in range(-10, 11):
            x, y = X + j * S // 240, Y + i * S // 240; q = L.river(c * S + x, r * S + y)
            if q is None or q[0] < 20000: continue
            v = (abs(q[0] - 27000) + (abs(i) + abs(j)) * 300, x, y)
            if best is None or v < best: best = v
    return (best[1], best[2]) if best else (X, Y)
START = dict(voyage=start_voyage, pilgrim=start_pilgrim, front=start_front, flood=start_flood)


# ---------- 選了什麼 ----------
def do_voyage(s, b, a, k):
    f = b['f']
    if a == 'order': f['mode'] = k
    elif a == 'gap':
        if k == 'slow': f['slow'] = 1
        elif k == 'moor': f['moor'] = max((g['s'] for g in b['gr'] if g['st'] in ('sail', 'wait')), default=0)
    elif a == 'miss':
        f['find'] = k
        if k == 'back': f['slow'] = 1
        elif k == 'lamp': f['moor'] = max((g['s'] for g in b['gr'] if g['st'] in ('sail', 'wait')), default=0)
        else: fx(b, 'fleet', 'mood', -6)
def do_pilgrim(s, b, a, k):
    f = b['f']
    if a == 'pace': f['mode'] = k; fx(b, 'farm2', 'mood', dict(own=0, slow=3, cart=1)[k]); k == 'cart' and T.take(s, b, 'farm2', goods=24)
    elif a == 'gap':
        if k == 'moor': f['moor'] = max((g['s'] for g in b['gr'] if g['st'] in ('walk', 'wait')), default=0)
        elif k == 'on': fx(b, 'farm1', 'mood', -3)
    elif a == 'dark': f['dark'] = k; f['camp'] = int(k != 'on')
def do_front(s, b, a, k):
    f = b['f']
    if a == 'main': f['aw'][dict(left=0, mid=1, right=2)[k]] += 12; split(b)
    elif a == 'res':
        if k != 'keep': send(s, b, 0, needy(b, 0, k == 'push'))
    elif a == 'turn':
        if k == 'back': b['win'] = 1; word(b, 'back'); stop(b)
        elif k == 'send': send(s, b, 0, needy(b, 0, 0))
def needy(b, sd, best):
    """還在打的地方，哪一塊最撐不住（或打得最好）。"""
    l = [(q['mo'][sd] - q['mo'][1 - sd], i) for i, q in enumerate(b['sec']) if q['st'] in ('fight', 'wait')]; return (max(l) if best else min(l))[1] if l else 1
def hike(s): return min(s['side'] // 1250, 1500)  # 走到隔壁那塊地要幾秒。太遠就騎馬，最多二十五分鐘
def send(s, b, sd, i):
    f = b['f']; n = f['res'][sd]
    if n: f['res'][sd] = 0; f['mv'].append([sd, n, i, b['t'] + hike(s), 0]); word(b, 'res', sd, i)
def do_flood(s, b, a, k):
    m = len(b['sec']); home = [i for i, q in enumerate(b['sec']) if q['pl']] or [m // 2]
    if a == 'send':
        for i, g in enumerate(b['gr']): order(s, b, g, dict(up=[0, 0, min(1, m - 1)], town=[home[-1], home[-1], home[0]], even=[0, m // 2, m - 1])[k][i])
    elif a == 'cut':
        b['f']['mode'] = k
        if k == 'cut':
            j = max(0, home[0] - 1); b['sec'][j]['cut'] = 1; b['sec'][j]['pk'] += 60; word(b, 'cut', j)
            for q in b['sec'][j + 1:]: q['pk'] -= 90
        elif k == 'leave': b['f']['warn'] = 1; fx(b, 'farm1', 'mood', -2)
    elif a == 'after':
        for p in ('farm1', 'farm2'): fx(b, p, 'mood', dict(food=6, dike=2, own=-4)[k])
        if k == 'food': T.spend(b, 'farm1', 'food', b['acc']['farm1']['food'][0])
def order(s, b, g, i): g['to'] = i; g['st'] = 'walk'; g['tm'] = b['t'] + (abs(i - max(0, g['j'])) * s['side'] // 1300 if g['j'] >= 0 else 1200); g['j'] = g['j'] if g['j'] >= 0 else i
DO = dict(voyage=do_voyage, pilgrim=do_pilgrim, front=do_front, flood=do_flood)


# ---------- 時間 ----------
def move(b, d):
    """每一部分往前走 d 秒。速度在整分鐘才會變。"""
    for g in b['gr']:
        if g.get('v'): g['s'] = min(b['len'], g['s'] + g['v'] * d)
def minute(s, b):
    if b['ask'] and b['t'] >= b['aw']: choose(s, b, next(o[0] for o in opts(b, b['ask']) if o[3] == 'c'), 0)
    STEP[b['k']](s, b)
def flow(s, d):
    """世界過 d 秒。大事結束就當場結帳。回傳有沒有事情發生。"""
    n0 = s['en']; b = s['big']; w = len(b['say']) if b else 0
    while d > 0:
        b = s['big']; e = min(d, 60 - s['sec'] % 60) if b else min(d, 86400 - s['sec']); s['sec'] += e; d -= e
        if b:
            b['t'] += e; move(b, e)
            if s['sec'] % 60 == 0:
                minute(s, b)
                if b['end']: T.settle(s, close(s, b), 1)
        if s['sec'] >= 86400: s['sec'] -= 86400; T.dawn(s)
    b = s['big']; return s['en'] != n0 or bool(b) and len(b['say']) != w
def stop(b): b['end'] = 1; b['ask'] = ''

def step_voyage(s, b):
    G, f, t = b['gr'], b['f'], b['t']; dark = night(b); sea = [g for g in G if g['st'] in ('sail', 'wait')]; rd = [g for g in G if g['st'] == 'port' and t >= g['rd']]; left = [g for g in G if g['st'] == 'port']
    if rd: ask(s, b, 'order')
    if f['mode'] and rd:
        h = (len(G) + 1) // 2; out = rd if f['mode'] == 'go' else (rd if len(rd) == len(left) else []) if f['mode'] == 'all' else (rd[:h] if len(left) == len(G) and len(rd) >= h else rd if len(left) < len(G) and len(rd) == len(left) else [])
        for g in out: g['st'] = 'sail'; g['td'] = t; word(b, 'off', G.index(g))
    if t % 1800 == 0: f['w'] = 86 + roll(b, 30, 'wind', t // 1800)
    sq = f['sq'] <= t < f['sq'] + 5400; far = max((g['s'] for g in sea), default=0); low = min((g['s'] for g in G if g['st'] in ('port', 'sail', 'wait')), default=0)
    if t == f['sq'] and sea: word(b, 'squall')
    for i, g in enumerate(G):
        if g['st'] == 'astray':
            g['v'] = 0
            if t >= g['tm']:
                if roll(b, 100, 'gone', i) < dict(back=8, lamp=16, leave=42).get(f.get('find', 'leave'), 42): g['st'] = 'lost'; b['acc']['fleet']['ship'][2] += 1; b['acc']['fleet']['cargo'][2] += g['cargo']; b['acc']['fleet']['ppl'][3] += g['n']; g['n'] = 0; g['cargo'] = 0; word(b, 'lost', i)
                else: g['st'] = 'sail'; word(b, 'found', i)
            continue
        if g['st'] not in ('sail', 'wait'): g['v'] = 0; continue
        pal = [q for q in G if q is not g and q['st'] in ('sail', 'wait') and abs(q['s'] - g['s']) < 3000000]; g['lo'] = 0 if pal else g['lo'] + 1; v = 3100 * g['tr'] // 100 * f.get('w', 100) // 100 * (72 if sq else 100) // 100
        if f['slow'] and g['s'] - low > 2000000: v = v * 55 // 100
        if f['moor'] >= 0 and g['s'] >= f['moor'] and g['s'] - low > 2500000 and b['len'] - g['s'] > 0: v = 0; g['st'] = 'wait'
        elif g['st'] == 'wait': g['st'] = 'sail'
        g['v'] = v
        if sq and t % 600 == 0:
            d = roll(b, 12, 'sq', i, t) + (roll(b, 9, 'sq2', i, t) if g['lo'] else 0); g['hull'] -= d
            if g['hull'] <= 0: sink(b, i, g, pal); continue
        if g['lo'] >= 60 and t % 1800 == 0:
            z = roll(b, 1000, 'lone', i, t)
            if dark and z < 60: g['st'] = 'astray'; g['v'] = 0; g['tm'] = t + (2 + roll(b, 6, 'ast', i)) * HR; word(b, 'astray', i)
            elif z >= 965 and g['cargo']: d = g['cargo'] // 3; g['cargo'] -= d; b['acc']['fleet']['cargo'][2] += d; h = min(g['n'], 2 + roll(b, 5, 'rob', i)); b['acc']['fleet']['ppl'][4] += h; word(b, 'rob', i)
        if g['s'] >= b['len']: g['st'] = 'in'; g['v'] = 0; g['ta'] = t; word(b, 'in', i)
    if sea and low + max(3000000, b['len'] // 5) < far and far * 10 > b['len'] * 2: ask(s, b, 'gap')
    if any(g['st'] == 'astray' for g in G): ask(s, b, 'miss')
    if all(g['st'] in ('in', 'lost', 'sunk') for g in G) or t >= 72 * HR: stop(b)
def sink(b, i, g, pal):
    a = b['acc']['fleet']; m = g['n'] * (72 if pal else 14) // 100; g['st'] = 'sunk'; g['v'] = 0; a['ship'][2] += 1; a['cargo'][2] += g['cargo']; a['ppl'][3] += g['n'] - m; a['ppl'][4] += m // 4; g['n'] = 0; g['cargo'] = 0; b['f']['sv'] = b['f'].get('sv', 0) + m; word(b, 'sink', i, m)

def step_pilgrim(s, b):
    G, f, t = b['gr'], b['f'], b['t']; dark = night(b); up = [g for g in G if g['st'] in ('walk', 'wait', 'rest', 'sleep')]; far = max((g['s'] for g in up), default=0); low = min((g['s'] for g in up), default=0)
    if t == 60: ask(s, b, 'pace')
    if dark and any(g['st'] in ('walk', 'wait') for g in G): ask(s, b, 'dark')
    for i, g in enumerate(G):
        if g['st'] == 'in': continue
        if f['camp'] and dark:
            if g['st'] != 'sleep': g['st'] = 'sleep'; g['v'] = 0; g['ss'] = g['s']
            continue
        if g['st'] == 'sleep': g['st'] = 'walk'
        if g['st'] == 'rest':
            if t < g['tm']: g['v'] = 0; continue
            g['st'] = 'walk'
        v = g['bv']
        if f['mode'] == 'slow': v = min(v, 800)
        if f['mode'] == 'cart' and g['k'] in ('old', 'kid'): v = 1060
        if dark: v = v * 70 // 100
        if f['moor'] >= 0 and g['s'] >= f['moor'] and g['s'] - low > 600000: g['st'] = 'wait'; v = 0
        elif g['st'] == 'wait': g['st'] = 'walk'
        g['v'] = v
        if not g.get('rs') and g['s'] >= f['stop']: g['rs'] = 1; g['st'] = 'rest'; g['tm'] = t + 2700; g['v'] = 0; word(b, 'rest', i)
        if v and t % HR == 0:
            z = roll(b, 1000, 'tire', i, t); c = (f['hot'] - 18) * (3 if g['k'] == 'old' and f['mode'] != 'cart' else 1) + (30 if dark else 0)
            if z < c * (4 if f['mode'] == 'slow' else 6): h = 1 + roll(b, 3, 'tn', i, t); g['hurt'] += h; b['acc'][g['p']]['ppl'][4] += h; word(b, 'tire', i, h)
        if g['s'] >= b['len']: g['st'] = 'in'; g['v'] = 0; g['ta'] = t; word(b, 'in', i)
    if far - low > max(1500000, b['len'] // 7) and far < b['len']: ask(s, b, 'gap')
    if all(g['st'] == 'in' for g in G) or t >= 60 * HR: stop(b)

def step_front(s, b):
    f, t, Q = b['f'], b['t'], b['sec']
    if t == 60: ask(s, b, 'main')
    for m in f['mv']:
        if m[4] or t < m[3] or b['hot'] == m[2]: continue
        m[4] = 1; q = Q[m[2]]; q['n'][m[0]] += m[1]; q['n0'][m[0]] += m[1]; q['mo'][m[0]] = min(95, q['mo'][m[0]] + 10); word(b, 'join', m[0], m[2], m[1])
        if q['st'] in ('a', 'b') and q['st'] != 'ab'[m[0]]: q['st'] = 'fight'; q['mo'] = [max(40, z) for z in q['mo']]
    for i, q in enumerate(Q):
        if q['st'] == 'wait' and t >= q['go'] and 'main' in b['act']: q['st'] = 'fight'; word(b, 'clash', i)
        if q['st'] != 'fight' or b['hot'] == i: continue
        L = [0, 0]
        for sd in (0, 1): L[1 - sd] = min(q['n'][1 - sd], (min(q['n'][sd], q['n'][1 - sd] * 14 // 10) * (q['mo'][sd] + 45) * (11 + roll(b, 9, 'k', i, sd, t // 60)) * (125 if q['fl'][sd] else 100) // 100 * q['lk'][sd] // 11500 + roll(b, 1000, 'r', i, sd, t // 60)) // 1000)
        for sd in (0, 1): hurt(b, sd, L[sd]); q['n'][sd] -= L[sd]; q['dn'] += L[sd]; q['mo'][sd] = max(0, q['mo'][sd] - L[sd] * 165 // max(30, q['n0'][sd]) + (1 if t % 180 == 0 else 0))
        fall(s, b, i)
    lost = [sum(q['st'] == 'ba'[sd] for q in Q) for sd in (0, 1)]
    if f['res'][0] and (any(q['st'] == 'fight' and q['mo'][0] < 56 for q in Q) or t >= 1500): ask(s, b, 'res')
    if f['res'][1] and (any(q['st'] == 'fight' and q['mo'][1] < 56 for q in Q) or t >= f['bres'] * 60 + 900): send(s, b, 1, needy(b, 1, roll(b, 100, 'push') < 25))
    if lost[0] and any(q['st'] == 'fight' for q in Q): ask(s, b, 'turn')
    if b['end']: return
    go = [m for m in f['mv'] if not m[4]]
    if not any(q['st'] in ('fight', 'wait') for q in Q) and not go or max(lost) >= 2 and not any(q['st'] == 'fight' for q in Q): b['win'] = 0 if lost[1] > lost[0] else 1 if lost[0] > lost[1] else -1; stop(b)
    elif t >= 9 * HR: b['win'] = -1; word(b, 'dusk'); stop(b)
def hurt(b, sd, n):
    d = n * 33 // 100; a = b['acc'][('hostA', 'hostB')[sd]]['ppl']; a[2] += d; a[4] += n - d
def fall(s, b, i):
    """這一塊有沒有人撐不住。贏的那邊整隊以後會去幫旁邊。"""
    q = b['sec'][i]; br = [q['mo'][sd] < 22 or q['n'][sd] * 100 < q['n0'][sd] * 40 for sd in (0, 1)]
    if not any(br): return
    w = 0 if br[1] and not br[0] else 1 if br[0] and not br[1] else 0 if q['mo'][0] >= q['mo'][1] else 1; q['st'] = 'ab'[w]; word(b, 'broke', 1 - w, i)
    for j in (i - 1, i + 1):
        if 0 <= j < 3 and b['sec'][j]['st'] == 'fight': b['sec'][j]['mo'][1 - w] = max(0, b['sec'][j]['mo'][1 - w] - 8)
    j = next((j for j in (i - 1, i + 1) if 0 <= j < 3 and b['sec'][j]['st'] in ('fight', 'wait')), -1)
    if j >= 0: n = q['n'][w] * 6 // 10; q['n'][w] -= n; b['f']['mv'].append([w, n, j, b['t'] + 480 + hike(s), 0]); b['sec'][j]['fl'][w] = 1; word(b, 'turn', w, j)

def step_flood(s, b):
    Q, t, f = b['sec'], b['t'], b['f']
    if t == 60: ask(s, b, 'send')
    for i, g in enumerate(b['gr']):
        if g['st'] == 'walk' and g['to'] >= 0 and t >= g['tm']: g['j'] = g['to']; g['st'] = 'work'; word(b, 'there', i, g['j'])
        if g['st'] == 'work':
            q = Q[g['j']]
            if q['st'] in ('dry', 'rise') and t % 120 == 0 and q['dk'] < 420: q['dk'] += max(1, g['n'] // 30)
    for i, q in enumerate(Q):
        u = t - q['ar']; q['lv'] = 0 if u <= 0 else q['pk'] * u // 7200 if u < 7200 else q['pk'] if u < 14400 else max(0, q['pk'] - q['pk'] * (u - 14400) // 21600)
        if q['st'] == 'dry' and u > 0: q['st'] = 'rise'; word(b, 'rise', i)
        if q['st'] == 'rise' and (q['lv'] > q['dk'] or q['cut']): q['st'] = 'over'; drown(s, b, i, q)
        if q['st'] in ('rise', 'over') and u >= 14400 and q['lv'] < q['dk'] * 6 // 10: q['st'] = 'down'; word(b, 'down', i)
    if any(q['pl'] and q['pk'] > q['dk'] and t > q['ar'] - 1200 and q['st'] in ('dry', 'rise') for q in Q): ask(s, b, 'cut')
    if all(q['st'] == 'down' for q in Q): ask(s, b, 'after')
    if 'after' in b['act'] or t >= 40 * HR: stop(b)
def drown(s, b, i, q):
    if not q['pl']: q['hit'] = 1; word(b, 'over', i); return
    p, w = s['pool'][q['pl']], b['f']['warn']; f, g = p['food'] * (6 if w else 18) // 100, p['goods'] * (5 if w else 14) // 100; T.take(s, b, q['pl'], food=f, goods=g, ppl=min(p['ppl'] // 6, 60)); a = b['acc'][q['pl']]; a['food'][2] += f; a['goods'][2] += g; d = 0 if w else roll(b, 7, 'dead', i); h = 3 + roll(b, 9, 'hu', i); a['ppl'][2] += d; a['ppl'][4] += h; q['hit'] = 2; fx(b, q['pl'], 'mood', -8); word(b, 'town', i, d)
STEP = dict(voyage=step_voyage, pilgrim=step_pilgrim, front=step_front, flood=step_flood)


# ---------- 結束 ----------
def mark(s, b, k, x, y, n):
    """留在地上的東西要記在正確的那一格。"""
    L = T.L(s); r, c = L.cell(x, y); b['mk'].append([k, x - c * L.S, y - r * L.S, n, cid((r, c))])
def close(s, b, by=None):
    """結成一張收據，寫明占過哪些格子、各部分最後怎麼了。"""
    gain = {}; L, k = T.L(s), b['k']; D = lens(b['path']) if b['path'] else None; by = by or ('me' if b['al'] in ('lead', 'see') else 'auto')
    if k == 'voyage':
        a = b['acc']['fleet']; a['food'][2] = a['food'][0] * 7 // 10; l = [g for g in b['gr'] if g['st'] == 'in']; a['ppl'][4] = min(a['ppl'][4], a['ppl'][0] - a['ppl'][3]); late = (max(g['ta'] for g in l) - min(g['ta'] for g in l)) // 60 if l else 0; b['f']['late'] = late; fx(b, 'fleet', 'mood', 4 - min(12, late // 60) - 5 * a['ship'][2]); gain = dict(port=dict(goods=sum(g['cargo'] * max(30, 118 - 6 * (g['ta'] // HR)) for g in l) // 4000))
        for g in b['gr']:
            if g['st'] in ('sunk', 'lost'): x, y, _, _ = at(b['path'], D, g['s'], g['off']); g['st'] == 'sunk' and mark(s, b, 'wreck', x, y, 1)
        if len(l) < len(b['gr']) and b['t'] >= 72 * HR:
            for g in b['gr']:
                if g['st'] in ('port', 'sail', 'wait', 'astray'): g['st'] = 'in'; g['ta'] = b['t']
    elif k == 'pilgrim':
        for p in ('farm1', 'farm2'): a = b['acc'][p]; a['food'][2] = a['food'][0] * 8 // 10; a['goods'][2] = a['goods'][0]; a['ppl'][4] = min(a['ppl'][4], a['ppl'][0]); fx(b, p, 'mood', 7 - min(6, b['acc'][p]['ppl'][4] // 3))
        ta = [g['ta'] for g in b['gr'] if g['st'] == 'in']; b['f']['late'] = (max(ta) - min(ta)) // 60 if ta else 0
        for g in b['gr']:
            if 'ss' in g and g['k'] in ('folk', 'old'): x, y, _, _ = at(b['path'], D, g['ss']); mark(s, b, 'camp', x, y, 1)
        z = b['path'][-1]; mark(s, b, 'altar', z[0], z[1], 1)
    elif k == 'front':
        for h in ('hostA', 'hostB'): a = b['acc'][h]; a['food'][2] = a['food'][0]
        if b['win'] >= 0: a = b['acc'][('hostB', 'hostA')[b['win']]]['ppl']; c = min(a[0] - a[2] - a[3] - a[4], (a[0] - a[2]) // 14); a[3] += max(0, c); fx(b, ('hostA', 'hostB')[b['win']], 'mood', 12); fx(b, ('hostB', 'hostA')[b['win']], 'mood', -16)
        for q in b['sec']:
            r, c = T.rc(q['at']); x, y = c * L.S + L.S // 2, r * L.S + L.S // 2; d = q['dn'] * 33 // 100
            if d: mark(s, b, 'grave', x - 30000, y + 26000, d); mark(s, b, 'broken', x, y, min(60, d))
        r, c = b['f']['r'], b['f']['c']; mark(s, b, 'camp', (c - 1) * L.S + L.S // 2, r * L.S + L.S // 2, 1)
    else:
        for i, q in enumerate(b['sec']):
            if q['hit']: r, c = T.rc(q['at']); mark(s, b, 'mud', c * L.S + q['x'], r * L.S + q['y'], 1)
        for p in ('farm1', 'farm2'):
            if p in b['acc']: a = b['acc'][p]; a['food'][2] = max(a['food'][2], a['food'][0] * 5 // 10)
    for a in b['acc'].values():
        a['ppl'][1] = a['ppl'][0] - a['ppl'][2] - a['ppl'][3]; a['ppl'][4] = min(a['ppl'][4], a['ppl'][1])
        for i in T.ITEMS[1:]: a[i][1] = a[i][0] - a[i][2]
    keep = [z for z in b['say'] if z[1] in KEEP][:16]; who = [[g['k'], g['st'], g.get('ta', 0) // 60] for g in b['gr']] if b['path'] else [[q['at'], q['st']] for q in b['sec']]
    return dict(id=f'e{s["en"]}', k=k, at=b['cells'][0], cells=b['cells'], big=1, cue=b['i'], day=b['d0'], hour=b['c0'] // HR, sec=0, min=b['t'] // 60, by=by, al=b['al'], early=0, act=dict(b['act']), acc=b['acc'], fx=b['fx'], mk=b['mk'][:12], got=[], say=keep, win=b['win'], late=b['f'].get('late', 0), gain=gain, who=who)
KEEP = ('astray', 'lost', 'found', 'rob', 'sink', 'squall', 'tire', 'broke', 'back', 'dusk', 'over', 'town', 'cut')
def alone(s, q):
    """沒有人管的大事：同一套規則從頭跑到完。"""
    import copy
    t = copy.deepcopy(s); t['big'] = {}
    try: b = begin(t, q, 'auto')
    except V.Rejected: return None
    while not b['end'] and b['t'] < 80 * HR: b['t'] += 60; move(b, 60); minute(t, b)
    return close(t, b, 'auto')


# ---------- 走進大事的某一格 ----------
def inside(s, b, k):
    """這一格裡現在有哪些部分。回傳 [第幾個, x, y, hx, hy]，座標是格子裡的。"""
    if not b['path']: return []
    L = T.L(s); r, c = T.rc(k); D = lens(b['path']); o = []
    for i, g in enumerate(b['gr']):
        if g['st'] in ('in', 'lost', 'sunk') and g['k'] == 'ship' or g['n'] < 1: continue
        x, y, hx, hy = at(b['path'], D, g['s'])
        if L.cell(x, y) != (r, c): continue
        x, y, _, _ = at(b['path'], D, g['s'], g['off']); o.append([i, clamp(x - c * L.S, 0, L.S - 1), clamp(y - r * L.S, 0, L.S - 1), hx, hy])
    return o
def enter(s, a):
    """走進大事經過的一格。on：想跟著哪一部分走。"""
    b, k = s['big'], a.get('at'); need(bool(b), 'NO_CUE'); need(k in b['cells'], 'NOT_THERE'); need(not K(b).get('adult') or s['me']['y'] >= 18, 'UNDERAGE'); r, c = T.rc(k); L, S, i = T.L(s), s['side'], b['cells'].index(k)
    x = dict(id=f'v{b["i"]}', seed=f'{b["seed"]}|{k}|{b["t"]}', k=b['k'], at=k, cue=0, big=b['i'], al=b['al'], t=0, ph=0, pt=0, day=s['day'], hour=hour(b), wind=dict(f=4, x=1, y=0), gr=[], act={}, say=[], out=dict.fromkeys(T.ITEMS, 0), acc={}, fx={}, mk=[], sp=L.spots(r, c), got=[], end=0, cx=S // 2, cy=S // 2, me=dict(x=0, y=0, tx=0, ty=0, run=0, on=-1, b=0, st='idle'), seg=[], nx='')
    SCENE[b['k']](s, b, x, L, r, c, i); on = a.get('on', -1); need(type(on) is int, 'BAD_ARGS')
    if b['path'] and 0 <= on < len(x['gr']) and x['gr'][on]['st'] != 'off': x['me'].update(on=on, x=x['gr'][on]['x'], y=x['gr'][on]['y'], tx=x['gr'][on]['x'], ty=x['gr'][on]['y'])
    else: T.land_me(s, x, L, r, c)
    s['on'] = x; T.tell(x, 'open'); return dict(id=x['id'])
def scene_path(s, b, x, L, r, c, i):
    S, D = s['side'], lens(b['path']); st = max(1, S // 40); m = None
    for j in range(D[-1] // st + 1):
        px, py, _, _ = at(b['path'], D, j * st)
        if L.cell(px, py) == (r, c): u, v = px - c * S, py - r * S; d = T.hyp(u - S // 2, v - S // 2); m = (d, u, v) if m is None or d < m[0] else m
    if m: x['cx'], x['cy'] = m[1], m[2]
    for g in b['gr']: T.G(x, dict(flag='flag', seat='bear', folk='folk', old='elder', kid='kid', ship='ship')[g['k']], g['p'], g['n'], 0, 0, 'deck' if g['k'] == 'ship' else 'march', g.get('w', 0), 0, 1000, 0); q = x['gr'][-1]; q['v'] = 0; g['k'] == 'ship' and q.update(hull=g['hull'], cargo=g['cargo'])
    place(s, b, x)
def place(s, b, x):
    """把大事的各部分放到這一格裡。不在這一格的標 off。"""
    now = {q[0]: q for q in inside(s, b, x['at'])}
    for i, (g, q) in enumerate(zip(b['gr'], x['gr'])):
        q['n'] = g['n']
        if i not in now:
            if q['st'] != 'off' and x['t']: T.tell(x, 'gone', i)
            q['st'] = 'off'; continue
        _, q['x'], q['y'], q['hx'], q['hy'] = now[i]; q['tx'], q['ty'] = q['x'] + q['hx'] * 40, q['y'] + q['hy'] * 40
        if q['st'] == 'off' and x['t']: T.tell(x, 'came', i)
        q['st'] = dict(port='sail', sail='sail', wait='sail', astray='sail', walk='walk', rest='eat', sleep='sit').get(g['st'], 'idle') if g['v'] or g['st'] in ('rest', 'sleep') or g['k'] == 'ship' else 'look'
        if g['k'] == 'ship': q['hull'] = max(1, g['hull']); q['cargo'] = g['cargo']; q['pt'] = int(g['st'] == 'port')
def scene_front(s, b, x, L, r, c, i):
    S = s['side']
    if i > 2:
        sd = i - 3; n = b['f']['res'][sd] or 24; x['k'] = 'camp'; h = ('hostA', 'hostB')[sd]
        for j in range(4): T.G(x, 'foot', h, n // 4 + int(j < n % 4), S // 2 - 36000 + (j % 2) * 30000, S // 2 + (j // 2 * 2 - 1) * 24000, 'block', clamp(n // 20, 6, 24), 0, 1000 if sd == 0 else -1000, 0, sd=sd, od='hold', tg=-1, am=0)
        T.G(x, 'lead', h, 13, S // 2 + 26000, S // 2, 'block', 5, 0, 1000 if sd == 0 else -1000, 0, sd=sd, od='hold', tg=-1, am=0); return
    q = b['sec'][i]; x['k'] = 'battle'; x['sec'] = i; x['ph'] = 1; x['act'] = dict(array='line'); x['plan'] = 'line'; need(q['st'] in ('wait', 'fight', 'a', 'b'), 'STALE')
    for sd, h in enumerate(('hostA', 'hostB')): x['acc'][h] = dict(ppl=[q['n'][sd], 0, 0, 0, 0], food=[0, 0, 0], goods=[0, 0, 0], ship=[0, 0, 0], cargo=[0, 0, 0])
    on = q['st'] in ('wait', 'fight'); T.array(s, x, [(sd, h, -1 if sd == 0 else 1, q['n'][sd] if on or q['st'] == 'ab'[sd] else 0, q['mo'][sd]) for sd, h in enumerate(('hostA', 'hostB'))], min(170000, S // 5) if q['st'] == 'wait' else min(70000, S // 9))
    if on: b['hot'] = i; x['seg'].append(['hot', i])
    else: x['ph'] = 2; x['win'] = 'ab'.index(q['st'])
def scene_flood(s, b, x, L, r, c, i):
    q = b['sec'][i]; x['cx'], x['cy'] = q['x'], q['y']; x['sec'] = i; x['lv'] = q['lv']; x['dk'] = q['dk']
    for j, g in enumerate(b['gr']): on = g['j'] == i or g['to'] == i; T.G(x, 'work', g['p'], g['n'], q['x'] + (j - 1) * 26000, q['y'], 'swarm', 9000, 0); x['gr'][-1]['st'] = ('work' if g['st'] == 'work' else 'walk') if on else 'off'
    if q['pl']: n = min(140, s['pool'][q['pl']]['ppl'] // 3); T.G(x, 'folk', q['pl'], n * 7 // 10, q['x'] + 30000, q['y'] + 22000, 'swarm', 16000, 0); T.G(x, 'elder', q['pl'], n - n * 7 // 10, q['x'] - 34000, q['y'] + 26000, 'swarm', 9000, 0)
SCENE = dict(voyage=scene_path, pilgrim=scene_path, front=scene_front, flood=scene_flood)
def tick(s, x):
    """場景裡的一秒，也是世界的一秒。"""
    L, S = T.L(s), s['side']; r, c = T.rc(x['at']); x['t'] += 1; x['pt'] += 1; m = x['me']; seg = x['seg']; b = s['big']
    if seg and seg[-1][0] == 'sec': seg[-1][1] += 1
    else: seg.append(['sec', 1])
    flow(s, 1); b = s['big']
    if x['k'] == 'battle' and 'sec' in x:
        T.STEP['battle'](s, x)
        if x.pop('skip', 0): x['ph'] = 2; x['pt'] = 0; b and cool(s, x, 1)
    elif b:
        x['hour'] = hour(b)
        if b['path']: place(s, b, x)
        elif x['k'] == 'flood':
            q = b['sec'][x['sec']]; x['lv'], x['dk'] = q['lv'], q['dk']
            for g, z in zip(b['gr'], x['gr']): z['st'] = ('work' if g['st'] == 'work' else 'walk') if g['j'] == x['sec'] or g['to'] == x['sec'] else 'off'
        if x['k'] == 'voyage': f = b['f']; x['wind']['f'] = 8 if f['sq'] <= b['t'] < f['sq'] + 5400 else 4
    if 'h' in x and x['h']['on'] and T.K9.second(s, x): pass
    elif m['on'] >= 0:
        g = x['gr'][m['on']]
        if g['st'] == 'off' or g['n'] < 1:
            if 'h' in x and x['h']['on']: T.K9.off(s, x)
            x['nx'] = where(s, b)[m['on']] if b and g['n'] else ''; m['ride'] = m['on']; m['on'] = -1; m['b'] = int(not T.dry(L, S, r, c, m['x'], m['y'])); m['tx'], m['ty'] = m['x'], m['y']; m['st'] = 'idle'; T.tell(x, 'left', m['ride'])
        else: m['x'], m['y'], m['tx'], m['ty'] = g['x'], g['y'], g['x'], g['y']; m['st'] = 'ride'
    elif (m['x'], m['y']) != (m['tx'], m['ty']): T.stroll(s, x, L, r, c)
    else: m['st'] = 'idle'
    for i, (k, px, py) in enumerate(x['sp']):
        if i not in x['got'] and T.hyp(m['x'] - px, m['y'] - py) < (60000 if x['k'] == 'voyage' or m['b'] else 14000): x['got'].append(i); T.tell(x, 'spot', k)
    if not b: x['end'] = 1
def cool(s, x, live):
    """這一塊地的仗，看完了：把結果寫回大事。"""
    A = x['acc']; p = dict(i=x['sec'], n=[sum(g['n'] for g in x['gr'] if g['sd'] == sd and up(g)) for sd in (0, 1)], mo=[], dead=[A[h]['ppl'][2] for h in ('hostA', 'hostB')], hurt=[A[h]['ppl'][4] for h in ('hostA', 'hostB')], win=x.get('win', -2))
    for sd in (0, 1): l = [g for g in x['gr'] if g['sd'] == sd and up(g)]; n = sum(g['n'] for g in l); p['mo'].append(sum(g['n'] * g['mo'] for g in l) // n if n else 0)
    x['seg'].append(['cool', p]); chill(s, p)
def up(g): return g['st'] not in ('flee', 'gone') and g['n'] > 0
def chill(s, p):
    b = s['big']; q = b['sec'][p['i']]; b['hot'] = -1; q['st'] = 'fight'; q['n'], q['mo'] = p['n'][:], p['mo'][:]
    for sd, h in enumerate(('hostA', 'hostB')): a = b['acc'][h]['ppl']; a[2] += p['dead'][sd]; a[4] += p['hurt'][sd]; q['dn'] += p['dead'][sd] + p['hurt'][sd]
    if p['win'] >= 0: q['mo'][1 - p['win']] = 0; q['mo'][p['win']] = max(40, q['mo'][p['win']])
    fall(s, b, p['i'])
def leave(s, x):
    if s['big'] and s['big']['hot'] >= 0: cool(s, x, 0)
    z = dict(at=x['at'], got=sorted(x['got']), k=x['k'], t=x['t']); been(s, z); s['on'] = {}; return z
def touch(s, d): m = s['me']; m['st'] = clamp(m['st'] + d.get('st', 0), 0, 100); m['name'] = clamp(m['name'] + d.get('name', 0), 0, 100)
def been(s, z):
    """你去過這一格。只記看過的特別地方。"""
    m = s['me']; m['went'] += 1; m['st'] = clamp(m['st'] + dict(battle=6, camp=1, flood=3, voyage=1, pilgrim=-3).get(z['k'], 0), 0, 100)
    if z['got']: s['kn'][z['at']] = sorted(set(s['kn'].get(z['at'], [])) | set(z['got']))
    if z.get('me'): touch(s, z['me'])
def pass_time(s, m, halt):
    """看著地圖過時間。halt：有事情就停下來。回傳實際過了幾秒。"""
    n = 0
    while n < m * 60:
        d = 60 - s['sec'] % 60; hit = flow(s, d); n += d
        if not s['big'] or halt and hit: break
    return n
def where(s, b):
    """每一部分現在在哪一格（給地圖用）。"""
    L = T.L(s)
    if not b['path']: return [q['at'] for q in b['sec']]
    D = lens(b['path']); return [cid(L.cell(*at(b['path'], D, g['s'])[:2])) for g in b['gr']]
def options(s):
    b = s['big']
    if not b or not b['ask']: return []
    return [dict(k=o[0], t=o[1], w=o[2], ok=int(b['al'] == 'lead')) for o in opts(b, b['ask'])]
def look(s):
    """給畫面看的：每一部分在哪一格、離目的地多遠、最前面和最後面差多遠（公釐）。"""
    b = s['big']; w = where(s, b); return dict(i=b['i'], k=b['k'], t=b['t'], hour=hour(b), night=int(night(b)), ask=b['ask'], opt=options(s), cells=b['cells'], at=w, spread=spread(b), len=b.get('len', 0))

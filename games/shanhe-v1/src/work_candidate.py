"""職業：用目標來分。

一種職業就是一個要達成的目標（收成夠吃、病人活下來、東西沒有被偷……）。時代變了，名稱、工具會變，目標不變。
每一份職業有自己的一小塊責任：一塊田、幾個病人、幾個學生；答應做的時間越多，責任越大。每天照你花的時間、做得好不好、累不累往前走；到期看一次，做到或沒做到。
一個人可以同時做好幾種。一天的時間只有那麼多，換來換去要花力氣，兩個地方太遠要走路；有些職業互相幫忙，有些的目標會打架。
也可以走進那塊地親手做一班：做得好不好，就用在當天，不會多出時間。沒有親手做的日子，照你的本事算。
全部是整數。數字是遊戲的假設。web/work_core.js 逐函式對應。
"""
import json
from src import valley_candidate as V
need, clamp, roll = V.need, V.clamp, V.roll
K = json.loads((V.BASE.parent / 'work' / 'work.json').read_text('utf-8'))
J, WAY, ERAS = K['job'], K['way'], list(K['era'])
T = None  # tile_candidate，載入後由它填進來
PLACES = ('port', 'farm1', 'farm2', 'tribe', 'herd', 'camp')


# ---------- 查 ----------
def era(s): return s.get('era', 'song')
def so(p): return T.B['place'][p]['so']
def title(s, k, p=None, e=None):
    """這個時代、這種社會，怎麼叫這個職業。"""
    e = e or era(s); q = J[k]; a = q['alt'].get(so(p)) if p else None; return (a or [q['n'][z] for z in ERAS])[ERAS.index(e)]
def job(s, i): return next((j for j in s.get('w', {}).get('js', []) if j['i'] == i), None)
def shore(s, p):
    """離聚落最近、夠深的水：[岸上的點, 水裡的點]，用整張地圖的座標。"""
    L = T.L(s); q = L.place[p]; M = L.__dict__.setdefault('_sh', {})
    if p not in M:
        b = None
        for a in range(24):
            u, v = T.K9.si(a * 171), T.K9.co(a * 171)
            for d in range(q['r'] * 4 // 10, q['r'] * 4 // 10 + 2600000, 6000):
                if b and d >= b[0]: break
                x, y = q['x'] + u * d // 10000, q['y'] + v * d // 10000
                if (y // s['side'], x // s['side']) != tuple(q['k']) or x < 0 or y < 0: break
                if L.depth(x, y) > 900:
                    if b is None or d < b[0]:
                        e = d
                        while e > 0 and L.depth(q['x'] + u * e // 10000, q['y'] + v * e // 10000) > 500: e -= 700
                        b = (d, [q['x'] + u * e // 10000, q['y'] + v * e // 10000], [q['x'] + u * (d + 6000) // 10000, q['y'] + v * (d + 6000) // 10000])
                    break
        M[p] = b[1:] if b else 0
    return M[p]
def can(s, k, p):
    """這個時代、這個地方有沒有人做這個。回傳代碼，空的就是可以。"""
    if not title(s, k, p): return 'NOT_YET'
    if so(p) not in J[k]['so']: return 'NOT_HERE'
    if era(s) == 'stone' and so(p) in ('town', 'herd'): return 'NOT_YET'
    if k == 'fish' and not shore(s, p): return 'NO_SEA'
    if s['me']['y'] < 14: return 'YOUNG'
    if k == 'fight' and s['me']['y'] < 18: return 'ADULT'
    return ''
def skill(w, k): return max(w['sk'].get(k, 0), max([v * 4 // 10 for q, v in w['sk'].items() if J[q]['fam'] == J[k]['fam'] and q != k], default=0))
def rank(w, k): v = skill(w, k); return 0 if v < 200 else 1 if v < 650 else 2
def auto(s, j):
    """沒有親手做的日子，做得多好。"""
    w = s['w']; return clamp(38 + skill(w, j['k']) // 22 - w['tired'] // 5 + dict(care=8, norm=0, push=-12)[j['way']], 8, 92)
def far(s, a, b):
    """來回要走多久，單位是十分之一小時。"""
    L = T.L(s); A, Z = L.place[a], L.place[b]; v = dict(stone=4, iron=4, song=5, clean=16, now=30)[era(s)]; return T.hyp(A['x'] - Z['x'], A['y'] - Z['y']) * 2 // (v * 100000)
def plan(s, js=None):
    """今天的時間怎麼分：每一份實際做多久、走路多久、總共多久。"""
    w = s['w']; js = w['js'] if js is None else js; n = len(js); o = []; trip = {}; home = js[0]['p'] if js else ''
    for j in js:
        if j['p'] != home and j['k'] != 'trade': trip[j['p']] = far(s, home, j['p'])
    for j in js: m = sum(z['p'] == j['p'] and z['k'] != 'trade' for z in js); t = trip.get(j['p'], 0) // max(1, m) if j['k'] != 'trade' else 0; o.append(max(0, j['h'] * 10 - t) * max(80, 104 - 4 * n) // 100)
    return dict(h=o, walk=sum(trip.values()), all=sum(j['h'] for j in js) * 10)
def pairs(js):
    """哪些職業互相幫忙，哪些打架。"""
    k = {j['k'] for j in js}; return [q for q in K['pair'] if q[0] in k and q[1] in k and (q[2] == 'good' or q[0] != 'trade' or len({j['p'] for j in js if j['k'] in q[:2]}) == 1)]


# ---------- 接下來、不做了、改時間 ----------
FRESH = dict(grow=lambda r, z: dict(g=0, m=50, d=8, got=0), hunt=lambda r, z: dict(pop=8000, a=0, got=0), herd=lambda r, z: dict(n=24 * z // 100, f=60), fish=lambda r, z: dict(pop=9000, a=0, got=0), make=lambda r, z: dict(pr=0, done=0, bad=0), heal=lambda r, z: dict(pt=[[35 + r(40, 'a'), 0], [30 + r(30, 'b'), 0]], ok=0, dead=0), trade=lambda r, z: dict(got=0, coin=0, fr='', to='', go=0), guard=lambda r, z: dict(th=0, nab=0), fight=lambda r, z: dict(dr=300), build=lambda r, z: dict(r=62, b=58, d=55, fell=0), teach=lambda r, z: dict(kid=[8 + r(26, 'k', i) for i in range(max(2, 6 * z // 100))]), book=lambda r, z: dict(er=20, lag=0), rite=lambda r, z: dict(a=0))
def size(k, h): return 100 if k in ('fight', 'rite') else clamp(h * 100 // J[k]['hn'], 20, 130)
def boot(s):
    if 'w' not in s: s['w'] = dict(js=[], sk={}, tired=0, sick=0, coin=0, n=1, log=[], hist=[])
    return s['w']
def check_job(s, a):
    """先看能不能，再寫進世界。"""
    o = a.get('op'); w = s.get('w') or dict(js=[], n=1); need(o in ('take', 'quit', 'set'), 'BAD_ARGS'); h, way = a.get('h'), a.get('way', 'norm')
    if o == 'take':
        k, p = a.get('k'), a.get('p'); need(k in J, 'NO_JOB'); need(p in PLACES, 'BAD_ARGS'); c = can(s, k, p); need(not c, c or 'NO_JOB'); need(not any(j['k'] == k for j in w['js']), 'HAVE'); need(len(w['js']) < 6, 'TOO_MANY'); need(type(h) is int and 1 <= h <= 14 and way in WAY, 'BAD_ARGS'); js = w['js'] + [dict(k=k, p=p, h=h)]
    else:
        j = next((j for j in w['js'] if j['i'] == a.get('i')), None); need(bool(j), 'NO_JOB')
        if o == 'quit': return
        need((h is None or type(h) is int and 1 <= h <= 14) and way in WAY, 'BAD_ARGS'); js = [dict(z, h=h or z['h']) if z is j else z for z in w['js']]
    need(sum(j['h'] for j in js) <= 16, 'HOURS')
    need(all(far(s, js[0]['p'], j['p']) <= 60 for j in js if j['k'] != 'trade'), 'SPLIT')
def apply(s, a):
    w = boot(s); o = a['op']
    if o == 'take': i = w['n']; w['n'] += 1; w['js'].append(dict(i=i, k=a['k'], p=a['p'], h=a['h'], way=a.get('way', 'norm'), d0=s['day'], z=size(a['k'], a['h']), tq=-1, sd=-1, hq=0, c=FRESH[a['k']](lambda m, *t: roll(s, m, 'w', i, *t), size(a['k'], a['h'])))); note(s, 'take', i, a['k'], a['p'])
    elif o == 'quit': j = job(s, a['i']); w['js'].remove(j); note(s, 'quit', j['i'], j['k'], j['p'])
    else:
        j = job(s, a['i'])
        if a.get('h'): j['h'] = a['h']
        if a.get('way'): j['way'] = a['way']
def note(s, c, i, k, p, *a):
    l = s['w']['log']; l.append([s['day'], c, i, k, p, *a])
    if len(l) > 80: del l[0]


# ---------- 一天 ----------
def day(s):
    w = s.get('w')
    if not w or not w['js']: return
    pl = plan(s); tot = pl['all'] + pl['walk']; js = w['js'][:]; good = {}
    for a, b, kind, _, v in pairs(js):
        if kind == 'good': good[a] = good.get(a, 0) + v; good[b] = good.get(b, 0) + v
    rest = w['sick'] > 0
    if rest: w['sick'] -= 1; w['tired'] = max(0, w['tired'] - 14)
    else:
        w['tired'] = clamp(w['tired'] + (tot - 100) // 10 - w['tired'] // 25 + sum(j['way'] == 'push' for j in js) * 2 if tot >= 110 else w['tired'] - 4 + sum(j['way'] == 'push' for j in js), 0, 100)
        if w['tired'] >= 96: w['sick'] = 3; note(s, 'spent', 0, '', '')
    for j, h in zip(js, pl['h']):
        q = j['tq'] if j['tq'] >= 0 else auto(s, j); k = j['k']; e = 0 if rest else h * 1000 // (J[k]['hn'] * j['z']) * q // 62 * WAY[j['way']][2] // 100 * (100 + min(30, good.get(k, 0))) // 100
        r = lambda m, *t, i=j['i']: roll(s, m, 'w', i, s['day'], *t); DAY[k](s, w, j, j['c'], e, q, r); v = w['sk'].get(k, 0)
        if not rest: w['sk'][k] = min(1000, v + max(1, min(h, 100) * (40 + q) * (1000 - v) // (700000 if j['tq'] < 0 else 350000)))
        u = w['sk'].get(k, 0)
        if (v < 200) != (u < 200) or (v < 650) != (u < 650): note(s, 'bigger', j['i'], k, j['p'], rank(w, k))
        j['tq'] = -1
        if s['day'] - j['d0'] >= J[k]['term']: due(s, w, j)
def due(s, w, j):
    """到期：做到了沒有。"""
    k = j['k']; pct, a, y, ok = state(s, j); m = s['me']; w['hist'].append([s['day'], j['i'], k, j['p'], int(ok), *a]); w['hist'] = w['hist'][-60:]; note(s, 'won' if ok else 'lost', j['i'], k, j['p'], *a); m['name'] = clamp(m['name'] + (4 if ok else -3), 0, 100); m['st'] = clamp(m['st'] + (-6 if ok else 7), 0, 100); w['coin'] += (J[k]['term'] * j['h'] // 8 if ok else J[k]['term'] * j['h'] // 20)
    for x, y, kind, _, v in pairs(w['js']):
        if kind == 'bad' and k == x and roll(s, 100, 'w', j['i'], s['day'], 'doubt') < 60:
            note(s, 'doubt', j['i'], x, j['p'], y)
            if x == 'heal': m['st'] = clamp(m['st'] + v, 0, 100)
            else: m['name'] = clamp(m['name'] - v, 0, 100)
    z0 = j['z']; j['z'] = size(k, j['h']); c, f = j['c'], FRESH[k](lambda m, *t: roll(s, m, 'w', j['i'], s['day'], *t), j['z'])
    for z in ('pop', 'n', 'f', 'dr', 'r', 'b', 'd', 'er'):
        if z in c and k in ('hunt', 'fish', 'herd', 'fight', 'build', 'book'): f[z] = max(c[z], 20) if k == 'build' else max(c[z], 1200) if z == 'pop' else c[z]
    if k == 'herd': f['n'] = max(2, c['n'] * j['z'] // z0)
    if k == 'heal': f['pt'] = c['pt']
    j['c'] = f; j['d0'] = s['day']
def d_grow(s, w, j, c, e, q, r):
    if r(100, 'rain') < 22: c['m'] += 30 + r(25, 'mm')
    c['d'] = clamp(c['d'] + 5 - e * 6 // 100, 0, 90); c['m'] = clamp(c['m'] - 6 + (e * 9 // 100 if c['m'] < 45 else 0), 0, 100); c['g'] += clamp(c['m'] * 2, 25, 100) * (100 - c['d']) // 100; c['got'] = c['g'] * j['z'] // 2000
def wild(j, c, e, q, k, eat, poach=0):
    """k：好不好抓；eat：抓一份少多少，手藝好的人會挑，小的放走；poach：別人偷抓多少。"""
    n = e * c['pop'] * k // 1000000; c['a'] += n * j['z']; c['got'] += c['a'] // 1000; c['a'] %= 1000; c['pop'] = clamp(c['pop'] - n * eat * (100 if q < 72 else 74) // 1000 - poach + c['pop'] * (12000 - c['pop']) // 240000, 0, 12000)
def d_hunt(s, w, j, c, e, q, r): wild(j, c, e, q, 50, 4 if era(s) in ('clean', 'now') else 44, max(0, 230 - e * 2) if era(s) in ('clean', 'now') else 0)
def d_fish(s, w, j, c, e, q, r): wild(j, c, e, q, 80, 25)
def d_herd(s, w, j, c, e, q, r):
    c['f'] = clamp(c['f'] + e * 6 // 100 - 4, 0, 100)
    if r(100, 'stray') < 1 + 7 * (100 - min(100, e)) // 100: c['n'] = max(0, c['n'] - 1)
    if c['f'] < 35 and r(100, 'thin') < 9: c['n'] = max(0, c['n'] - 1)
    if c['f'] > 58 and r(100, 'calf') < 2 + c['n'] // 8: c['n'] += 1
def d_make(s, w, j, c, e, q, r):
    c['pr'] += e * 6 * j['z'] // 1000
    while c['pr'] >= 100:
        c['pr'] -= 100; c['done'] += 1; s['pool'][j['p']]['goods'] += 1; s['made']['goods'] += 1
        if r(100, 'bad', c['done']) > q + 24: c['bad'] += 1
def d_heal(s, w, j, c, e, q, r):
    if r(100, 'new') < 50 * j['z'] // 100 and len(c['pt']) < 14: c['pt'].append([28 + r(48, 'sev'), 0])
    c['pt'].sort(key=lambda p: (-p[0], -p[1])); left = e * 27 * j['z'] // 10000; keep = []
    for i, p in enumerate(c['pt']):
        g = min(10, left); left -= g; p[0] += 1 + r(5, 'up', i) - g - (3 if r(100, 'self', i) < 45 else 0); p[1] += 1
        if p[0] <= 0: c['ok'] += 1; note(s, 'cured', j['i'], 'heal', j['p'])
        elif p[0] >= 100: c['dead'] += 1; note(s, 'died', j['i'], 'heal', j['p'])
        else: keep.append(p)
    c['pt'] = keep
def d_trade(s, w, j, c, e, q, r):
    P = s['pool']; rate = lambda p: P[p]['goods'] * 1000 // max(1, P[p]['ppl'])
    if not c['to']:
        l = [p for p in PLACES if p != 'camp' and not (era(s) == 'stone' and so(p) in ('town', 'herd'))]; c['fr'] = j['p'] if P[j['p']]['goods'] >= 40 else max(l, key=lambda p: (rate(p), -PLACES.index(p))); c['to'] = min([p for p in l if p != c['fr']], key=lambda p: (rate(p), PLACES.index(p))); c['go'] = 0
    c['go'] += e; L = T.L(s); H, A, Z = L.place[j['p']], L.place[c['fr']], L.place[c['to']]; D = T.hyp(A['x'] - Z['x'], A['y'] - Z['y']) + T.hyp(A['x'] - H['x'], A['y'] - H['y']); n = 60 + D // dict(stone=250000, iron=350000, song=400000, clean=1500000, now=3000000)[era(s)] * 10
    if c['go'] < n: return
    k = min(max(1, (8 if era(s) in ('stone', 'iron') else 10 if era(s) == 'song' else 16) * j['z'] // 100), max(0, P[c['fr']]['goods'] - 12)); c['go'] = 0; a = c['to']; c['to'] = ''
    if not k: return
    P[c['fr']]['goods'] -= k
    if r(100, 'rob') < 4: s['gone']['goods'] += k; P[c['fr']]['lost'] += k; c['coin'] -= k * 2; note(s, 'theft', j['i'], 'trade', j['p']); return
    P[a]['goods'] += k; c['got'] += k; g = k * clamp(q - 40, -10, 50) // 20; c['coin'] += g; w['coin'] += g
def d_guard(s, w, j, c, e, q, r):
    P = s['pool'][j['p']]
    if r(100, 'try') < (16 + max(0, 50 - P['mood']) // 4) * max(60, j['z']) // 100:
        if r(100, 'stop') < 25 + min(70, e * 7 // 10):
            if r(2, 'nab'): c['nab'] += 1; note(s, 'nab', j['i'], 'guard', j['p'])
        else:
            c['th'] += 1; note(s, 'theft', j['i'], 'guard', j['p'])
            if P['goods'] > 0: P['goods'] -= 1; s['gone']['goods'] += 1; P['lost'] += 1
def d_fight(s, w, j, c, e, q, r): c['dr'] = clamp(c['dr'] + e * 30 // 100 - 12, 0, 1000)
def d_build(s, w, j, c, e, q, r):
    for z in 'rbd': c[z] = max(0, c[z] - r(3, z))
    if r(100, 'storm') < 5: z = 'rbd'[r(3, 'which')]; c[z] = max(0, c[z] - 16); note(s, 'storm', j['i'], 'build', j['p'], z)
    n = e * 45 // 1000
    for _ in range(n): z = min('rbd', key=lambda z: (c[z], 'rbd'.index(z))); c[z] = min(100, c[z] + 1)
    for z in 'rbd':
        if c[z] == 0: c['fell'] += 1; c[z] = 20; note(s, 'fell', j['i'], 'build', j['p'], z)
def d_teach(s, w, j, c, e, q, r):
    for i, v in enumerate(c['kid']):
        if v < 0: continue
        ap = 65 + roll(s, 70, 'w', j['i'], 'apt', i)
        g = e * 12 * ap // 1000; c['kid'][i] = v + g // 100 + int(r(100, 'bit', i) < g % 100)
        if (e < 24 or j['way'] == 'push') and r(100, 'bore', i) < 2: c['kid'][i] = -1
def d_book(s, w, j, c, e, q, r):
    c['lag'] = clamp(c['lag'] + 10 - e * 16 // 100, 0, 200); c['er'] = clamp(c['er'] + int(c['lag'] > 15) + r(2, 'er') - (e * 2 // 100 if c['lag'] <= 15 else 0) + (3 if r(100, 'slip') > q + 28 else 0), 0, 100)
def d_rite(s, w, j, c, e, q, r):
    P = s['pool'][j['p']]; c['a'] += e * 6 // 10
    if P['mood'] > 45 and not r(5, 'fade'): P['mood'] -= 1
    while c['a'] >= 100: c['a'] -= 100; P['mood'] = min(100, P['mood'] + 1)
DAY = dict(grow=d_grow, hunt=d_hunt, herd=d_herd, fish=d_fish, make=d_make, heal=d_heal, trade=d_trade, guard=d_guard, fight=d_fight, build=d_build, teach=d_teach, book=d_book, rite=d_rite)
def state(s, j):
    """離目標多遠：[百分之幾, 給人看的數字, 卡在哪裡, 現在看算不算做到]。"""
    k, c = j['k'], j['c']; t = J[k]['term']; a = s['day'] - j['d0']; pc = lambda v, g: clamp(v * 100 // max(1, g), 0, 100)
    if k == 'grow': n = 4 * j['z']; return pc(c['got'], n), [c['got'], n], 'DRY' if c['m'] < 28 else 'WEED' if c['d'] > 38 else 'LATE' if a > 88 else 'OK', c['got'] >= n
    if k in ('hunt', 'fish'): n = dict(hunt=92, fish=118)[k] * j['z'] // 100; p = c['pop'] // 100; lo = 50 if k == 'hunt' else 45; return min(pc(c['got'], n), pc(p, lo)), [c['got'], n, p], 'FEW' if p < lo + 8 else 'SLOW' if c['got'] * t < n * a * 9 // 10 else 'OK', c['got'] >= n and p >= lo
    if k == 'herd': n = 24 * j['z'] // 100; return min(pc(c['n'], n), pc(c['f'], 50)), [c['n'], n, c['f']], 'THIN' if c['f'] < 50 else 'LOST' if c['n'] < n else 'OK', c['n'] >= n and c['f'] >= 50
    if k == 'make': n = max(2, 10 * j['z'] // 100); return max(0, pc(c['done'], n) - max(0, c['bad'] - 1) * 20), [c['done'], n, c['bad']], 'BAD' if c['bad'] > 1 else 'SLOW' if c['done'] * t < n * a * 8 // 10 else 'OK', c['done'] >= n and c['bad'] <= 1
    if k == 'heal': return clamp(100 - max(0, c['dead'] - 1) * 50 - sum(p[0] > 70 for p in c['pt']) * 12, 0, 100), [c['ok'], c['dead'], len(c['pt'])], 'MANY' if len(c['pt']) > 6 else 'HARD' if any(p[0] > 66 for p in c['pt']) else 'OK', c['dead'] <= 1
    if k == 'trade': n = 60 * j['z'] // 100; return pc(c['got'], n) if c['coin'] >= 0 else pc(c['got'], n) // 2, [c['got'], n, c['coin']], 'SLOW' if c['got'] * t < n * a * 8 // 10 else 'OK', c['got'] >= n and c['coin'] >= 0
    if k == 'guard': return clamp(100 - c['th'] * 34, 0, 100), [c['th'], 2, c['nab']], 'POOR' if s['pool'][j['p']]['mood'] < 40 else 'THIN' if c['th'] else 'OK', c['th'] <= 2
    if k == 'fight': return pc(c['dr'], 700), [c['dr'] // 10, 70], 'RUST' if c['dr'] < 700 else 'OK', c['dr'] >= 700
    if k == 'build': v = min(c[z] for z in 'rbd'); return 0 if c['fell'] else pc(v, 50), [c['r'], c['b'], c['d']], 'OK' if v >= 50 else dict(r='ROOF', b='BRIDGE', d='DIKE')[min('rbd', key=lambda z: (c[z], 'rbd'.index(z)))], v >= 50 and not c['fell']
    if k == 'teach': m = len(c['kid']); g = (m * 2 + 2) // 3; n = sum(v >= 70 for v in c['kid']); return min(100, sum(clamp(v, 0, 70) for v in sorted(c['kid'])[-g:]) * 100 // (70 * g)), [n, g], 'BORED' if min(c['kid']) < 0 else 'SLOW' if sum(c['kid']) < (15 + a) * m else 'OK', n >= g
    if k == 'book': return clamp(100 - max(0, c['er'] - 10) * 3, 0, 100), [c['er'], 10], 'LAG' if c['lag'] > 15 else 'OFF' if c['er'] > 10 else 'OK', c['er'] <= 10
    v = s['pool'][j['p']]['mood']; return pc(v, 60), [v, 60], 'LOW' if v < 60 else 'OK', v >= 60


# ---------- 親手做一班 ----------
def begin(s, x, i):
    """把今天要做的幾步，擺到這塊地上。"""
    w = s.get('w') or {}; j = job(s, i); need(bool(j), 'NO_JOB'); L = T.L(s); q = L.place[j['p']]; r, c = q['k']; need(x['at'] == T.cid(r, c), 'NO_WORK'); need(j['sd'] != s['day'], 'LATER'); x['wk'] = dict(j=i, k=j['k'], st=[], i=0, sc=0, mx=0, bag=[]); st, bag, hr = shift(s, x, j, q, L); x['wk'].update(st=st, bag=bag); x['hour'] = hr; m = x['me']
    z = st[0]; p = z.get('p') or [z.get('a') or z.get('b') or (z.get('at') or [[m['x'], m['y']]])[0]]; p = p[0] if type(p[0]) is list else p; sea = z['v'] == 'shoot' and 'p' in z; f = z['at'][0] if sea else z['b'] if z['v'] == 'drive' else None; p = z['at'][0] if z['v'] == 'drive' else p; a = T.K9.ang(p[0] - f[0], p[1] - f[1]) if f else T.K9.ang(x['cx'] - p[0], x['cy'] - p[1]); d = 1200 if sea else 9000 if f else 7000; m['x'], m['y'] = stand(s, x, p[0] + T.K9.si(a) * d // 10000, p[1] + T.K9.co(a) * d // 10000); m['tx'], m['ty'] = m['x'], m['y']; m['b'] = 0
def stand(s, x, px, py, deep=400):
    """附近站得住的地方。"""
    L, S = T.L(s), s['side']; r, c = T.rc(x['at'])
    for d in range(0, 60000, 4000):
        for a in range(8 if d else 1):
            u, v = px + T.K9.si(a * 512) * d // 10000, py + T.K9.co(a * 512) * d // 10000
            if 6000 <= u < S - 6000 and 6000 <= v < S - 6000 and L.depth(c * S + u, r * S + v) < deep and abs(L.height(c * S + u + 3000, r * S + v) - L.height(c * S + u, r * S + v)) < 2600: return [u, v]
    return [clamp(px, 6000, S - 6001), clamp(py, 6000, S - 6001)]
def shift(s, x, j, q, L):
    k, e, S = j['k'], era(s), s['side']; r0, c0 = q['k']; cx, cy = q['x'] - c0 * S, q['y'] - r0 * S; R = q['r']; P = min(21000, R * 29 // 100); si, co = T.K9.si, T.K9.co; rr = lambda m, *t: roll(s, m, 'w', j['i'], s['day'], 'st', *t); a0 = rr(4096, 'a')
    at = lambda a, d: stand(s, x, cx + si(a) * d // 10000, cy + co(a) * d // 10000); pt = lambda l: [[u, v, 0, -1] for u, v in l]; ring = lambda n, d, a=0: [at(a0 + a + i * 4096 // n, d) for i in range(n)]; old = e in ('stone', 'iron', 'song'); hit = lambda n, it, ds, l, t, **o: dict(v='hit', t=t, it=it, ds=ds, n=n, p=pt(l), **o); carry = lambda what, a, b, n, t: dict(v='carry', t=t, what=what, a=a, b=b, n=n, c=0); hand = lambda it, sq, l, n, t: dict(v='hand', t=t, it=it, q=sq, n=n, p=pt(l)); ask = lambda p, l, t: dict(v='ask', t=t, p=p, q=[[z, [o[1] for o in K['q'][z][1]]] for z in l], c=0); visit = lambda l, h, t: dict(v='visit', t=t, p=[[u, v, 0, 0] for u, v in l], hold=h)
    def grid(o, nx, ny, g): f = si(a0), co(a0); return [stand(s, x, o[0] + ((i * 2 - nx + 1) * f[1] + (n * 2 - ny + 1) * f[0]) * g // 20000, o[1] + (-(i * 2 - nx + 1) * f[0] + (n * 2 - ny + 1) * f[1]) * g // 20000) for n in range(ny) for i in range(nx)]
    if k == 'grow':
        o = next((p for p in (at(a0 + i * 512, R + 26000) for i in range(8)) if T.hyp(p[0] - cx, p[1] - cy) > R), at(a0, R + 26000)); well = stand(s, x, o[0] + 13000, o[1] + 6000); a = s['day'] - j['d0']
        if so(j['p']) == 'forage': return [visit(ring(5, R * 13 // 10), 34, 'walk'), carry('sheaf', at(a0, R * 12 // 10), [cx, cy], 2, 'sheaf')], [], 8
        if a >= 88: return [hit(2, 'sickle', [0, 1], grid(o, 4, 2, 2400), 'reap', alt=1), carry('sheaf', o, stand(s, x, o[0] - 14000, o[1]), 3, 'sheaf')], ['sickle'], 9
        if a < 20: return [hit(3, 'hoe', [2], grid(o, 3, 2, 2600), 'till'), carry('water', well, o, 2, 'water')], ['hoe'], 7
        return [hit(2, 'hoe', [0, 1], grid(o, 3, 2, 2600), 'weed'), carry('water', well, o, 3, 'water')], ['hoe'], 7
    if k == 'hunt':
        if old: g = at(a0, R * 16 // 10 + 40000); return [dict(v='shoot', t='bow', it='bow', an='deer', n=2, max=9, c=0, at=[stand(s, x, g[0] + (i % 3 - 1) * 9000, g[1] + (i // 3) * 9000 - 4000) for i in range(6)])], ['bow'], 7
        return [visit(ring(6, R * 15 // 10), 30, 'walk')], [], 7
    if k == 'herd': o = at(a0, R * 12 // 10 + 14000); b = at(a0 + 300, R * 95 // 100); return [dict(v='drive', t='pen', an='sheep', n=6, c=0, b=b, r=8500, at=[stand(s, x, o[0] + (i % 4 * 2 - 3) * 2200, o[1] + (i // 4 * 2 - 1) * 2600) for i in range(8)]), carry('water', stand(s, x, b[0] + 12000, b[1]), b, 2, 'water')], ['crook'], 16
    if k == 'fish': a, b = shore(s, j['p']); a = stand(s, x, a[0] - c0 * S, a[1] - r0 * S, 700); b = [b[0] - c0 * S, b[1] - r0 * S]; d = max(1, T.hyp(b[0] - a[0], b[1] - a[1])); u, v = (b[0] - a[0]) * 1000 // d, (b[1] - a[1]) * 1000 // d; w = clamp(d, 9000, 12000); return [dict(v='shoot', t='net', it='net', an='fish', n=4, max=11, c=0, p=[a], at=[[clamp(a[0] + u * (w + f) // 1000 - v * g // 1000, 1000, S - 1001), clamp(a[1] + v * (w + f) // 1000 + u * g // 1000, 1000, S - 1001)] for f, g in ((0, 0), (2000, 6000), (1000, -6000), (4000, 12000), (3000, -12000), (5000, 2000))])], ['net'], 6
    if k == 'make':
        a = at(a0, P * 6 // 10); f = stand(s, x, a[0] + 11000, a[1] + 3000)
        if e == 'stone': return [carry('stone', f, a, 1, 'haul'), hit(10, 'hammer', [0, 1], [a], 'knap', alt=1)], ['hammer'], 9
        if old: return [carry('coal', f, a, 1, 'coal'), hit(12, 'hammer', [2], [a], 'forge', per=26, win=5)], ['hammer'], 9
        return [hand('lever', [2, 3, 0, 1], grid(a, 3, 1, 5200), 4, 'gear')], ['lever'], 9
    if k == 'heal': a = at(a0, P * 5 // 10); return [carry('med', stand(s, x, a[0] + 10000, a[1] - 4000), a, 1, 'wash'), hand('', [3, 0, 1, 2], grid(a, 3, 1, 5200), 4, 'cure'), ask(a, ['h1'], 'talk')], [], 10
    if k == 'trade': a = at(a0, P); b = at(a0 + 1700, P * 8 // 10); return [carry('crate', a, b, 4, 'load'), ask(b, ['p1', 'p2', 'p3'], 'deal')], [], 10
    if k == 'guard': g = at(a0 + 900, P + 9000); return [visit(ring(5, P + 3000, 300), 22, 'round'), dict(v='catch', t='thief', an='thief', at=[g])], ['torch'], 22
    if k == 'fight': return [dict(v='spar', t='spar', n=3, c=0, p=[at(a0, P * 6 // 10)])], ['staff'], 8
    if k == 'build': a = at(a0, P); b = at(a0 + 900, P * 7 // 10); return [carry('stone' if e in ('stone', 'iron') else 'plank', a, b, 4, 'haul'), hit(2, 'hammer', [2], grid(b, 4, 1, 2400), 'nail')], ['hammer'], 9
    if k == 'teach': a = at(a0, P * 6 // 10); return [ask(a, ['t1', 't2', 't3'], 'ask'), hand('brush', [1, 3, 0, 2, 1, 3], [a], 6, 'write')], ['brush'], 9
    if k == 'book':
        l = ring(4, P * 8 // 10); n = [20 + rr(40, 'n', i) for i in range(4)]; w = rr(4, 'w'); o = [v + (3 + rr(6, 'off') if i == w else 0) for i, v in enumerate(n)]; v = visit(l, 24, 'count'); v['num'] = n; z = ask([cx, cy], [], 'find'); z['q'] = [['b1', [100 if i == w else 15 for i in range(4)]]]; z['led'] = o; z['p'] = at(a0, P // 4); return [v, z], [], 14
    a = at(a0, P * 5 // 10); return [carry('bowl', at(a0 + 1400, P), a, 3, 'offer'), hand('', [2, 3], [a], 6, 'bow2'), ask(a, ['r1' if rr(2, 'r') else 'r2'], 'talk')], [], 17
def ended(s, x):
    """離開的時候：今天親手做的這一班幾分。沒有動手就不算。"""
    w = x.get('wk'); j = job(s, w['j']) if w else None; return [j['i'], T.K9.grade(x, auto(s, j))] if j and w['mx'] else None
def done(s, a):
    j = job(s, a[0])
    if j: j['tq'] = a[1]; j['sd'] = s['day']; j['hq'] += 1; note(s, 'hand', j['i'], j['k'], j['p'], a[1])


# ---------- 給畫面看的 ----------
def view(s):
    w = s.get('w')
    if not w: return dict(js=[], plan=dict(h=[], walk=0, all=0), pair=[])
    return dict(js=[dict(i=j['i'], k=j['k'], p=j['p'], n=title(s, j['k'], j['p']), lv=rank(w, j['k']), sk=skill(w, j['k']), q=auto(s, j), left=J[j['k']]['term'] - (s['day'] - j['d0']), st=list(state(s, j)), hand=int(j['sd'] == s['day'])) for j in w['js']], plan=plan(s), pair=pairs(w['js']))

"""一生：一個人在某個社會、某個時代、某個階級裡，從出生到老。全整數、可重播，生產沿用 life_candidate。

玩家跟著一個人。他還小的時候，玩家替養他的人決定；過了那個社會認定的年紀，才換成他自己決定。
沒有劇本決定誰會死：每一季、每一個人都照他的年紀、吃得好不好、有沒有媽媽、住在哪裡來算。
跟著的人走了，可以換成家裡別的人，或等下一個孩子出生。JavaScript 版 web/saga_core.js 逐函式對應。
"""
import copy, functools, json
from src import genome_candidate as G, valley_candidate as V, life_candidate as L
P = V.BASE.parent / 'saga'
B = json.loads((P / 'base.json').read_text('utf-8')); EV = {e['k']: e for e in json.loads((P / 'events.json').read_text('utf-8'))['list']}; ORD = list(EV)
SK = ['food', 'craft', 'lore', 'talk', 'fight', 'care']; need, clamp, roll = V.need, V.clamp, V.roll; LUCK = [35, 72, 100, 126]
LAB = dict(forage=dict(stone='stone', iron='stone', song='stone', clean='stone'), tribe=dict(stone='stone', iron='iron', song='iron', clean='clean'), herd=dict(iron='iron', song='iron', clean='clean'))


# ---------- 人 ----------
def soc(s): return B['soc'][s['so']]
def cl(s): return B['cls'][s['so']][s['era']][s['cls']]
def ages(s, p): return s['p'][p]['b'], (s['p'][p]['dt'] if s['p'][p]['at'] == 'dead' else s['t']) - s['p'][p]['b']
def qa(s, p): return ages(s, p)[1]
def yr(s, p): return qa(s, p) // 4
def home(s): return [p for p in order(s) if s['p'][p]['at'] == 'home']
def order(s): return list(s['p'])  # 依出生（建立）先後
def poorhome(s): return s['cls'] in ('tenant', 'labor', 'hand', 'low', 'bond')
def grown(s): return B['grn'].get(s['era'], soc(s)['grown'])
def inks(s): return s['so'] == 'tribe' and s['era'] in ('stone', 'iron', 'song')
def ripe(s, sx):
    """這個時代、這種人家，幾歲開始有人來說親。時代越晚越往後退，最早也要滿十八歲。"""
    v = B['ripe'][s['era']][sx == 'm']
    if s['era'] in ('clean', 'now'): v += (1 if s['cls'] == 'official' else -2 if s['era'] == 'now' and poorhome(s) else 0) - ((3 if s['era'] == 'now' else 1) if s['so'] in ('forage', 'tribe', 'herd') else 0)
    return max(18, v)
def alive(s, p): return p in s['p'] and s['p'][p]['at'] != 'dead'
def here(s, p): return p in s['p'] and s['p'][p]['at'] == 'home'
def kids(s, p): return [q for q in order(s) if p in (s['p'][q]['ma'], s['p'][q]['pa'])]
def sibs(s, p): a = s['p'][p]; return [q for q in order(s) if q != p and (a['ma'] and a['ma'] == s['p'][q]['ma'] or a['pa'] and a['pa'] == s['p'][q]['pa'])]
def person(s, sx, b, dna, **k):
    i = f"p{s['n']}"; s['n'] += 1; g = cl(s)['gr'] if s['cls'] else 60
    s['p'][i] = dict(nm='', nd=0, sx=sx, b=b, dna=dna, ma='', pa='', sp='', at='home', dt=-9999, why='', hp=80, gr=g, st=20, sk={x: 0 for x in SK}, tr=[], mk=[], sc=[], im=0, wn=0, jb='', ed=0, nx=-1, pg=-1, w=3200, hist=[], bed=0, ht=0, hg=0, zi=0, hh=[], **k); return i
def pick_name(s, i):
    q = s['p'][i]; l = B['names'][s['so']][q['sx']]; used = {s['p'][p]['nm'] for p in s['p'] if s['p'][p]['at'] != 'dead'}; k = roll(s, len(l), 'nm', i)
    for j in range(len(l)):
        if l[(k + j) % len(l)] not in used: return l[(k + j) % len(l)]
    return l[k]
def adult(s, i, y):
    """補上大人已經會的事、已經走過的路。"""
    q = s['p'][i]; q['nm'] = q['nm'] or pick_name(s, i); q['nd'] = 1; q['wn'] = 1; q['im'] = int(roll(s, 100, 'im', i) < min(80, soc(s)['sick'][0]) and s['era'] not in ('stone', 'now'))
    for j, k in enumerate(SK): q['sk'][k] = clamp(12 + roll(s, 30, 'sk', i, k) + min(y, 40) // 2 + (12 if k == 'food' else 0) - (14 if k == 'lore' and s['cls'] not in ('lord', 'official') else 0), 0, 80)
    q['tr'] = [sorted(B['trait'])[roll(s, 8, 'tr', i)]]; q['hp'] = clamp(92 - max(0, y - 35), 40, 90)
    if inks(s) or s['so'] == 'tribe' and s['era'] == 'clean' and y >= 40: q['mk'] = ['brow', 'chin' if q['sx'] == 'm' else 'cheek']
    if s['era'] == 'song' and q['sx'] == 'f' and s['cls'] in ('lord', 'official', 'merchant'): q['sc'] = ['feet']
    R.tall(s, i)
    return i
POOL = {**V.W['pool'], **B['pool']}
def founder(s, tag): return G.founder(s['seed'], tag, POOL)
def note(s, what, p='', **d): s['log'].append([s['t'], what, p, d])
def hist(s, p, what, **d): s['p'][p]['hist'].append([s['t'], what, d])
def up(s, p, k, d): s['p'][p][k] = clamp(s['p'][p][k] + d, 0, 100)
def learn(s, p, k, d): q = s['p'][p]; q['sk'][k] = clamp(q['sk'][k] + (d + d // 3 if d > 0 and 'curi' in q['tr'] else d), 0, 100)


# ---------- 開始 ----------
def genesis(o):
    need(type(o) is dict and all(type(o.get(k)) is str for k in ('seed', 'so', 'era', 'cls', 'sex')), 'BAD_ARGS'); need(1 <= len(o['seed']) <= 40 and o['so'] in B['soc'] and o['era'] in B['cls'][o['so']] and o['cls'] in B['cls'][o['so']][o['era']] and o['sex'] in ('f', 'm', '') and o.get('die', 1) in (0, 1) and type(o.get('die', 1)) is int, 'BAD_ARGS')
    s = dict(schema=1, seed=o['seed'], so=o['so'], era=o['era'], cls=o['cls'], die=o.get('die', 1), t=0, v=0, who='', n=1, p={}, food=0, goods=0, name=0, want=1, luck=2, aim='', ev=[], en=0, lab={}, wd={}, mr={}, nat={}, dwx=0, over=0, end=0, gen=1, flag={}, seen={}, buf=[], log=[], past=[], sex=o['sex'])
    c = cl(s); s['food'] = c['food']; s['goods'] = c['goods']
    if 'w' in o: s['w'] = F9.begin(o['w'])
    if 'rt' in o: need(type(o['rt']) is int and o['rt'] == 1, 'BAD_ARGS'); s['rt'] = 1  # 家人過世，由你決定怎麼送；舊的存檔沒有這一項，結果不變
    if 'hr' in o: need(type(o['hr']) is int and o['hr'] == 1, 'BAD_ARGS'); s['hr'] = 1  # 一家之主走了，位子和家當給誰；同樣是舊存檔沒有的
    rf = ripe(s, 'f'); ya, yb = ripe(s, 'm') + 3 + roll(s, 10, 'pa'), rf + 1 + roll(s, 8, 'ma'); gp = [founder(s, x) for x in ('gf', 'gm', 'mo')]
    if roll(s, 100, 'gm') < 58: y = min(64, ya + 18 + roll(s, 12, 'gmy')); g = adult(s, person(s, 'f', -4 * y, G.encode(gp[1])), y)
    else: g = ''
    pa = adult(s, person(s, 'm', -4 * ya - roll(s, 4, 'paq'), G.encode(G.child(s['seed'], 'pa', gp[1], gp[0]))), ya); s['p'][pa]['ma'] = g
    ma = adult(s, person(s, 'f', -4 * yb - roll(s, 4, 'maq'), G.encode(gp[2])), yb); s['p'][pa]['sp'], s['p'][ma]['sp'] = ma, pa; t = s['p'][ma]['b'] + rf * 4 + 3 + roll(s, 6, 'b0'); j = 0; ob = B['osb'].get(s['era'], {}).get(s['so'])
    while t < -soc(s)['gap'] + 4:  # 前面的孩子：有的活著，有的沒有等到
        if ob and roll(s, 100, 'omore', j) >= (ob[j] if j < len(ob) else 0): break
        i = f"{s['seed']}|old{j}"; sx = 'fm'[roll(s, 2, 'osx', j)]; k = person(s, sx, t, G.encode(G.child(s['seed'], 'born-' + i, G.decode(s['p'][ma]['dna']), G.decode(s['p'][pa]['dna']))), ); q = s['p'][k]; q['ma'], q['pa'] = ma, pa; dead = 0
        for y in range((-t) // 4 + 1):
            if roll(s, 100000, 'odie', j, y) < hazy(s, y): dead = y * 4 + 1 + roll(s, 3, 'oq', j) if y else 1 + roll(s, 3, 'oq', j); break
        if dead and t + dead < 0: q.update(at='dead', dt=t + dead, why=weighted(s, mix(s, dead // 4), 'owhy', j)); q['nd'] = int(dead > 3); q['nm'] = pick_name(s, k) if q['nd'] else ''
        else: q['nd'] = 1; q['nm'] = pick_name(s, k); q['wn'] = int(-t > soc(s)['wean']); q['sk']['care'] = 5; R.past(s, k)
        t += (soc(s)['gap'] if not dead or dead > 6 else soc(s)['gap'] // 2 + 2) + roll(s, 4, 'ogap', j); j += 1
    s['p'][ma]['nx'] = 99; labour(s, ma, 1); note(s, 'begin', ma); return s
def hazy(s, y): return B['haz'][s['so']][s['era']][min(y, 100)] * cl(s)['haz'][0 if y < 1 else 1 if y < 15 else 2] // 100
def mix(s, y): return B['mix'][s['so']][0 if y < 1 else 1 if y < 5 else 2 if y < 15 else 3 if y < 60 else 4]
def weighted(s, d, *k):
    ks = sorted(d); n = roll(s, max(1, sum(d[x] for x in ks)), *k)
    for x in ks:
        n -= d[x]
        if n < 0: return x
    return ks[-1]


# ---------- 生產 ----------
def tends(s): return clamp(soc(s)['care'] + (8 if s['cls'] in ('lord', 'official', 'chief', 'head') else -6 if s['cls'] in ('bond', 'low', 'hand', 'labor') else 0) + dict(stone=0, iron=0, song=4, clean=14 if s['so'] == 'town' else 6, now=32)[s['era']], 20, 80)
def helper(s, i):
    """這一次誰在場：熟手、家裡有經驗的老人、鄰居，或沒有人。"""
    r = roll(s, 100, 'by', i); a, b, c = (34, 82, 97) if s['cls'] in ('lord', 'official', 'merchant', 'chief', 'head') else (7, 46, 82) if s['cls'] in ('bond', 'low', 'hand', 'labor', 'tenant') else (15, 55, 88); v = tends(s)
    if s['era'] == 'now': a, b, c = (72, 92, 98) if s['so'] == 'forage' else (97, 99, 100)
    return ('skill', min(84, v + 18)) if r < a else ('old', v) if r < b else ('near', 26) if r < c else ('alone', 8)
def labour(s, m, me=0):
    q = s['p'][m]; f = q['sp'] or q.get('co', '') or q.get('last', '') or q.get('ex', ''); i = f"b{s['t']}-{m}"; A = G.decode(q['dna']); F = G.decode(s['p'][f]['dna']) if f else founder(s, i); kid = G.child(s['seed'], 'born-' + i, A, F); le = LAB.get(s['so'], {}).get(s['era'], s['era']); E = L.T['eras'][L.EK.index(le)]; by, care = helper(s, i)
    sx = s['sex'] if me and s['sex'] and s['t'] == 0 else 'm' if roll(s, 1000, 'sx', i) < 512 else 'f'; z = roll(s, 1000, 'pos', i); w = roll(s, 1000, 'wk', i); par = len([x for x in kids(s, m)]); y = yr(s, m); hard = roll(s, 1000, 'tox', i) < (58 if not par else 24) + (22 if y >= 35 else 0); gone = int(s['die'] and roll(s, 1000, 'womb', i) < (3 if s['era'] == 'now' else 14) + max(0, 50 - q['gr']) // 3)
    kit = [k for k in soc(s)['kit'] if k in E['tools']] + L.bag(E, care) + (['boil'] if le == 'clean' and (s['so'] == 'town' or roll(s, 100, 'boil', i) < 45) else []) + (['ergot'] if le == 'clean' and care >= 62 else [])
    x = L.lab_new(s['seed'] + '|lab|' + i, G.express(kid), G.express(A), sx, 22 + w % 4 if w < 45 else 25 if w < 90 else 26 + w % 3, clamp(30 + q['gr'] * 9 // 10, 30, 110), 'ok' if z < 846 else 'back' if z < 956 else 'breech' if z < 992 else 'trans', min(par, 2), clamp(q['hp'] - 30, 20, 80), q['st'] * 10, y, care, int(by != 'alone'), G.express(A)['M04'], L.EK.index(le), kit, s['die'], int(hard), gone)
    if gone: x['desc'] = x['stuck'] = x['cord'] = 0
    s['lab'] = dict(x=x, m=m, f=f, i=i, me=me, by=by, dna=G.encode(kid)); q['pg'] = -1
def lab_step(s, k):
    x = s['lab']['x']
    for op, n in L.lab_act(x, k):
        if op == 'grain': s['food'] = max(0, s['food'] - 4)
        elif op == 'load': up(s, s['lab']['m'], 'st', -3)
        elif op == 'med': s['goods'] = max(0, s['goods'] - 1)
    if x['st'] == 'name': settle(s)
def settle(s):
    z = s['lab']; x = z['x']; m = z['m']; q = s['p'][m]; i = person(s, x['sex'], s['t'], z['dna']); c = s['p'][i]; c.update(ma=m, pa=z['f'], w=x['w'], gr=clamp(cl(s)['gr'] + (x['w'] - 3200) // 60, 20, 90), hp=clamp(40 + x['c5'] * 5, 10, 90) if not x['dead'] else 0, st=0, ht=x['len']); s['lab'] = {}; E = L.T['eras'][x['era']]
    rec = dict(w=x['w'], len=x['len'], h=(x['h0'] + x['hrs']) % 24, hrs=x['hrs'], c1=x['c1'], c5=x['c5'], pos=x['pos0'], cut=x['cut'], mom=x['mom'], g=x['g']); hist(s, i, 'born', **rec); hist(s, m, 'bore', x=i)
    if z['f'] in s['p']: hist(s, z['f'], 'father', x=i)
    if x['dead']: c.update(at='dead', dt=s['t'], why=x['why'] or 'still'); note(s, 'stillborn', i, by=m); grieve(s, i)
    else: c['tet'] = x['tet']; note(s, 'born', i, by=m); W.bore(s, m, i)
    if z['me']: s['who'] = i; s['aim'] = ''; s['flag'] = {k: v for k, v in s['flag'].items() if k in ('debt',)}
    q['nx'] = s['t'] + (soc(s)['gap'] - 5 if not x['dead'] else 2)
    if x['mom'] == 'dead': kill(s, m, x['mwhy'])
    else:
        if x['mom'] == 'crit': up(s, m, 'hp', -38)
        elif x['mom'] == 'weak': up(s, m, 'hp', -16)
        if roll(s, 1000, 'fev', i) < x['fever']:
            if s['die'] and roll(s, 100, 'fev2', i) < E['fever']: kill(s, m, 'fever')
            else: up(s, m, 'hp', -18); note(s, 'fever', m)
    if z['me'] and x['dead']: s['over'] = 1; close(s)


# ---------- 過世 ----------
def grieve(s, p):
    a = s['p'][p]; N = {}
    for q in (a['ma'], a['pa']): N[q] = 22
    for q in kids(s, p): N[q] = 20
    for q in sibs(s, p): N[q] = 10
    N[a['sp']] = 26; soft = 60 if qa(s, p) < 4 else 100
    for q in sorted(N):
        if q in s['p'] and s['p'][q]['at'] != 'dead': up(s, q, 'st', N[q] * soft // 100 * (55 if 'merry' in s['p'][q]['tr'] else 100) // 100)
def kill(s, p, why):
    a = s['p'][p]
    if a['at'] == 'dead': return
    near = a['at'] == 'home'; s['ev'] = [e for e in s['ev'] if e['x'] != p]; a.update(at='dead', dt=s['t'], why=why, hp=0); a['pg'] = -1; hist(s, p, 'dead', why=why)
    if 'rt' in s and near and yr(s, p) >= 8: a['lay'] = 1  # 還沒有送。不滿八歲的，走原本那一件
    if a['sp'] and a['sp'] in s['p']: q = s['p'][a['sp']]; q['sp'] = ''; q['last'] = p; hist(s, a['sp'], 'lost', x=p)
    W.died(s, p); grieve(s, p); note(s, 'dead', p, why=why, y=yr(s, p), far=int(not near))
    if p == s['who']: s['over'] = 1; close(s)
def close(s):
    W.unpawn(s, 0)
    p = s['who']; a = s['p'][p]; k = kids(s, p); s['past'].append(dict(p=p, q=qa(s, p), why=a['why'], so=s['so'], era=s['era'], cls=s['cls'], gen=s['gen'], kids=len(k), left=sum(1 for q in k if s['p'][q]['at'] != 'dead'), mk=list(a['mk']), name=s['name'], **({'c': s['w']['c'], 'y': F9.year(s)} if 'w' in s else {}))); F9.leave(s); s['ev'] = []
@functools.lru_cache(maxsize=None)
def v08(dna): return G.express(G.decode(dna))['V08']
def causes(s, p, seas):
    """這一季每一種原因的分量（百萬分比）。"""
    a = s['p'][p]; q = qa(s, p); y = q // 4; W = mix(s, y); v = 118 - v08(a['dna']) * 36 // 256; S = B['season'][seas]; nf = clamp(165 - a['gr'], 70, 165); out = {}
    H = hazy(s, y) * ([46, 20, 18, 16][q] if q < 4 else 25); allm = 100
    if a['at'] == 'home' and y < 10:
        if a['ma'] and not alive(s, a['ma']): allm = allm * (165 if y < 3 else 118) // 100
        if a['pa'] and not alive(s, a['pa']): allm = allm * 108 // 100
    if a['hp'] < 40: allm = allm * (170 if a['hp'] < 20 else 135) // 100
    if y >= 15 and a['st'] > 80: allm = allm * 110 // 100
    for c in sorted(W):
        m = 100
        if c == 'gut': m = S[1] * (72 if not a['wn'] and y < 4 else 100) // 100 * v // 100
        elif c == 'lung': m = S[2] * v // 100
        elif c == 'heat': m = v
        elif c == 'hun': m = 700 if a['gr'] < 30 else 300 if a['gr'] < 42 else 130 if a['gr'] < 52 else 60
        elif c == 'acc': m = (115 if a['sx'] == 'm' else 85) * (125 if 'bold' in a['tr'] else 78 if 'wary' in a['tr'] else 100) // 100
        elif c == 'vio': m = 100 if y < 15 else 160 if a['sx'] == 'm' else 40
        elif c == 'small': m = 260 if a['w'] < 2500 else 130 if a['w'] < 3000 else 70
        if c not in ('acc', 'vio', 'hun', 'small', 'old'): m = m * nf // 100
        if c not in ('small', 'old'): m = m * allm // 100
        for z in s['buf']:
            if z[0] == p and z[1] == c and z[3] > s['t']: m = m * z[2] // 100
        out[c] = H * W[c] * min(m, 1200) // 100000
    return out
def hazards(s):
    seas = s['t'] % 4
    for p in home(s):
        a = s['p'][p]
        if a['at'] != 'home' or not s['die'] and qa(s, p) < 4: continue
        if a.pop('tet', 0) and s['die']: kill(s, p, 'tet'); continue
        c = causes(s, p, seas); t = min(8000000, sum(c.values()))
        if roll(s, 10000000, 'die', p, s['t']) < t: kill(s, p, weighted(s, c, 'why', p, s['t']))


# ---------- 一家人吃什麼 ----------
def eats(y): return 6 if y < 1 else 14 if y < 4 else 20 if y < 10 else 26 if y < 14 else 30
def works(s, p):
    a = s['p'][p]; y = yr(s, p); c = 0 if y < 4 else min(100, R.hours(s, p)[0] * 10) * (25, 45, 65, 90)[R.band(y)] // 100 if y < 18 else 100 if y < 56 else 60 if y < 66 else 25
    if not c: return 0
    c = c * (60 + a['hp'] * 4 // 10) // 100 * (85 + a['sk']['food'] // 3) // 100
    for z, m in (('feet', 75), ('limp', 82), ('hand', 88)):
        if z in a['sc']: c = c * m // 100
    b = next((q for q in home(s) if s['p'][q]['ma'] == p and qa(s, q) < 4), '')
    if b: c = c * (dict(carry=70, share=86, field=95).get(s['aim'], 80) if b == s['who'] else 80) // 100
    if a['pg'] >= 0 and a['pg'] - s['t'] <= 1: c = c * 70 // 100
    if a['sx'] == 'm' and a['sp'] and s['mr'].get(a['sp'], {}).get('sv', 0) > 0: c = c * 62 // 100  # 還在替女方家做工
    if s['flag'].get('pawn') and p == s['who'] and a['sx'] == 'f': c = 0  # 人在別人家
    if p == s['who'] and stage(s, p) != 'child' and y >= 7: c = c * dict(work=126, food=120, craft=80, lore=70, care=80, play=50, talk=82, fight=85, home=88, rest=60, tell=80, light=100).get(s['aim'], 100) // 100
    return c
def economy(s):
    c = cl(s); H = home(s); n = sum(eats(yr(s, p)) for p in H); f = LUCK[s['luck']]
    if s['so'] in ('forage', 'tribe'): f = (f * 2 + 100) // 3 if f < 100 else f  # 分著吃，壞年頭沒那麼壞
    s['food'] += sum(works(s, p) for p in H) * c['yield'] * f // 10000 - n
    if s['food'] < 0:
        pr = 60 if s['luck'] else 26
        while s['food'] < 0 and s['goods'] > 0: s['goods'] -= 1; s['food'] += pr
    if s['food'] < 0:
        r = -s['food'] * 100 // max(1, n); s['food'] = 0
        for p in H: up(s, p, 'gr', -(r * (18 if yr(s, p) < 10 or yr(s, p) >= 60 else 13) // 100 + 1))
        if not s['flag'].get('hungry'): s['flag']['hungry'] = 1; note(s, 'hungry')
    else:
        for p in H: g = s['p'][p]['gr']; up(s, p, 'gr', clamp(c['gr'] - g, -3, 4))
    cap = soc(s)['cap'] * (2 if s['cls'] == 'lord' else 1) * n
    if s['food'] > cap: s['goods'] += (s['food'] - cap) // 90; s['food'] = cap
def newyear(s):
    F9.turn(s); c = cl(s); L4 = list(soc(s)['luck']); hungry = s['flag'].pop('hungry', 0)
    if hungry and s['who'] and s['so'] in ('farm', 'town', 'herd') and not s['flag'].get('debt') and roll(s, 100, 'debt', s['t']) < (25 if s['era'] == 'now' else 62): s['flag']['debt'] = 1; s['food'] += 60; note(s, 'debt')  # 沒有東西吃，只好去借
    if s['era'] == 'clean': L4[0] = L4[0] // 2; L4[2] += soc(s)['luck'][0] - L4[0]
    if s['era'] == 'now': L4[0] = L4[0] // 3; L4[2] += soc(s)['luck'][0] - L4[0]
    z = roll(s, 100, 'luck', s['t']); s['luck'] = F9.luck(s, next(i for i in range(4) if z < sum(L4[:i + 1]))); hands = sum(1 for p in home(s) if yr(s, p) >= 15)
    s['goods'] += c['cash'] * hands // 2 + (1 if c['cash'] * hands % 2 and roll(s, 2, 'cash', s['t']) else 0); s['goods'] -= max(0, s['goods'] - c['goods'] * 2 - 12) // 5
    if s['luck'] < 2: note(s, 'bad' if s['luck'] else 'famine')
    for p in order(s):
        a = s['p'][p]; y = yr(s, p)
        if a['at'] == 'away' and s['die'] and roll(s, 100000, 'far', p, s['t']) < hazy(s, y) * 85 // 100: kill(s, p, weighted(s, {k: v for k, v in mix(s, y).items() if k != 'small'}, 'fwhy', p, s['t']))
        if a['at'] != 'home': continue
        up(s, p, 'hp', clamp(90 - max(0, y - 45) - a['hp'], -4, 7)); up(s, p, 'st', clamp(25 - a['st'], -(12 if 'merry' in a['tr'] else 5 if 'quiet' in a['tr'] else 8), 3))
        if 5 < y < 31: learn(s, p, 'food', 1)
        if p != s['who'] and 6 < y < 18: learn(s, p, SK[roll(s, 6, 'lr', p, s['t'])], 3)
        if p != s['who'] and inks(s) and s['p'][p]['pa']:
            if y == 6 and 'brow' not in a['mk']: a['mk'].append('brow')
            if y == 17: a['mk'].append('chin' if a['sx'] == 'm' else 'cheek')
        if p != s['who'] and not a['nd'] and qa(s, p) >= 1: a['nd'] = 1; a['nm'] = pick_name(s, p)
        if p != s['who'] and qa(s, p) >= soc(s)['wean']: a['wn'] = 1
    s['buf'] = [z for z in s['buf'] if z[3] > s['t']]; R.year(s); W.year(s); leave(s)
    if s['era'] not in ('stone', 'now') and s['who'] and not s['over'] and roll(s, 1000, 'pox', s['t']) < soc(s)['sick'][0] * (30 if s['era'] == 'clean' else 100) // 100 and any(not s['p'][p]['im'] for p in home(s)): s['flag']['pox'] = 1


# ---------- 成家、離家、生孩子 ----------
def leave(s):
    w = s['who']
    if not w: return
    for p in home(s):
        a = s['p'][p]; y = yr(s, p)
        r = ripe(s, a['sx'])
        if p == w or a['sp'] or y < r or y > r + 22 or not (p in kids(s, w) or p in sibs(s, w)) or p in kids(s, w) and y <= r + 16 and yr(s, w) < 75 or roll(s, 100, 'go', p, s['t']) >= 32: continue
        stay = p in kids(s, w) and yr(s, w) >= 40 and not any(s['p'][q]['sp'] for q in kids(s, w) if here(s, q)) and (soc(s)['ways'] != 'pa' or a['sx'] == 'm')
        if stay: q = mate(s, a['sx'], y, f'in{s["t"]}'); i = bring(s, q); W.link(s, p, i, way=W.way_of(s, p)); note(s, 'joined', p, x=i); hist(s, p, 'wed', x=i)
        else: a['at'] = 'away'; note(s, 'wedout', p); hist(s, p, 'wedout')
def mate(s, sx, y, tag, skip=()):
    """可能成家的人。"""
    o = 'm' if sx == 'f' else 'f'; k = (s['so'], s['era']); cs = list(B['cls'][k[0]][k[1]]); i = cs.index(s['cls']); j = clamp(i + [0, 0, 0, 0, 1, -1][roll(s, 6, 'mc', tag)], 0, len(cs) - 1)
    if cs[j] == 'bond' and s['cls'] != 'bond' or s['cls'] == 'bond': j = i
    used = {s['p'][p]['nm'] for p in s['p']} | set(skip); ls = [n for n in B['names'][s['so']][o] if n not in used] or B['names'][s['so']][o]; sk = SK[roll(s, 6, 'ms', tag)]; yy = clamp(y + (roll(s, 7, 'my', tag) - (1 if sx == 'f' else 5)), 18, 60); return dict(sx=o, y=yy, nm=ls[roll(s, len(ls), 'mn', tag)], dna=G.encode(founder(s, 'mate-' + tag)), sk=sk, v=34 + roll(s, 36, 'mv', tag), tr=sorted(B['trait'])[roll(s, 8, 'mt', tag)], cls=cs[j], old=roll(s, 3, 'mo', tag))
def bring(s, q):
    i = person(s, q['sx'], s['t'] - 4 * q['y'], q['dna']); a = s['p'][i]; a['nm'] = q['nm']; adult(s, i, q['y']); a['sk'][q['sk']] = max(a['sk'][q['sk']], q['v']); a['tr'] = [q['tr']]; a['nx'] = s['t'] + 1; return i
def fertile(s, p): a = s['p'][p]; h = a['sp'] or a.get('co', ''); return a['at'] == 'home' and a['sx'] == 'f' and 18 <= yr(s, p) < 45 and bool(h) and here(s, h) and not s['flag'].get('pawn')
def births(s, me=''):
    for p in home(s):
        a = s['p'][p]
        if a['at'] != 'home' or a['sx'] != 'f' or s['lab']: continue
        if a['pg'] >= 0 and a['pg'] <= s['t']:
            labour(s, p, int(p == me))
            if me == p or s['who'] in (p, a['sp'] or a.get('co', '') or a.get('last', '')) and s['who'] and not s['over']: return
            while s['lab']: lab_step(s, L.lab_auto(s['lab']['x']))
            continue
        if a['pg'] >= 0 or not fertile(s, p) or s['t'] < a['nx']: continue
        y = yr(s, p); c = 26 if y < 30 else 22 if y < 35 else 14 if y < 40 else 5; mine = s['who'] in (p, a['sp'], a.get('co', '')); c = c * (45 if mine and not s['want'] else 100) // 100 * (40 if a['gr'] < 35 else 100) // 100; bg = B['big'].get(s['era'], {}).get(s['so'])
        if bg: c = c * bg[min(len(kids(s, p)), len(bg) - 1)] // 100
        if roll(s, 100, 'con', p, s['t']) < c: a['pg'] = s['t'] + 3; note(s, 'pregnant', p) if mine else None


# ---------- 這一年的心思 ----------
def stage(s, p): y = yr(s, p); return 'baby' if y < 3 else 'small' if y < 7 else 'child' if y < grown(s) else 'grown' if y < 60 else 'old'
def aim0(s):
    w = s['who']; k = stage(s, w); return dict(baby='carry' if s['so'] == 'forage' else 'share', small='play', child='lore' if s['flag'].get('school') or s['era'] == 'now' else ('craft' if s['so'] in ('tribe', 'town') or yr(s, w) % 3 == 0 else 'care') if s['p'][w]['sx'] == 'f' and s['so'] != 'forage' else 'craft' if s['so'] == 'town' else 'food', grown='rest' if s['p'][w]['st'] >= 72 or s['p'][w]['hp'] < 40 else 'work', old='light')[k]
def buf(s, p, c, pct, n): s['buf'].append([p, c, pct, s['t'] + n])
def aims(s, n):
    w = s['who']; a = s['p'][w]; k = s['aim']; st = stage(s, w); H = home(s); mk = [p for p in H if p in kids(s, w) and yr(s, p) < 15]
    if st == 'baby': buf(s, w, 'acc', dict(carry=60, share=85, field=140)[k], n + 1); buf(s, w, 'lung', dict(carry=95, share=112, field=105)[k], n + 1); return
    if n < 4: return
    if st == 'small':
        if k == 'play': learn(s, w, SK[roll(s, 6, 'pl', s['t'])], 4); up(s, w, 'st', -4); buf(s, w, 'acc', 118, 5)
        elif k == 'near': learn(s, w, 'lore', 4); buf(s, w, 'acc', 75, 5)
        else: learn(s, w, 'care', 5)
    elif st == 'child':
        if k == 'play': up(s, w, 'st', -12); learn(s, w, 'talk', 3); buf(s, w, 'acc', 115, 5)
        else: learn(s, w, k, 6)
    elif st == 'grown':
        if k == 'work': up(s, w, 'st', 4); up(s, w, 'hp', -3)
        elif k == 'craft': learn(s, w, 'craft', 3); s['goods'] += 1 + (a['sk']['craft'] >= 50) + (a['sk']['craft'] >= 75)
        elif k == 'lore': learn(s, w, 'lore', 3)
        elif k == 'talk': learn(s, w, 'talk', 3); s['name'] = clamp(s['name'] + 1, -50, 100); s['goods'] += int(s['so'] == 'town')
        elif k == 'fight': learn(s, w, 'fight', 3); [buf(s, p, 'vio', 80, 5) for p in H]
        elif k == 'home':
            for p in H: up(s, p, 'st', -5)
            for p in mk: up(s, p, 'gr', 2); buf(s, p, 'acc', 80, 5)
        elif k == 'rest': up(s, w, 'hp', 10); up(s, w, 'st', -14)
    elif k == 'tell':
        up(s, w, 'st', -6); b = max(SK, key=lambda x: (a['sk'][x], x))
        for p in H:
            if 5 <= yr(s, p) < 18: learn(s, p, b, 3)
    elif k == 'rest': up(s, w, 'hp', 6); up(s, w, 'st', -6)


# ---------- 時間往前 ----------
def tick(s, me=''):
    s['t'] += 1
    if s['t'] % 4 == 0: newyear(s)
    if s['over'] and not me: return
    economy(s); hazards(s)
    if s['over'] and not me: return
    F9.due(s)
    if s['over'] and not me: return
    births(s, me)
def span(s): q = qa(s, s['who']); return 1 if q < 4 else 4 - q % 4
def go(s):
    w = s['who']; n = span(s); st = stage(s, w); pick = s['aim'] if s['aim'] in B['aims'][st] else ''; s['aim'] = pick or aim0(s); aims(s, n)
    for _ in range(n):
        tick(s)
        if s['over'] or s['lab']: break
    s['aim'] = pick if not s['over'] and stage(s, w) == st else ''  # 換了年紀，重新想
    if not s['over'] and not s['lab']: gen(s)
def bind(s, x, tag):
    """這件事說的是誰。"""
    if not x: return ''
    w = s['who']; k = x[0]; lo = x[1] if len(x) > 1 else 0; hi = x[2] if len(x) > 2 else 99; D = lambda p: s['p'][p]['at'] == 'dead' and s['t'] - s['p'][p]['dt'] <= lo and s['p'][p]['dt'] >= s['p'][w]['b']
    l = dict(sib=lambda: [p for p in sibs(s, w) if here(s, p) and lo <= yr(s, p) <= hi and (tag != 'sibs' or s['p'][p]['b'] > s['p'][w]['b'])], kid=lambda: [p for p in kids(s, w) if here(s, p) and lo <= yr(s, p) <= hi], kidany=lambda: [p for p in home(s) if p != w and (p in kids(s, w) or p in sibs(s, w)) and lo <= yr(s, p) <= hi],
             kidun=lambda: [p for p in kids(s, w) if here(s, p) and max(lo, ripe(s, s['p'][p]['sx'])) <= yr(s, p) <= hi and not s['p'][p]['sp']][:1],
             dead=lambda: [p for p in sibs(s, w) if D(p)], deadkid=lambda: [p for p in kids(s, w) if D(p)], deadsp=lambda: [p for p in [s['p'][w].get('last', '')] if p and not s['p'][w]['sp'] and D(p)], elder=lambda: [p for p in home(s) if p != w and yr(s, p) >= 58 and p != s['p'][w]['sp']], lay=lambda: [p for p in order(s) if p != w and s['p'][p].get('lay') and D(p)],
             est=lambda: [p for p, q in ((s['p'][w]['pa'], s['p'][w]['ma']), (s['p'][w]['ma'], s['p'][w]['pa'])) if p and D(p) and not s['p'][p].get('lay') and not (q and alive(s, q))][:1])[k]()
    l = [p for p in l if f'{tag}.{p}' not in s['seen']] if k in ('dead', 'deadkid', 'deadsp', 'lay', 'est') or tag == 'newsib' else l
    return l[roll(s, len(l), 'x', tag, s['t'])] if l else ''
def cmp(a, op, b): return a >= b if op == '>=' else a <= b if op == '<=' else a < b if op == '<' else a > b if op == '>' else a == b
def test(s, c, x=''):
    w = s['who']; a = s['p'][w]; k = c[0]
    if k in ('goods', 'food', 'name'): return cmp(s[k], c[1], c[2])
    if k == 'luck': return cmp(LUCK[s['luck']], c[1], c[2])
    if k in ('st', 'ed', 'hp'): return cmp(a[k], c[1], c[2])
    if k == 'sk': return cmp(max(a['sk']['food'], a['sk']['fight']) if c[1] == 'fof' else a['sk'][c[1]], c[2], c[3])
    if k == 'flag': return cmp(s['flag'].get(c[1], 0), c[2], c[3])
    if k in ('alive', 'gone'): q = a[c[1]]; return bool(q) and alive(s, q) == (k == 'alive')
    if k == 'mk': return bool(a['mk'])
    if k == 'wed': return int(bool(a['sp'])) == c[1]
    if k == 'x': return bool(x)
    if k == 'xage': return bool(x) and cmp(yr(s, x), c[1], c[2])
    if k == 'so': return s['so'] in c[1:]
    if k == 'era': return s['era'] in c[1:]
    if k == 'cls': return s['cls'] in c[1:]
    if k == 'grown': return yr(s, w) >= grown(s)
    if k == 'zi': return cmp(a['zi'], c[1], c[2])
    if k == 'elder': return any(yr(s, p) >= 40 and p not in (a['pa'], a['ma']) for p in home(s))
    if k == 'family': return any(p != w for p in home(s))
    if k == 'sibs': return cmp(len(shares(s)), c[1], c[2])
    if k in ('bury', 'bury0'): return (s['goods'] >= rites(s)[0] and s['food'] >= rites(s)[1]) == (k == 'bury')
    return W.test(s, c)
def fits(s, e):
    w = s['who']; a = s['p'][w]
    return ('rt' not in e or 'rt' in s) and ('hr' not in e or 'hr' in s) and all(k not in e or v in e[k] for k, v in (('so', s['so']), ('era', s['era']), ('cls', s['cls']))) and ('sex' not in e or e['sex'] == a['sx']) and (e['k'] != 'nurse' or a['ma'] and alive(s, a['ma']))
def gen(s):
    w = s['who']; a = s['p'][w]; q = qa(s, w); y = q // 4; new = []
    def add(k, x='', **d): s['en'] += 1; new.append(k); s['ev'].append(dict(i=s['en'], k=k, x=x, **d)); s['seen'][f'{w}.{k}'] = s['t']; s['seen'][f'{k}.{x}'] = s['t'] if x else 0
    if s['flag'].pop('pox', 0): add('pox')
    for k in ORD:
        e = EV[k]
        if e['kind'] != 'rite' or len(new) >= 2 or not e['at'][0] <= q <= e['at'][1] or f'{w}.{k}' in s['seen'] and not ('rep' in e and s['t'] - s['seen'][f'{w}.{k}'] >= e['rep']) or not fits(s, e): continue
        x = bind(s, e.get('x'), k)
        if 'x' in e and not x or not all(test(s, c, x) for c in e.get('if', [])): continue
        if k.startswith('adult') or k in ('init_f', 'cap_a'):
            if s['flag'].get('grown'): continue
        add(k, x)
    if y >= 18 and not a['sp'] and not s['flag'].get('alone') and y < 48 and not new and roll(s, 100, 'mch', s['t']) < W.sure(s, w): W.start(s, w)
    if y >= 15 and s['so'] == 'tribe' and not s['flag'].get('grown') and y > 22: s['flag']['grown'] = 1
    want = 0 if len(new) >= 2 else int(roll(s, 100, 'cnt', s['t']) < (45 if y < 3 else 82)) + int(y >= 3 and not new and roll(s, 100, 'cnt2', s['t']) < 24)
    if new and want: want = 1 if roll(s, 100, 'cnt3', s['t']) < 45 else 0
    pool = {}; xs = {}
    for k in ORD:
        e = EV[k]
        if e['kind'] != 'event' or not e['age'][0] <= y <= e['age'][1] or not fits(s, e): continue
        l = s['seen'].get(f'{w}.{k}', -999)
        if l > -999 and (e.get('once') or s['t'] - l < e.get('cd', 1) * 4) or 'nt' in e and len(a['tr']) >= e['nt']: continue
        x = bind(s, e.get('x') or e.get('xo'), k)
        if 'x' in e and not x or not all(test(s, c, x) for c in e.get('if', [])): continue
        pool[k] = e['w']; xs[k] = x
    for k in sorted(pool):
        if pool[k] >= 40 and len(new) < 3: add(k, xs[k]); pool[k] = 0
    pool = {k: v for k, v in pool.items() if 0 < v < 40}
    for j in range(want):
        if not pool or len(new) >= 2: break
        k = weighted(s, pool, 'ev', s['t'], j); add(k, xs[k]); del pool[k]


# ---------- 選了以後 ----------
def who_of(s, k, x):
    w = s['who']; a = s['p'][w]; H = home(s)
    if k == 'me': return [w]
    if k == 'sub': return [s['wd']['p']] if s['wd'] else [w]
    if k == 'x': return [x] if x in s['p'] else []
    if k in ('ma', 'pa', 'sp'): return [a[k]] if a[k] and here(s, a[k]) else []
    if k == 'all': return H
    return [p for p in H if p != w and yr(s, p) < 15]
CHAIN = dict(farm=['lord', 'owner', 'tenant', 'bond'], town=['official', 'merchant', 'artisan', 'labor', 'bond'], herd=['chief', 'common', 'hand'], tribe=['head', 'common', 'low'], forage=['common'])
def shift(s, d):
    l = [c for c in CHAIN[s['so']] if c in B['cls'][s['so']][s['era']]]; i = l.index(s['cls']); j = clamp(i + d, 0, len(l) - 1)
    if j != i: s['cls'] = l[j]; note(s, 'fell' if d > 0 else 'rose', s['who'], cls=l[j]); hist(s, s['who'], 'cls', cls=l[j])
def apply(s, l, x, key):
    w = s['who']
    for j, z in enumerate(l):
        op = z[0]
        if op in ('food', 'goods'): s[op] = max(0, s[op] + z[1])
        elif op == 'name': s['name'] = clamp(s['name'] + z[1], -50, 100)
        elif op in ('hp', 'gr', 'st'): [up(s, p, op, z[2]) for p in who_of(s, z[1], x) if alive(s, p)]
        elif op == 'sk': [learn(s, p, z[2], z[3]) for p in who_of(s, z[1], x)]
        elif op == 'nm':
            for p in who_of(s, z[1], x): a = s['p'][p]; a['nd'] = 1; a['nm'] = a['nm'] or pick_name(s, p); hist(s, p, 'named')
        elif op == 'tr':
            for p in who_of(s, z[1], x): a = s['p'][p]; a['tr'] += [z[2]] if z[2] not in a['tr'] and len(a['tr']) < 3 else []
        elif op == 'mk':
            for p in who_of(s, z[1], x):
                a = s['p'][p]; k = ('chin' if a['sx'] == 'm' else 'cheek') if z[2] == 'grown' else z[2]
                if k not in a['mk']: a['mk'].append(k); hist(s, p, 'mark', k=k)
        elif op == 'sc':
            for p in who_of(s, z[1], x):
                if z[2] not in s['p'][p]['sc']: s['p'][p]['sc'].append(z[2]); hist(s, p, 'scar', k=z[2])
        elif op == 'im': [s['p'][p].update(im=1) for p in who_of(s, z[1], x)]
        elif op == 'job': [s['p'][p].update(jb=z[2]) for p in who_of(s, z[1], x)]
        elif op == 'ed': up(s, w, 'ed', z[2])
        elif op == 'zi': [s['p'][p].update(zi=clamp(s['p'][p]['zi'] + z[2], 0, 5200)) for p in who_of(s, z[1], x)]
        elif op == 'wean': [s['p'][p].update(wn=1) for p in who_of(s, z[1], x)]
        elif op == 'nx': [s['p'][p].update(nx=max(s['t'], s['p'][p]['nx'] + z[2])) for p in who_of(s, z[1], x) if s['p'][p]['nx'] >= 0]
        elif op == 'haz': [buf(s, p, z[2], z[3], z[4]) for p in who_of(s, z[1], x)]
        elif op == 'die':
            for p in who_of(s, z[1], x):
                if s['die'] and alive(s, p) and roll(s, 1000, 'evd', key, j, p) < ((z[3] + 4) // 8 if s['era'] == 'now' else z[3]): kill(s, p, z[2])  # 現代有預警、救難和急診
        elif op == 'flag': s['flag'][z[1]] = min(9, s['flag'].get(z[1], 0) + 1) if z[2:] == ['add'] else z[2] if len(z) > 2 else 1
        elif op == 'want': s['want'] = z[1]
        elif op == 'away': [(s['p'][p].update(at='away'), hist(s, p, 'sold')) for p in who_of(s, z[1], x)]
        elif op == 'gone': s['p'][w]['nx'] = s['t'] + z[2] * 4 if s['p'][w]['sx'] == 'f' else -1; [s['p'][p].update(nx=s['t'] + z[2] * 4) for p in [s['p'][w]['sp']] if p]; s['food'] = s['food'] * 6 // 10; hist(s, w, 'away', y=z[2])
        elif op == 'pox': smallpox(s, z[1], key)
        elif op == 'fall': shift(s, 1)
        elif op == 'rise': shift(s, -1)
        elif op == 'official': s['cls'] = 'official' if s['so'] == 'town' else 'lord'; note(s, 'rose', w, cls=s['cls']); hist(s, w, 'cls', cls=s['cls'])
        elif op == 'free':
            if s['cls'] == 'bond': shift(s, -1)
        elif op == 'brandx':
            if s['era'] == 'song' and s['so'] != 'herd' and 'brand' not in s['p'][w]['mk']: s['p'][w]['mk'].append('brand'); hist(s, w, 'mark', k='brand')
        elif op == 'guard':
            if not any(yr(s, p) >= 18 for p in home(s)):
                y = 28 + roll(s, 14, 'gdy', key); g = adult(s, person(s, 'fm'[roll(s, 2, 'gd', key)], s['t'] - 4 * y, G.encode(founder(s, 'guard-' + key))), y); note(s, 'guard', g)
        elif op == 'stepma':
            f = s['p'][w]['pa']
            if f and here(s, f) and not s['p'][f]['sp']: i = bring(s, mate(s, 'm', yr(s, f), 'step-' + key)); s['p'][f]['sp'] = i; s['p'][i]['sp'] = f; note(s, 'stepma', i)
        elif op == 'foster': i = person(s, 'fm'[roll(s, 2, 'fsx', key)], s['t'] - 1, G.encode(founder(s, 'foster-' + key))); s['p'][i].update(ma=w if s['p'][w]['sx'] == 'f' else s['p'][w]['sp'], pa=w if s['p'][w]['sx'] == 'm' else s['p'][w]['sp'], ad=1); note(s, 'foster', i)
        elif op == 'bury': bury(s, z[1], x)
        elif op == 'heir': inherit(s, z[1], key)
        elif F9.op(s, z): pass
        else: W.op(s, z, key, x)
REST = dict(head=4, lord=4, chief=4, official=4, merchant=3, owner=2, artisan=2, common=2, tenant=1, labor=1, low=1, hand=1, bond=0)
def rites(s):
    """照規矩送一個人要多少：[家當, 糧]。照階層，現代和消毒之後多花家當、少花糧"""
    r = REST[s['cls']]; g, f = (1, 2, 5, 12, 24)[r], (3, 8, 16, 28, 44)[r]; return [g + g // 2, f // 2] if s['era'] in ('clean', 'now') else [g, f]
def bury(s, how, x):
    g, f = rites(s); c = dict(full=(g, f), plain=(0, f // 4), kin=(0, f // 3), own=(g // 2, f // 4), debt=(s['goods'], f // 2))[how]; s['goods'] = max(0, s['goods'] - c[0]); s['food'] = max(0, s['food'] - c[1])
    if x in s['p']: s['p'][x].update(lay=0, bur=how); hist(s, x, 'bury', k=how)
def shares(s):
    """家裡還活著、分得到的人，連你自己。只有兒子分得到的時候，女兒不算進去"""
    w = s['who']; sons = s['so'] in ('farm', 'town', 'herd') and s['era'] in ('stone', 'iron', 'song', 'clean'); return [p for p in sorted([w] + [q for q in sibs(s, w) if alive(s, q)], key=lambda p: (s['p'][p]['b'], p)) if not sons or s['p'][p]['sx'] == 'm' or p == w]
def inherit(s, how, key):
    """一家之主走了，家當怎麼分。家當是整個家的：分出去的那幾份就少掉"""
    w = s['who']; L = shares(s); n = len(L); g = s['goods']; r = roll(s, 3, 'will', key)
    s['goods'] = {'split': g - g * (n - 1) // (2 * n), 'one': g if L[0] == w else g * 4 // 10, 'young': g if L[-1] == w else g * 6 // 10, 'will': g * (10, 8, 5)[r] // 10 if n > 1 else g, 'stay': g, 'owner': g // 2, 'share': g * 7 // 10}[how]
    if how == 'stay': s['food'] += 6
    if how == 'one' and L[0] == w: up(s, w, 'st', 8); s['name'] = clamp(s['name'] + 3, -50, 100)
    hist(s, w, 'heir', k=how, a=g, b=s['goods'], n=n)
def smallpox(s, pct, key):
    k = soc(s)['sick'][1]
    for p in home(s):
        a = s['p'][p]; y = yr(s, p)
        if a['im'] or roll(s, 100, 'pxi', key, p) >= pct: continue
        note(s, 'pox', p)
        if s['die'] and roll(s, 100, 'pxd', key, p) < k + (8 if y < 2 else -4 if y < 15 else 2): kill(s, p, 'pox'); continue
        a['im'] = 1; up(s, p, 'hp', -20)
        if roll(s, 100, 'pxs', key, p) < 60 and 'pox' not in a['sc']: a['sc'].append('pox')
def odds(s, o):
    a = s['p'][s['who']]; k = next((z[2] for z in o['e'] + o.get('ok', []) if z[0] == 'sk' and z[1] == 'me'), ''); g = o.get('g', '')
    return clamp(o['p'] + (clamp((a['sk'][k] - 30) // 4, -8, 15) if k and yr(s, s['who']) >= 8 else 0) + (6 if g == 'r' and 'bold' in a['tr'] or g == 's' and 'wary' in a['tr'] else 0) + (3 if 'curi' in a['tr'] else 0), 3, 97)
def opts(s, e):
    """這件事現在能選的。"""
    d = EV[e['k']]; return [o for o in d['opts'] if all(test(s, c, e['x']) for c in o.get('if', [])) and not (o.get('to') and e['h']['to'] < 0)]
def choose(s, i, k):
    e = next((e for e in s['ev'] if e['i'] == i), None); need(e is not None, 'STALE'); o = next((o for o in opts(s, e) if o['k'] == k), None); need(o is not None, 'BAD_ARGS'); s['ev'].remove(e); w = s['who']; r = 1; key = f"{i}.{k}"
    if 'h' in e: s['w']['cur'] = e['h']
    apply(s, o['e'], e['x'], key)
    if 'p' in o and alive(s, w): r = int(roll(s, 100, 'odds', key) < odds(s, o)); apply(s, o['ok'] if r else o['no'], e['x'], key + 'z')
    if 'w' in s: s['w'].pop('cur', None)
    s['log'].append([s['t'], 'did', w, dict(e=e['k'], o=k, r=r, x=e['x'])]); return dict(e=e['k'], o=k, r=r, x=e['x'])
def prefer(s, e, pol):
    l = opts(s, e)
    if e['k'].startswith('tr_') or e['k'] == 'grab': return l[roll(s, len(l), 'pf', e['i'])]['k']
    for o in l:
        if pol == 'c' and any(z[0] == 'conc' for z in o['e']) and roll(s, 100, 'pc', e['i']) < 16: return o['k']
    for g in (pol, 'c', 's'):
        for o in l:
            if o.get('g') == g: return o['k']
    return l[0]['k']


# ---------- 換一個人 ----------
def heirs(s):
    if not s['over']: return []
    w = s['who']; H = home(s); K = kids(s, w); S = sibs(s, w); l = [p for p in K if p in H] + [p for p in S if p in H] + [p for p in H if p not in K and p not in S]
    out = [p for p in l if yr(s, p) < 60] or l; far = [p for p in K + S if s['p'][p]['at'] == 'away']; return out + far + (['next'] if any(fertile(s, p) and yr(s, p) < 42 for p in H) else [])
def follow(s, to):
    need(s['over'] and not s['lab'], 'STALE'); l = heirs(s); need(to in l, 'BAD_ARGS'); old = s['who']; s['ev'] = []; s['aim'] = ''
    if to == 'next':
        need(F9.ready(s, 24), 'NO_FACTS'); m = next(p for p in home(s) if fertile(s, p) and yr(s, p) < 42); s['p'][m]['nx'] = min(s['p'][m]['nx'], s['t'] + 3); s['who'] = ''
        for _ in range(24):
            tick(s, m)
            if s['lab'] or not here(s, m) or not fertile(s, m) and s['p'][m]['pg'] < 0: break
        if not s['lab']:
            s['who'] = old; s['over'] = 1; note(s, 'nonext', m)
            if not heirs(s): s['end'] = 1
            return
        s['over'] = 0; s['gen'] += int(s['p'][m]['ma'] == old or old in (m, s['p'][m]['sp'])); return
    s['gen'] += int(old in (s['p'][to]['ma'], s['p'][to]['pa'])); s['who'] = to; s['nat'] = {}; s['dwx'] = 0; s['over'] = 0; s['flag'] = {k: v for k, v in s['flag'].items() if k == 'debt'}
    if s['p'][to]['at'] == 'away':
        for p in home(s): s['p'][p]['at'] = 'away'
        s['p'][to]['at'] = 'home'; s['food'] = cl(s)['food'] * 7 // 10; s['goods'] = cl(s)['goods'] // 2
    if yr(s, to) >= grown(s): s['flag']['grown'] = 1
    W.ensure(s, to); note(s, 'follow', to)


# ---------- 對外 ----------
def risk(s, p):
    """這個人接下來一年過世的機會（千分比）與最主要的原因。"""
    c = {}; q = qa(s, p)
    for j in range(1 if q < 4 else 4):
        for k, v in causes(s, p, (s['t'] + 1 + j) % 4).items(): c[k] = c.get(k, 0) + v
    return dict(m=min(999, sum(c.values()) // 10000), top=sorted((k for k in c if c[k]), key=lambda k: (-c[k], k))[:3])
def view(s):
    w = s['who']; H = home(s); n = sum(eats(yr(s, p)) for p in H) if H else 1; ok = bool(w) and not s['over'] and not s['lab']
    return dict(t=s['t'], who=w, q=qa(s, w) if w else -1, stage=stage(s, w) if w else '', self=int(bool(w) and yr(s, w) >= grown(s)), months=s['food'] * 3 // max(1, n), home=H, risk=risk(s, w) if ok else {}, heirs=heirs(s), aim=(s['aim'] if s['aim'] in B['aims'][stage(s, w)] else aim0(s)) if ok else '', aims=list(B['aims'][stage(s, w)]) if ok else [],
                ev=[dict(i=e['i'], k=e['k'], x=e['x'], o=[[o['k'], odds(s, o) if 'p' in o else -1] for o in opts(s, e)]) for e in s['ev']], lab=L.lab_opts(s['lab']['x']) if s['lab'] else [], wd=W.view(s) if s['wd'] else {}, seek=int(ok and not s['wd'] and may(s)))
def may(s): w = s['who']; a = s['p'][w]; return 18 <= yr(s, w) < 60 and not a['sp'] and s['seen'].get(f'{w}.wd', -1) != s['t']
def do(s, op, a):
    need(not s['end'], 'OVER'); a = a or {}
    if op == 'world': return F9.feed(s, a)
    if op == 'lab': need(bool(s['lab']) and type(a.get('k')) is str and a['k'] in L.lab_opts(s['lab']['x']), 'BAD_ARGS'); lab_step(s, a['k']); return {}
    if op == 'labauto':
        need(bool(s['lab']), 'STALE')
        while s['lab']: lab_step(s, L.lab_auto(s['lab']['x']))
        return {}
    need(not s['lab'], 'LAB')
    if op == 'wed': need(bool(s['wd']) and type(a.get('k')) is str, 'BAD_ARGS'); return W.choose(s, a['k'])
    if op == 'wedauto': need(bool(s['wd']), 'STALE'); need(a.get('by', 'c') in ('c', 's', 'r') and type(a.get('by', 'c')) is str, 'BAD_ARGS'); W.auto(s, a.get('by', 'c')); return {}
    need(not s['wd'], 'WED')
    if op == 'seek': need(not s['over'], 'GONE'); need(may(s), 'BAD_ARGS'); W.start(s, s['who']); return {}
    if op == 'follow': need(type(a.get('to')) is str, 'BAD_ARGS'); follow(s, a['to']); return {}
    need(not s['over'], 'GONE')
    if op == 'choose': need(type(a.get('i')) is int and type(a.get('k')) is str, 'BAD_ARGS'); return choose(s, a['i'], a['k'])
    if op == 'aim': need(type(a.get('k')) is str and a['k'] in B['aims'][stage(s, s['who'])], 'BAD_ARGS'); s['aim'] = a['k']; return {}
    if op == 'name': q = s['p'][s['who']]; need(L.name_ok(a.get('nm')) and q['nd'], 'BAD_ARGS'); q['nm'] = a['nm']; return {}
    if op == 'pass':
        need(a.get('by', '') in ('', 'c', 's', 'r') and type(a.get('by', '')) is str, 'BAD_ARGS'); need(not s['ev'] or a.get('by'), 'WAIT'); n = len(s['ev'])
        while s['ev'] and not s['over']:
            choose(s, s['ev'][0]['i'], prefer(s, s['ev'][0], a['by']))
            if s['wd']: W.auto(s, a['by'])
        if not s['over'] and not F9.ready(s, span(s)): need(n > 0, 'NO_FACTS'); return dict(wait=1)  # 剛搬到別的縣，先等那裡的事實
        if not s['over']: go(s)
        return {}
    raise V.Rejected('BAD_OP')
def check(s):
    assert s['food'] >= 0 and s['goods'] >= 0 and -50 <= s['name'] <= 100
    for p, a in s['p'].items(): assert all(0 <= a[k] <= 100 for k in ('hp', 'gr', 'st')) and (a['at'] == 'dead') == (a['dt'] != -9999 and bool(a['why'])), p; assert not (a['sp'] or a.get('co')) or yr(s, p) >= 18, p
class Life:
    def __init__(self, o, cmds=()):
        self.o = dict(o) if type(o) is dict else {}; self.s = genesis(self.o); self.cmds = []
        for c in cmds: self.send(*c)
    def send(self, op, a=None):
        s = copy.deepcopy(self.s); r = do(s, op, a); s['v'] += 1; check(s); self.s = s; self.cmds.append([op, a or {}]); return r
    def save(self): return dict(schema=1, o=dict(self.o), cmds=copy.deepcopy(self.cmds), digest=V.digest(self.s))
    @staticmethod
    def load(d): g = Life(d['o'], d['cmds']); need(V.digest(g.s) == d['digest'], 'SAVE_MISMATCH'); return g
def auto(o, by='c', cap=400):
    """照慣例過完第一個孩子的一生。回傳狀態（直接改同一份，給統計用）。"""
    s = genesis(o)
    for _ in range(cap):
        if s['lab']: do(s, 'labauto', {})
        elif s['wd']: do(s, 'wedauto', dict(by=by))
        elif s['over']: break
        else: do(s, 'pass', dict(by=by))
    return s
from src import wed_candidate as W, grow_candidate as R, fate_candidate as F9
EV.update({c['k']: c for c in F9.C['list']}); B['cause'].update(F9.C['cause']); F9.bind(__import__('sys').modules[__name__])

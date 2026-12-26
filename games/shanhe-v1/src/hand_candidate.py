"""親手：走進一塊地以後，直接操縱自己的身體和手臂。

一秒分成二十拍。每一拍的輸入是六個數：往哪個方向走、多快、臉朝哪裡、抬頭低頭、按住了哪些鍵。規則照輸入算出身體在哪裡、手舉到哪裡、打到什麼。
畫面自己也跑同一套規則，所以手一動就看得到；每滿一秒把這一秒的輸入交出去，正式算一次，兩邊一定相同。存檔記的是輸入，不是結果。
手臂有四個方向：左、右、上、前。按住是舉起來，放開才揮出去；舉得越滿越有力。擋也要擋對方向，拿盾牌的時候哪邊都擋得住。
走路、舉手、對打、射箭、搬東西、照著方向做活，全部走這一份。大事的帳仍然在 tile_candidate：你打倒一個人，那一隊就少一個人。
規則不知道房子和樹在哪裡，那是畫面擺的；畫面會先把輸入的方向改成沿著牆走，再交進來。
角度一圈 4096，0 朝南（y 變大），1024 朝東。全部是整數。web/hand_core.js 逐函式對應。
"""
import json
from src import valley_candidate as V
need, clamp, roll = V.need, V.clamp, V.roll
H = json.loads((V.BASE.parent / 'hand' / 'hand.json').read_text('utf-8'))
T = None  # tile_candidate，載入後由它填進來
BEATS, W = 20, H['tool']
DASH, JUMP, ATK, GRD, USE = 1, 2, 4, 8, 64  # 16、32 是手臂的方向，128 以上是換手上的東西
WET = 1150


# ---------- 角度 ----------
def si(a):
    a &= 4095; q, r = a >> 10, (a & 1023) >> 2; v = H['sin'][r] if q % 2 == 0 else H['sin'][256 - r]; return v if q < 2 else -v
def co(a): return si(a + 1024)
def ang(dx, dy):
    """這個方向是幾度。"""
    a, b = abs(dx), abs(dy)
    if not a and not b: return 0
    t = H['atn'][a * 256 // b] if a <= b else 1024 - H['atn'][b * 256 // a]
    if dy < 0: t = 2048 - t
    return (4096 - t if dx < 0 else t) & 4095
def turn(a, b): return ((b - a + 2048) & 4095) - 2048
def faces(ya, dx, dy, d, lim): return dx * si(ya) + dy * co(ya) >= d * lim * 10  # lim 是夾角餘弦的千分之幾


# ---------- 開始、結束 ----------
def ev(h, *a):
    h['ev'].append([h['bt'], *a])
    if len(h['ev']) > 40: del h['ev'][0]
def grab(s, x, on):
    """改成自己走，或還給點地面走路。"""
    m = x['me']; need(not x['end'], 'STALE'); h = x.get('h')
    if not on:
        need(bool(h) and h['on'], 'STALE'); off(s, x); return
    need(not (h and h['on']), 'STALE'); need(not (h and h['dn']), 'DOWN'); need(not m['b'], 'IN_BOAT')
    if not h:
        war = x['k'] == 'battle'; bag = x['wk']['bag'][:] if 'wk' in x else ['spear', 'blade', 'bow'] if war else []
        h = x['h'] = dict(on=0, bt=0, vx=0, vy=0, z=0, vz=0, ya=ang(x['cx'] - m['x'], x['cy'] - m['y']), pi=0, st=1000, hp=100, a='', d=0, n=0, pw=0, it=bag[0] if bag else '', nx='', bag=bag, load='', sp=0, sh=100, am=24, fo=[], fi=0, cd=30, ar=[], an=[], ai=0, ev=[], dn=0, km=0, wd=0, ld=9, pb=0, lg=-1, dk=0, dx=0, dy=0, hs={})
    if m['on'] >= 0:
        g = x['gr'][m['on']]
        if g['k'] == 'ship': h.update(dk=1, dx=-4200, dy=-1500)
        elif g.get('me'): h['lg'] = m['on']; m['on'] = -1
        else: m['on'] = -1
    m['tx'], m['ty'] = m['x'], m['y']; h.update(on=1, vx=0, vy=0, a='', n=0, pb=0)
    z = step(x)
    if z and not h['bt']: p = [z['at'][0]] if z['v'] == 'shoot' else z.get('p') or [z.get('a') or z.get('b') or (z.get('at') or [[x['cx'], x['cy']]])[0]]; p = p[0] if type(p[0]) is list else p; h['ya'] = ang(p[0] - m['x'], p[1] - m['y'])  # 有活要做，先面向那裡
    if not h['hs'] and not h['dk'] and horsey(s, x): spot = next(((m['x'] + si(h['ya'] + a) * 7000 // 10000, m['y'] + co(h['ya'] + a) * 7000 // 10000) for a in (3072, 1024, 2500, 1600) if foot(s, x, m['x'], m['y'], m['x'] + si(h['ya'] + a) * 7000 // 10000, m['y'] + co(h['ya'] + a) * 7000 // 10000, 900)), None); h['hs'] = dict(x=spot[0], y=spot[1], ya=h['ya'], v=0, on=0) if spot else {}
    work_start(s, x)
def horsey(s, x): return x['k'] == 'battle' or x['k'] == 'look' and ('wk' not in x or x['wk']['k'] in ('herd', 'trade')) and s.get('era') != 'stone' and T.L(s).place and next((p['so'] for p in T.L(s).place.values() if T.cid(*p['k']) == x['at']), 'farm') not in ('forage', 'tribe')
def off(s, x):
    h, m = x['h'], x['me']; h.update(on=0, vx=0, vy=0, z=0, vz=0, a='', n=0, fo=[], ar=[], load='')
    if h['hs']: h['hs']['on'] = 0; h['hs']['v'] = 0
    if h['lg'] >= 0 and T.up(x['gr'][h['lg']]): m['on'] = h['lg']; x['gr'][h['lg']].update(od='hold', by=0)
    h['lg'] = -1; m['tx'], m['ty'] = m['x'], m['y']; m['st'] = 'idle'
def total(s, x):
    """離開的時候：你打倒幾個、傷得多重。回傳對你自己的影響。"""
    h = x.get('h')
    if not h: return {}
    if h['on']: off(s, x)
    d = dict(st=min(8, h['km']) + (14 if h['dn'] else min(6, h['wd'])) if x['k'] == 'battle' else 0, name=min(8, h['km'] * 2) if x['k'] == 'battle' else 0)
    if h['km']: T.tell(x, 'duel', h['km'])
    return {k: v for k, v in d.items() if v}


# ---------- 站得住嗎 ----------
def bridge(L, X, Y):
    """路過河的地方有橋。"""
    for w in L.road:
        for (ax, ay), (bx, by) in zip(w['p'], w['p'][1:]):
            if X < min(ax, bx) - 2300 or X > max(ax, bx) + 2300 or Y < min(ay, by) - 2300 or Y > max(ay, by) + 2300: continue
            dx, dy = bx - ax, by - ay; q = max(1, dx * dx + dy * dy); t = clamp(((X - ax) * dx + (Y - ay) * dy) * 1000 // q, 0, 1000)
            if T.hyp(ax + dx * t // 1000 - X, ay + dy * t // 1000 - Y) < 2300: return 1
    return 0
def foot(s, x, ox, oy, px, py, deep=WET):
    L, S = T.L(s), s['side']; r, c = T.rc(x['at'])
    if not (0 <= px < S and 0 <= py < S): return 0
    X, Y = c * S + px, r * S + py
    if L.depth(X, Y) > deep: return bridge(L, X, Y)
    return int(abs(L.height(X, Y) - L.height(c * S + ox, r * S + oy)) <= T.hyp(px - ox, py - oy) * 13 // 10 + 25 or L.depth(c * S + ox, r * S + oy) > deep)
def slide(s, x, o, vx, vy, deep=WET):
    """往這邊走一拍。前面過不去就沿著邊走。回傳剩下的速度。"""
    for a, b in ((vx, vy), (vx, 0), (0, vy)):
        px, py = o['x'] + a // BEATS, o['y'] + b // BEATS
        if (a or b) and foot(s, x, o['x'], o['y'], px, py, deep): o['x'], o['y'] = px, py; return a, b
    return 0, 0


# ---------- 一拍 ----------
def beat(s, x, q):
    h, m = x['h'], x['me']; A, M, ya, pi, b = q; h['bt'] += 1; new = b & ~h['pb']; h['pb'] = b
    if h['dn'] or not h['on']: return
    h['ya'], h['pi'] = ya, pi; w = W[h['it']]; h['cd'] = max(0, h['cd'] - 1)
    if new & USE: use(s, x, h, m)
    if h['dk']: deck(s, x, h, A, M)
    elif h['hs'] and h['hs']['on']: ride(s, x, h, m, A, M, b)
    else: walk(s, x, h, m, A, M, b, new)
    arms(s, x, h, m, w, b); arrows(s, x, h); foes(s, x, h, m); beasts(s, x, h, m); work(s, x, h, m, M)
def walk(s, x, h, m, A, M, b, new):
    r, c = T.rc(x['at']); S, L = s['side'], T.L(s); sp = M * H['run'] // 100; k = 100; dash = b & DASH and M > 60 and h['st'] > 60 and not h['load'] and h['a'] in ('', 'b')
    if dash: sp = H['dash']; h['st'] -= 9
    elif h['st'] < 1000 and h['a'] != 'u': h['st'] = min(1000, h['st'] + (6 if M else 9))
    if h['load']: k = k * H['load'][h['load']]['k'] // 100
    k = k * dict(g=58, u=76, x=30, h=80).get(h['a'], 100) // 100
    if M and abs(turn(h['ya'], A)) > 1250: k = k * 66 // 100
    if h['bt'] % 4 == 0: h['ld'] = L.depth(c * S + m['x'], r * S + m['y'])
    if h['ld'] > 250: k = k * (38 if h['ld'] > 700 else 64) // 100
    tx, ty = si(A) * sp // 10000 * k // 100, co(A) * sp // 10000 * k // 100; g = 26 if h['z'] == 0 else 5
    h['vx'] += (tx - h['vx']) * g // 100; h['vy'] += (ty - h['vy']) * g // 100
    if not M and abs(h['vx']) + abs(h['vy']) < 90: h['vx'] = h['vy'] = 0
    if h['vx'] or h['vy']: h['vx'], h['vy'] = slide(s, x, m, h['vx'], h['vy'])
    if new & JUMP and h['z'] == 0 and h['st'] > 130 and h['ld'] < 700: h['vz'] = 4300; h['st'] -= 90; h['sp'] += 25; ev(h, 'jump')
    if h['vz'] or h['z']:
        h['z'] += h['vz'] // BEATS; h['vz'] -= 490
        if h['z'] <= 0: h['z'] = h['vz'] = 0; ev(h, 'land')
def deck(s, x, h, A, M):
    """在甲板上：位置跟著船，只在船上走。A 是和船頭的夾角。"""
    v = M * 2600 // 100; h['dx'] = clamp(h['dx'] + co(A) * v // 10000 // BEATS, -6100, 9500); e = 2300 - abs(h['dx']) // 9; h['dy'] = clamp(h['dy'] + si(A) * v // 10000 // BEATS, -e, e); h['vx'], h['vy'] = (co(A) * v // 10000, si(A) * v // 10000) if M else (0, 0); h['st'] = min(1000, h['st'] + 6)
def ride(s, x, h, m, A, M, b):
    o = h['hs']; tv = (10500 if b & DASH and M > 60 else M * 5500 // 100) if M else 0; o['v'] += clamp(tv - o['v'], -520, 230)
    if M: r = max(18, 74 - o['v'] // 190); o['ya'] = (o['ya'] + clamp(turn(o['ya'], A), -r, r)) & 4095
    if o['v'] > 0 and slide(s, x, o, si(o['ya']) * o['v'] // 10000, co(o['ya']) * o['v'] // 10000, 900) == (0, 0): o['v'] = 0; ev(h, 'stop')
    m['x'], m['y'] = o['x'], o['y']; h['vx'], h['vy'] = si(o['ya']) * o['v'] // 10000, co(o['ya']) * o['v'] // 10000; h['st'] = min(1000, h['st'] + 5)
def use(s, x, h, m):
    """伸手：上下馬，拿起、放下。"""
    if work_use(s, x, h, m): return
    o = h['hs']
    if o and o['on']:
        if o['v'] < 1800: o['on'] = 0; o['v'] = 0; ev(h, 'off')
        return
    if o and not h['load'] and T.hyp(o['x'] - m['x'], o['y'] - m['y']) < 2600: o['on'] = 1; m['x'], m['y'] = o['x'], o['y']; h['z'] = h['vz'] = 0; ev(h, 'on'); return
    if h['load']: ev(h, 'put', h['load']); h['load'] = ''; h['sp'] = 0


# ---------- 手臂 ----------
def arms(s, x, h, m, w, b):
    a, k = h['a'], b >> 4 & 3; h['n'] += 1; n = h['n']; it = b >> 7 & 7
    if it and a in ('', 'b', 'g') and it <= len(h['bag']) + 1:
        z = '' if it == 1 else h['bag'][it - 2]
        if z != h['it'] and not h['load']: h['it'] = z; h['a'] = 'w'; h['n'] = 0; ev(h, 'draw', z); return
    if a == 'w':
        if n >= 6: h['a'] = ''
    elif a == '':
        if h['load']: return
        if b & GRD and w['gd']: h['a'], h['d'], h['n'] = 'g', k, 0
        elif b & ATK and (w.get('shot') != 1 or h['am'] > 0): h['a'], h['d'], h['n'] = 'u', k, 0
    elif a == 'u':
        if n < 4: h['d'] = k
        if n > w['up'] and w.get('shot') != 1: h['st'] = max(0, h['st'] - 3)
        elif w.get('shot') == 1 and n > w['up'] + 40: h['st'] = max(0, h['st'] - 8)
        if b & GRD: h['a'], h['d'], h['n'] = ('g' if w['gd'] else ''), k, 0
        elif not b & ATK:
            if n * 2 < w['up']: h['a'] = ''; h['n'] = 0
            else: h['pw'] = min(100, n * 100 // w['up']) * (70 if h['st'] < 80 else 100) // 100; h['a'] = 'h'; h['n'] = 0; h['st'] = max(0, h['st'] - 30); ev(h, 'swing', h['d'])
    elif a == 'h':
        if n == w['hit']: shoot(s, x, h, m, w) if w.get('shot') else strike(s, x, h, m, w)
        if h['a'] == 'h' and n > w['hit']: h['a'] = 'b'; h['n'] = 0
    elif a == 'b':
        if n >= w['back']: h['a'] = ''; h['n'] = 0
    elif a == 'g':
        h['d'] = k
        if not b & GRD: h['a'] = ''; h['n'] = 0
    elif a == 'x' and n >= 7: h['a'] = ''; h['n'] = 0
def strike(s, x, h, m, w):
    k = h['d']; v = T.hyp(h['vx'], h['vy']); on = bool(h['hs'] and h['hs']['on']); r = w['r'] + (300 if on else 0); best = None
    for f in h['fo']:
        if f['a'] == 'f': continue
        dx, dy = f['x'] - m['x'], f['y'] - m['y']; d = T.hyp(dx, dy)
        if d <= r and faces(h['ya'], dx, dy, d, H['arc'][k]) and (best is None or d < best[0]): best = (d, f)
    if best: slash(s, x, h, best[1], w['d'][k] * h['pw'] // 100 * (100 + v // (90 if on else 260)) // 100, k); return
    if work_hit(s, x, h, m, k): return
    ev(h, 'air', k)
def slash(s, x, h, f, dm, k):
    if f['a'] == 'g' and f['d'] == k: ev(h, 'clang', f['i']); h['a'] = 'b'; h['n'] = -5; f['a'] = ''; f['n'] = 0; f['w'] = 3; return
    f['hp'] -= dm; f['a'] = 'x'; f['n'] = 0; ev(h, 'cut', f['i'], k, dm)
    if f['hp'] > 0: return
    f['a'] = 'f'; f['n'] = 0; h['cd'] = 34; ev(h, 'fell', f['i'])
    if f['g'] >= 0: h['km'] += 1; one(x, f['g'])
    else: spar_end(x, h, 1)
def one(x, j):
    """那一隊少一個人。三分之一過世，其他的受傷。"""
    e, h = x['gr'][j], x['h']
    if e['n'] < 1: return
    a = x['acc'][e['p']]['ppl']; d = int(roll(x, 100, 'duel', h['fi'], h['bt'], h['km']) < 33); a[2] += d; a[4] += 1 - d; e['n'] -= 1; e['dn'] = e.get('dn', 0) + 1; e['mo'] = max(0, e['mo'] - 1 - 150 // max(20, e['n0']))
    if e['mo'] < 22 or e['n'] * 100 < e['n0'] * 38: T.rout(x, j, e)
def hurt(s, x, h, m, dm, f):
    """你被打到。這一版你不會死，只會被抬到後面。"""
    h['hp'] -= dm; h['wd'] += 1; h['a'] = 'x'; h['n'] = 0; h['load'] = ''; ev(h, 'hurt', dm)
    if h['hp'] > 0: return
    if f['g'] < 0: h['hp'] = 60; spar_end(x, h, 0); return
    h['hp'] = 0; h['dn'] = 1; h['a'] = 'f'; h['fo'] = []; h['ar'] = []; h['vx'] = h['vy'] = 0
    if h['hs']: h['hs']['on'] = 0
    T.tell(x, 'fell'); ev(h, 'down')


# ---------- 飛出去的東西：箭、漁網 ----------
def shoot(s, x, h, m, w):
    r, c = T.rc(x['at']); S = s['side']; net = w['shot'] == 2; v = 5000 + 7000 * h['pw'] // 100 if net else 16000 + 30000 * h['pw'] // 100; pi = 420 if net else clamp(h['pi'], -900, 900); vh = v * co(pi) // 10000
    if not net: h['am'] -= 1
    h['ar'].append([m['x'] + si(h['ya']) * 500 // 10000, m['y'] + co(h['ya']) * 500 // 10000, T.L(s).height(c * S + m['x'], r * S + m['y']) + 1500 + h['z'] + (900 if h['hs'] and h['hs']['on'] else 0), vh * si(h['ya']) // 10000, vh * co(h['ya']) // 10000, v * si(pi) // 10000, 0, int(net), h['bt']]); ev(h, 'loose', int(net)); work_shot(x)
def arrows(s, x, h):
    if not h['ar']: return
    L, S = T.L(s), s['side']; r, c = T.rc(x['at']); keep = []
    for a in h['ar']:
        a[6] += 1; done = a[6] > 110
        for _ in range(4):
            if done: break
            a[0] += a[3] // 80; a[1] += a[4] // 80; a[2] += a[5] // 80; a[5] -= 122
            if not (0 <= a[0] < S and 0 <= a[1] < S): done = 1; break
            gz = max(L.height(c * S + a[0], r * S + a[1]), 0 if a[7] else -10 ** 9); up = a[2] - gz
            if a[7]:
                if up <= 0: done = 1; ev(h, 'splash', a[0], a[1]); work_net(x, h, a)
                continue
            if up <= 0: done = 1; ev(h, 'stick', a[0], a[1], a[2], a[3], a[4], a[5]); break
            f = next((f for f in h['fo'] if f['a'] != 'f' and up < 1850 and T.hyp(f['x'] - a[0], f['y'] - a[1]) < 480), None)
            if f: done = 1; slash(s, x, h, f, 40 * T.hyp(T.hyp(a[3], a[4]), a[5]) // 46000, 3); break
            z = next((z for z in h['an'] if z['k'] == 'deer' and z['s'] != 'f' and up < 1300 and T.hyp(z['x'] - a[0], z['y'] - a[1]) < 700), None)
            if z: done = 1; z['s'] = 'f'; z['n'] = 0; ev(h, 'game', z['i']); work_got(x, 'deer'); break
            if x['k'] == 'battle' and up < 1900 and _ == 0:
                j = next((j for j, g in enumerate(x['gr']) if g['sd'] == 1 and T.up(g) and T.hyp(g['x'] - a[0], g['y'] - a[1]) < span(g)), -1)
                if j >= 0 and roll(x, 100, 'arrow', a[8], a[6]) < 38: done = 1; h['km'] += 1; ev(h, 'far', j); one(x, j)
        if not done: keep.append(a)
    h['ar'] = keep
def span(g): return max(g['w'], (g['n'] + g['w'] - 1) // g['w']) * T.B['troop'][g['k']]['gap'] * 6 // 10


# ---------- 對手 ----------
def foes(s, x, h, m):
    fo = h['fo']; war = x['k'] == 'battle' and T.phase(x)['k'] == 'fight'
    if war and not h['cd'] and not h['dk']:
        live = sum(f['a'] != 'f' for f in fo)
        if live < 1 + int(h['km'] >= 2) + int(h['km'] >= 6): come(s, x, h, m)
    for f in fo[:]:
        dx, dy = m['x'] - f['x'], m['y'] - f['y']; d = T.hyp(dx, dy); a = f['a']; f['n'] += 1; n = f['n']
        if a == 'f':
            if n >= 60: fo.remove(f)
            continue
        if f['g'] >= 0 and (not T.up(x['gr'][f['g']]) or d > 45000 or not war): fo.remove(f); continue
        f['ya'] = (f['ya'] + clamp(turn(f['ya'], ang(dx, dy)), -120, 120)) & 4095; rg = f['rg']; v = 0
        if a == 'x':
            if n >= 9: f['a'] = ''; f['w'] = max(f['w'], 6)
        elif a == 'u':
            v = 900 if d > rg - 200 else 0
            if n >= f['up']: f['a'] = 'h'; f['n'] = 0
        elif a == 'h':
            if n == 3: bite(s, x, h, m, f, -dx, -dy, d)
            if f['a'] == 'h' and n >= 5: f['a'] = 'b'; f['n'] = 0
        elif a == 'b':
            if n >= 9: f['a'] = ''; f['n'] = 0; f['w'] = 7 + roll(x, 24, 'wait', f['i'], h['bt']) - f['sk'] // 12
        elif a == 'g' and (n > 12 and h['a'] not in ('u', 'h') or n > 40): f['a'] = ''; f['n'] = 0
        if f['a'] in ('', 'g'): v = 0 if rg * 6 // 10 <= d <= rg * 9 // 10 else (2900 if d > 6000 else 2000 if f['a'] == '' else 1200) if d > rg else -1300
        if v:
            u = [f['x'], f['y']]; t = dict(x=f['x'], y=f['y']); slide(s, x, t, dx * v // max(1, d), dy * v // max(1, d))
            if all(z is f or z['a'] == 'f' or T.hyp(z['x'] - t['x'], z['y'] - t['y']) > 1000 or T.hyp(z['x'] - t['x'], z['y'] - t['y']) > T.hyp(z['x'] - u[0], z['y'] - u[1]) for z in fo): f['x'], f['y'] = t['x'], t['y']
        f['mv'] = v
        if f['a'] == '':
            f['w'] -= 1
            if h['a'] == 'u' and h['n'] == 5 and d < 3600 and roll(x, 100, 'see', f['i'], h['bt']) < f['sk'] + 12: f['a'] = 'g'; f['n'] = 0; f['d'] = h['d'] if roll(x, 100, 'read', f['i'], h['bt']) < f['sk'] + 20 else roll(x, 4, 'miss', f['i'], h['bt'])
            elif f['w'] <= 0 and d <= rg and sum(z['a'] in ('u', 'h') for z in fo) < (1 if len(fo) < 3 else 2): f['a'] = 'u'; f['n'] = 0; f['d'] = roll(x, 4, 'dir', f['i'], h['bt']); f['up'] = 17 - f['sk'] // 12 + roll(x, 5, 'up', f['i'], h['bt'])
def come(s, x, h, m):
    """敵人那一隊裡，走出一個人來對付你。"""
    b = None
    for j, g in enumerate(x['gr']):
        if g['sd'] == 1 and T.up(g) and g['k'] in ('foot', 'lead', 'bow') and g['n'] > 0:
            d = T.hyp(g['x'] - m['x'], g['y'] - m['y']); e = d - span(g)
            if e < 9000 and (b is None or e < b[0]): b = (e, j, d)
    if not b: h['cd'] = 10; return
    g = x['gr'][b[1]]; d = max(1, b[2]); r = clamp(d - 5200, 0, span(g)); q = H['foe'][g['k']]; h['fi'] += 1; i = h['fi']; o = roll(x, 5000, 'side', i) - 2500
    f = dict(i=i, g=b[1], k=g['k'], x=clamp(g['x'] + (m['x'] - g['x']) * r // d - (m['y'] - g['y']) * o // d, 0, s['side'] - 1), y=clamp(g['y'] + (m['y'] - g['y']) * r // d + (m['x'] - g['x']) * o // d, 0, s['side'] - 1), ya=ang(m['x'] - g['x'], m['y'] - g['y']), hp=q['hp'], rg=q['rg'], sk=clamp(q['sk'] + roll(x, 30, 'sk', i) - 15, 5, 90), a='', d=0, n=0, w=14, up=16, mv=0)
    h['fo'].append(f); h['cd'] = 40; ev(h, 'foe', i)
def bite(s, x, h, m, f, dx, dy, d):
    if d > f['rg'] + 350 or not faces(f['ya'], -dx, -dy, d, 780): ev(h, 'whiff', f['i']); return
    if h['a'] == 'g' and faces(h['ya'], dx, dy, d, 300):
        gd = W[h['it']]['gd']
        if gd == 2 and h['sh'] > 0 or h['d'] == f['d']:
            h['st'] = max(0, h['st'] - 60)
            if gd == 2: h['sh'] = max(0, h['sh'] - 6)
            f['a'] = 'b'; f['n'] = -9; ev(h, 'block', f['i'], f['d']); return
    dm = 10 + roll(x, 9, 'bite', f['i'], h['bt']) + (5 if f['d'] == 2 else 0); hurt(s, x, h, m, dm // 2 if f['g'] < 0 else dm, f)


# ---------- 動物，還有跑掉的人 ----------
def beasts(s, x, h, m):
    fl = [q for q in h['an'] if q['k'] == 'sheep' and q['s'] in ('', 'r')]; gx, gy = (sum(q['x'] for q in fl) // len(fl), sum(q['y'] for q in fl) // len(fl)) if fl else (0, 0)  # 羊群的中間
    for z in h['an']:
        z['n'] += 1; k = z['k']
        if z['s'] in ('f', 'in', 'c') or k == 'fish':
            if k == 'fish' and z['s'] == '': a = z['ya'] + h['bt'] * 6; z['x'], z['y'] = z['hx'] + si(a) * 2600 // 10000, z['hy'] + co(a) * 2600 // 10000
            continue
        dx, dy = z['x'] - m['x'], z['y'] - m['y']; d = T.hyp(dx, dy); sp = T.hyp(h['vx'], h['vy']); near = (9000 if sp < 1900 else 21000 if sp < 4200 else 30000) if k == 'deer' else 6500 if k == 'sheep' else 10 ** 7; v = 0
        if d < near and z['s'] == '': z['s'] = 'r'; z['n'] = 0; k == 'deer' and ev(h, 'bolt', z['i'])
        mate = next((q for q in h['an'] if q is not z and q['k'] == k and q['s'] == 'r' and T.hyp(q['x'] - z['x'], q['y'] - z['y']) < 6000), None) if k == 'sheep' and d < 17000 else None  # 羊跟著羊走
        if mate and z['s'] == '': z['s'] = 'r'; z['n'] = 6; z['ya'] = mate['ya']
        if z['s'] == 'r':
            v = H['an'][k]['v'] * (100 if k == 'deer' else max(62, 100 - z['n'] // 14) if k == 'thief' else clamp(150 - d // 90, 40, 130)) // 100; z['ya'] = (z['ya'] + clamp(turn(z['ya'], (ang(dx * 7000 // max(1, d) + clamp(gx - z['x'], -5000, 5000), dy * 7000 // max(1, d) + clamp(gy - z['y'], -5000, 5000)) if k == 'sheep' else ang(dx, dy)) + (roll(x, 700, 'run', z['i'], h['bt'] // 30) - 350 if k != 'sheep' else roll(x, 300, 'run', z['i'], h['bt'] // 30) - 150)), -190, 190)) & 4095
            if z['n'] > (70 if k == 'deer' else 14) and d >= near * 13 // 10: z['s'] = ''; z['n'] = 0
        elif z['n'] % 160 < 34 + z['i'] % 5 * 9: v = 700; z['ya'] = (z['ya'] + (roll(x, 90, 'roam', z['i'], h['bt'] // 40) - 45)) & 4095 if z['n'] % 8 == 0 else z['ya']
        if z['s'] == '' and k == 'sheep' and T.hyp(gx - z['x'], gy - z['y']) > 5000: v = 900; z['ya'] = ang(gx - z['x'], gy - z['y'])
        if v and slide(s, x, z, si(z['ya']) * v // 10000, co(z['ya']) * v // 10000, 500) == (0, 0): z['ya'] = (z['ya'] + 1100) & 4095
        z['v'] = v


# ---------- 親手做活：一班活由好幾步組成 ----------
def step(x): w = x.get('wk'); return w['st'][w['i']] if w and w['i'] < len(w['st']) else None
def score(x, v, u=100):
    w = x['wk']; w['sc'] += v * u // 100; w['mx'] += u; ev(x['h'], 'work', v)
def forward(s, x):
    w = x['wk']; w['i'] += 1; ev(x['h'], 'next', w['i'])
    if w['i'] >= len(w['st']): T.tell(x, 'shift'); ev(x['h'], 'done')
    else: work_start(s, x)
def work_start(s, x):
    """這一步要用的動物、對手，現在才放出來。"""
    z, h = step(x), x['h']
    if not z or z.get('on'): return
    z['on'] = 1; h['an'] = [q for q in h['an'] if q['s'] == 'f'] if z['v'] not in ('drive',) else []
    for i, (px, py) in enumerate(z.get('at', [])): h['ai'] += 1; h['an'].append(dict(i=h['ai'], k=z['an'], x=px, y=py, hx=px, hy=py, ya=roll(x, 4096, 'an', h['ai']), s='', n=i * 23, v=0))
def near(m, p, r): return T.hyp(p[0] - m['x'], p[1] - m['y']) <= r
def left(z): return [p for p in z['p'] if p[2] < z['n']]
def work_hit(s, x, h, m, k):
    """揮下去，前面有沒有要做的東西。"""
    z = step(x)
    if not z: return 0
    if z['v'] in ('hit', 'hand') and h['it'] == z.get('it', ''):
        for p in sorted(left(z), key=lambda p: T.hyp(p[0] - m['x'], p[1] - m['y'])):
            dx, dy = p[0] - m['x'], p[1] - m['y']; d = T.hyp(dx, dy)
            if d > 2300: return 0
            if d > 500 and not faces(h['ya'], dx, dy, d, 640): continue
            if z['v'] == 'hand': ok = k == z['q'][p[2] % len(z['q'])]
            else: ok = k in z['ds'] and not (z.get('alt') and p[3] == k)
            v = (100 if h['pw'] >= 85 else 40 + h['pw'] // 2) if ok else 30
            if ok and z.get('per'): e = h['bt'] % z['per']; e = min(e, z['per'] - e); v = v if e <= z['win'] else 45
            p[2] += 1; p[3] = k; score(x, v); ev(h, 'dig', p[0], p[1], int(ok))
            if not left(z): forward(s, x)
            return 1
        return 0
    if z['v'] == 'catch':
        q = next((q for q in h['an'] if q['k'] == 'thief' and q['s'] == 'r' and near(m, (q['x'], q['y']), 1700)), None)
        if q: q['s'] = 'c'; score(x, 100, 300); ev(h, 'caught'); forward(s, x); return 1
    return 0
def work_use(s, x, h, m):
    z = step(x)
    if not z: return 0
    if z['v'] == 'carry':
        if not h['load'] and near(m, z['a'], 2600): h['load'] = z['what']; h['sp'] = 0; h['a'] = ''; ev(h, 'take', z['what']); return 1
        if h['load'] == z['what'] and near(m, z['b'], 2800):
            v = 100 - (min(70, h['sp']) if H['load'][z['what']].get('sp') else 0); h['load'] = ''; z['c'] += 1; score(x, v); ev(h, 'give', z['what'])
            if z['c'] >= z['n']: forward(s, x)
            return 1
    if z['v'] == 'catch': return work_hit(s, x, h, m, 3)
    return 0
def work_shot(x):
    z = step(x)
    if z and z['v'] == 'shoot': x['wk']['mx'] += 25; z['sh'] = z.get('sh', 0) + 1
def work_net(x, h, a):
    q = next((q for q in h['an'] if q['k'] == 'fish' and q['s'] == '' and T.hyp(q['x'] - a[0], q['y'] - a[1]) < 3300), None)
    if q: q['s'] = 'f'; ev(h, 'haul', q['i']); work_got(x, 'fish')
def work_got(x, k):
    z = step(x)
    if z and z['v'] == 'shoot' and z['an'] == k: z['c'] += 1; x['wk']['sc'] += 100; x['wk']['mx'] += 75; ev(x['h'], 'work', 100)
def spar_end(x, h, win):
    z = step(x); h['fo'] = [f for f in h['fo'] if f['a'] == 'f']; h['cd'] = 40
    if z and z['v'] == 'spar': z['c'] += 1; score(x, 100 if win else 45)
def work(s, x, h, m, M):
    z = step(x)
    if not z: return
    v = z['v']
    if h['load'] and H['load'][h['load']].get('sp') and M > 62 and h['bt'] % 3 == 0: h['sp'] += 1
    if v == 'visit':
        p = next((p for p in z['p'] if not p[2] and near(m, p, 2700)), None)
        if p:
            p[3] += 1
            if p[3] >= z['hold']: p[2] = 1; score(x, 100); ev(h, 'seen', z['p'].index(p))
            if all(p[2] for p in z['p']): forward(s, x)
    elif v == 'drive':
        for q in h['an']:
            if q['s'] in ('', 'r') and T.hyp(q['x'] - z['b'][0], q['y'] - z['b'][1]) < z['r']: q['s'] = 'in'; z['c'] += 1; ev(h, 'pen', q['i']); score(x, clamp(130 - (h['bt'] - z.setdefault('t0', h['bt'])) // 60, 45, 100))
        if z['c'] >= z['n']: forward(s, x)
    elif v == 'catch':
        q = next((q for q in h['an'] if q['k'] == 'thief'), None)
        if not q or q['s'] == 'r' and (not near(m, (q['x'], q['y']), 70000) or q['n'] > 1500): score(x, 0, 300); ev(h, 'lost'); h['an'] = []; forward(s, x)
    elif v == 'spar':
        if z['c'] >= z['n']: forward(s, x)
        elif not h['cd'] and not any(f['a'] != 'f' for f in h['fo']):
            h['fi'] += 1; q = H['foe']['spar']; px, py = next(((m['x'] + a, m['y'] + b) for a, b in ((si(h['ya']) * 6000 // 10000, co(h['ya']) * 6000 // 10000), (6000, 0), (-6000, 0), (0, 6000), (0, -6000)) if foot(s, x, m['x'], m['y'], m['x'] + a, m['y'] + b)), (m['x'], m['y'])); h['fo'].append(dict(i=h['fi'], g=-1, k='spar', x=px, y=py, ya=ang(m['x'] - px, m['y'] - py), hp=q['hp'], rg=q['rg'], sk=q['sk'] + z['c'] * 12, a='', d=0, n=0, w=16, up=16, mv=0)); h['cd'] = 40; h['hp'] = max(h['hp'], 60); ev(h, 'foe', h['fi'])
    elif v == 'shoot' and (z['c'] >= z['n'] or z.get('sh', 0) >= z['max']) and not h['ar']: x['wk']['mx'] += 75 * max(0, z['n'] - z['c']); forward(s, x)
def answer(s, x, k):
    """有人問你，你怎麼回。"""
    z, h = step(x), x.get('h'); need(bool(z) and z['v'] == 'ask' and bool(h) and h['on'], 'STALE'); need(near(x['me'], z['p'], 4200), 'TOO_FAR'); need(type(k) is int and 0 <= k < len(z['q'][z['c']][1]), 'BAD_ARGS')
    v = z['q'][z['c']][1][k]; z['c'] += 1; score(x, v)
    if z['c'] >= len(z['q']): forward(s, x)
def units(st):
    """一班活總共幾分。"""
    n = 0
    for z in st: n += dict(hit=lambda: len(z['p']) * z['n'], hand=lambda: len(z['p']) * z['n'], carry=lambda: z['n'], visit=lambda: len(z['p']), drive=lambda: z['n'], catch=lambda: 3, spar=lambda: z['n'], shoot=lambda: z['n'], ask=lambda: len(z['q']))[z['v']]() * 100 if 'v' in z else 0
    return n
def grade(x, auto):
    """這一班做得多好，0 到 100。沒做完的部分，用平常的水準補上。"""
    w = x['wk']; u = max(w['mx'], units(w['st']) if w['i'] < len(w['st']) else w['mx'], 1); return clamp((w['sc'] * 100 + (u - w['mx']) * auto) // u, 0, 100)


# ---------- 一秒 ----------
def feed(s, x, l):
    """這一秒的輸入：[[幾拍, 方向, 快慢, 臉朝哪, 抬頭, 按鍵], ...]，加起來剛好二十拍。"""
    need(bool(x.get('h')) and x['h']['on'], 'STALE'); need(type(l) is list and 1 <= len(l) <= BEATS and all(type(q) is list and len(q) == 6 and all(type(v) is int for v in q) and 1 <= q[0] <= BEATS and 0 <= q[1] < 4096 and 0 <= q[2] <= 100 and 0 <= q[3] < 4096 and -1024 <= q[4] <= 1024 and 0 <= q[5] < 1024 for q in l) and sum(q[0] for q in l) == BEATS, 'BAD_ARGS')
    x['h']['ev'] = []
    for n, *q in l:
        for _ in range(n): beat(s, x, q)
def second(s, x):
    """每一秒結束：親衛跟上來，船上的人跟著船。"""
    h, m = x['h'], x['me']
    if h['dk'] and m['on'] >= 0:
        g = x['gr'][m['on']]
        if g['st'] == 'off' or g['n'] < 1: return 0
        m['x'], m['y'] = g['x'], g['y']
    m['tx'], m['ty'] = m['x'], m['y']; m['st'] = 'down' if h['dn'] else 'hand'
    if h['lg'] >= 0:
        g = x['gr'][h['lg']]
        if T.up(g) and x['t'] % 3 == 0 and T.hyp(g['x'] - m['x'], g['y'] - m['y']) > 9000: d = max(1, T.hyp(g['x'] - m['x'], g['y'] - m['y'])); g.update(od='go', tx=m['x'] + (g['x'] - m['x']) * 5000 // d, ty=m['y'] + (g['y'] - m['y']) * 5000 // d, by=1)
    return 1

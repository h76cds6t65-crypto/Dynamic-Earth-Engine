"""社會結構與政府：誰說了算、事情分給誰管、怎麼改。

一個社會是一組「位子」。每個位子管幾件事，有一個人坐在上面，有人手，有權。每件事每一季都有多少工作要做（dem），管它的位子做得完多少（cap），做不完就堆起來（bk）。
人越多、事越雜，工作就越多，所以位子得越分越細；可是位子太多，協調的工作也會變多。
怎麼改要看是哪一種社會：遊群要大家點頭，部落要四個氏族有三個點頭，皇帝一句話就算數，工業國家要國會投票而且人要到齊。
平常沒有人肯動自己的位子；出了事，有兩年的時間大家比較肯改。皇帝疑心重的時候，沒有出事也會把衙門裁掉。
當官和帶兵的人都滿十八歲。人名、地名、派別都是編的。數字是遊戲的假設，不是史料。全部是整數。web/polity_core.js 逐函式對應。
"""
import copy
from src import valley_candidate as V, fate_candidate as F9
need, clamp, roll = V.need, V.clamp, V.roll
B = None
def init(b):
    global B
    B = b
def isqrt(n):
    import math
    return math.isqrt(n)
RULES = ('talk', 'council', 'khan', 'assembly', 'lords', 'edict', 'bill')
EFF, MIX = (100, 62, 46, 38, 32, 28), (100, 70, 50, 35)
BOSS = dict(talk=6, council=16, khan=24, assembly=24, lords=22, edict=34, bill=16)
NEW = dict(birth=(32, 45), pick=(45, 32), exam=(58, 30), vote=(46, 36), lot=(36, 32), skill=(60, 28), age=(50, 28), clan=(44, 34), order=(48, 32), term=(58, 28), all=(50, 1))
LOY = dict(birth=50, pick=72, exam=58, vote=46, lot=54, skill=52, age=56, clan=46, order=48, term=52, all=50)
AGE = dict(birth=(18, 28), age=(60, 14), lot=(30, 28), vote=(34, 26), exam=(30, 24), pick=(28, 30), skill=(28, 24), clan=(34, 26), order=(36, 28), term=(44, 16), all=(40, 1))
SH = dict(edict='edict', post='post', law='law', labor='labor', trade='trade')


# ---------- 查 ----------
def F(s): return B['form'][s['form']]
def fns(s): return list(F(s)['fn']) + s['ex']
def node(s, i): return next((n for n in s['n'] if n['i'] == i), None)
def kids(s, i): return [n for n in s['n'] if n['up'] == i and not n['sh']]
def hold(s, f): return [n for n in s['n'] if f in n['fn']]
def age(s, p): return (s['t'] - p['b']) // 4
def off_name(s, f): return B['off'][s['form']].get(f) or B['fn'][f][0] + '的人'
def orphan(s): return [f for f in fns(s) if not any(f in n['fn'] for n in s['n'])]
def note(s, code, **a):
    s['log'].append([s['t'], code, a])
    if len(s['log']) > 400: del s['log'][0]
def bump(s, k, d, hi=100): s[k] = clamp(s[k] + d, 0, hi)


# ---------- 人 ----------
def someone(s, how, y=None, sx=None):
    k = s['np']; s['np'] += 1; r = lambda m, *p: roll(s, m, 'p', k, *p); a, b = NEW[how]; f = s['form']; N = B['nm'][f]
    sx = sx or ('f' if r(100, 'sx') < dict(band=50, tribe=40, nomad=12, city=0, kingdom=14, dynasty=0, nation=36)[f] else 'm'); u, v = AGE[how]; y = y or u + r(v, 'y')
    abl = a + r(b, 'a') - (s['bk'].get('school', 0) // 10 if how == 'exam' else 0) - (s['bk'].get('post', 0) // 12 if how in ('exam', 'pick') else 0)
    return dict(k=k, nm=N['sur'][r(len(N['sur']), 'n1')] + N[sx][r(len(N[sx]), 'n2')], sx=sx, b=s['t'] - y * 4 - r(4, 'q'), abl=clamp(abl, 15, 95), loy=clamp(LOY[how] + r(17, 'l') - 8, 5, 95), amb=20 + r(70, 'm'), sus=r(100, 's'), at=s['t'])
def genesis(o):
    need(type(o) is dict and type(o.get('seed')) is str and 1 <= len(o['seed']) <= 40 and o.get('form') in B['form'] and o.get('role', 'head') in ('head', 'seat', 'see'), 'BAD_ARGS'); need(set(o) <= {'seed', 'form', 'role', 'seat', 'name', 'me', 'w', 'ppl', 'hr'} and o.get('hr', 1) == 1 and type(o.get('hr', 1)) is int, 'BAD_ARGS'); f = B['form'][o['form']]; nm = o.get('name', f['n']); need(type(nm) is str and 1 <= len(nm) <= 8, 'BAD_ARGS')
    s = dict(schema=1, seed=o['seed'], name=nm, form=o['form'], role=o.get('role', 'head'), me=-1, t=0, ppl=f['ppl'], p0=f['ppl'], food=f['food'], cash=f['cash'], legit=60, unrest=14, threat=38, dam=66, n=[], np=0, nn=0, ar=f.get('ar', 0), ex=[], bk={k: 0 for k in f['fn']}, dem={}, cap={}, bud=[0, 0, 0, 0], cr={}, win=0, wf=[], cool=6, last=-9, ft=0, lob={}, rf=0, lt=[], cut={}, reg=0, fav=50, short=0, bad=0, stk=-99, whm=0, tries=0, log=[], hist=[])
    if 'w' in o: s['w'] = {k: v for k, v in F9.begin(o['w']).items() if k in ('c', 'y0', 'r', 'fed')}; s['w']['got'] = ''
    if 'ppl' in o: need(type(o['ppl']) is int and 1 <= o['ppl'] <= 10 ** 10, 'BAD_ARGS'); s['ppl'] = s['p0'] = clamp(o['ppl'], max(24, f['ppl'] // 20), f['max'] * 9 // 10)  # 地圖上這一國的人口，超過這種社會撐得住的就取上限
    for q in f['o']: put(s, q['k'], q['nm'], q['up'], q['fn'], q['how'], q['st'], 100, kd=q.get('kd', ''), area=q.get('area', 0), fix=q.get('fix', 0), temp=q.get('temp', 0))
    me = o.get('me')
    if s['role'] == 'seat': q = next((n for n in s['n'][1:] if n['k'] == o.get('seat')), None); need(q, 'NO_NODE'); s['me'] = q['i']; q['h'] = someone(s, q['how']); q['h']['me'] = 1; q['h'].update(loy=70)
    elif s['role'] == 'head': s['n'][0]['h']['me'] = 1
    if me is not None and s['role'] != 'see': need(type(me) is dict and set(me) == {'nm', 'sx', 'y'} and type(me['nm']) is str and 1 <= len(me['nm']) <= 12 and me['sx'] in ('f', 'm') and type(me['y']) is int and 18 <= me['y'] <= 90, 'BAD_ARGS'); h = (node(s, s['me']) or s['n'][0])['h']; h.update(nm=me['nm'], sx=me['sx'], b=-me['y'] * 4)
    tot(s)
    for n in s['n']: n['pow'] = aim(s, n)
    note(s, 'open', name=nm); past(s)
    if o.get('hr'): s['hr'] = dict(l=[], nm=-1, gd=-1, ot=-99, of=-1, kid={}, x={}); family(s)                 # 接班的人。舊的存檔沒有這一項，重播一樣
    return s
def put(s, k, nm, up, fn, how, st, real, **x):
    n = dict(i=s['nn'], k=k, nm=nm, up=up, fn=list(fn), how=how, st=st, real=real, sp=14, pow=10, rot=8, t=s['t'], h=someone(s, how), kd='', area=0, fix=0, temp=0, sh=0); n.update(x); s['nn'] += 1; s['n'].append(n); return n


# ---------- 做不做得完 ----------
def growth(s): return isqrt(s['ppl'] * 10000 // max(1, s['p0']))
def work(s, full=0):
    """每件事：要做多少、做得完多少；每個位子各出多少力。full：當作新位子都上手了。"""
    f, g = F(s), growth(s); H = s['n'][0]; O = orphan(s); drag = min(25, s['bk'].get('edict', 0) // 6); ofn = sum(1 for n in s['n'] if not n['sh']); dem = {}
    for k in fns(s): dem[k] = g + (max(0, s['threat'] - 38) if k == 'war' else 4 * max(0, ofn - len(f['o'])) if k == 'edict' else 0)
    A, L, own = {}, {}, {}
    for n in s['n']:
        l = n['fn'] + (O if n is H else []); own[n['i']] = {}
        if not l: continue
        e = n['st'] * (50 + (50 if n['how'] == 'all' else n['h']['abl'])) // 100; e = e * (100 - min(60, 8 * max(0, len(kids(s, n['i'])) - f['span']))) // 100; e = e * (100 - n['rot'] * 6 // 10) // 100; e = e * (100 if full else n['real']) // 100
        if n is not H and 'edict' not in n['fn']: e = e * (100 - drag) // 100
        if n is H and s['reg']: e = e * 85 // 100
        for k in l:
            c = e * EFF[min(len(l), 6) - 1] // 100; own[n['i']][k] = c
            if n['area'] and s['ar']: A[k] = A.get(k, 0) + c
            else: L.setdefault(k, []).append(c)
    cap = {}
    for k in dem: l = sorted(L.get(k, []) + ([A[k] // s['ar']] if k in A else []), reverse=True); cap[k] = sum(c * MIX[min(i, 3)] // 100 for i, c in enumerate(l))
    return dem, cap, own
def tot(s): s['dem'], s['cap'], own = work(s); return own
def rate(s, k): return min(200, s['cap'][k] * 100 // max(1, s['dem'][k])) if k in s['cap'] else 100
def aim(s, n, own=None):
    """這個位子管的事有多重，權就會慢慢變成多大。"""
    own = own or work(s)[2]; me = own[n['i']]; w = 0
    for k, c in me.items(): t = sum(own[m['i']].get(k, 0) for m in s['n']); w += B['fn'][k][1] * 2 * c // max(1, t)
    if n is s['n'][0]: w += BOSS[F(s)['rule']] + s['legit'] // 5 - (15 if s['reg'] else 0)
    return clamp(w + (8 if n['how'] == 'birth' and n is not s['n'][0] else 0) + (max(0, n['st'] - 100) // 10 if 'war' in n['fn'] else 0) + (6 if n['sh'] else 0), 1, 100)
def pay(s): f = F(s); return f['pay'] * sum(n['st'] for n in s['n'] if not n['sh']) // sum(q['st'] for q in f['o'])
def why(s, k):
    """這件事為什麼做不完。"""
    l = [n for n in hold(s, k) if not n['sh']]; H = s['n'][0]
    if not l or l == [H] and k in s['cut']: return ['CUT', dict(f=k, n=H['nm'], y=s['cut'][k] // 4 + 1)] if k in s['cut'] else ['NO_ONE', dict(f=k, head=H['nm'])]
    n = max(l, key=lambda q: (q['st'], -q['i'])); a = dict(f=k, n=n['nm']); c = len(kids(s, n['i']))
    if s['bud'][3] * 100 < s['bud'][2] * 75 and F(s)['pay']: return ['UNPAID', a]
    if c > F(s)['span']: return ['SPAN', dict(a, c=c)]
    if n['real'] < 60: return ['NEW', a]
    if n['rot'] > 50: return ['ROT', a]
    if len([q for q in l if not q['area']]) >= 3: return ['MANY', dict(a, c=len(l))]
    if n['how'] != 'all' and n['h']['abl'] < 45: return ['WEAK', dict(a, p=n['h']['nm'])]
    if len(n['fn']) >= 2: return ['BUSY', dict(a, c=len(n['fn']) + (len(orphan(s)) if n is H else 0))]
    return ['GROW', a] if s['bk'].get(k, 0) > 20 else ['OK', a]


# ---------- 改制：怎麼改 ----------
OPS = ('cut', 'add', 'merge', 'give', 'take', 'how', 'under', 'staff', 'seat', 'own', 'form')
def apply(s, a):
    """只改結構，不管准不准。回傳要記下來的話。"""
    o = a.get('op'); need(o in OPS, 'BAD_OP'); H = s['n'][0]; f = F(s); g = lambda k='n': (type(a.get(k)) is int and node(s, a[k])) or None
    if o == 'cut':
        n = g(); need(n, 'NO_NODE'); need(n is not H, 'HEAD'); need(not n['fix'], 'FIXED'); need(not n['sh'] or s['win'] or rate(s, 'watch') >= 110 and 'watch' in s['cap'], 'SHADOW'); m = node(s, n['up']) or H; return gone(s, n, m)
    if o == 'add':
        l = a.get('fn'); need(type(l) is list and 1 <= len(l) <= 4 and all(type(k) is str for k in l) and len(set(l)) == len(l), 'BAD_ARGS'); need(all(k in fns(s) or k in f['grow'] for k in l), 'NO_FN'); need(len(s['n']) < 26, 'FULL'); up = a.get('up', 0); need(type(up) is int and node(s, up) and not node(s, up)['sh'], 'NO_NODE'); how = a.get('how'); need(how in f['hows'], 'NOT_HERE'); src = None
        if 'from' in a: src = g('from'); need(src, 'NO_NODE'); need(all(k in src['fn'] for k in l), 'NO_FN'); need(src is H or len(src['fn']) > len(l), 'LAST'); src['fn'] = [k for k in src['fn'] if k not in l]
        else: H['fn'] = [k for k in H['fn'] if k not in l]
        for k in l:
            if k not in fns(s): s['ex'].append(k); s['bk'][k] = 0
            s['cut'].pop(k, None)
        nm = a.get('nm') or off_name(s, l[0]); need(type(nm) is str and 1 <= len(nm) <= 8, 'BAD_ARGS')
        have = {n['nm'] for n in s['n']}; nm = next((q for q in [nm] + [nm[:7] + z for z in '二三四五'] if q not in have), None); need(nm, 'FULL')
        n = put(s, 'x' + l[0], nm, up, l, how, 60 + 20 * len(l), 20); s['cash'] = max(0, s['cash'] - (6 if not f['pay'] else 12)); return ['add', dict(n=nm, fs=l[:])]
    if o == 'merge':
        n, m = g('a'), g('b'); need(n and m and n is not m, 'NO_NODE'); need(m is not H and not n['sh'] and not m['sh'], 'HEAD'); need(not m['fix'] and not n['fix'], 'FIXED'); need(n['area'] == m['area'], 'AREA'); need(len(set(n['fn']) | set(m['fn'])) <= 6, 'FULL'); n['fn'] += [k for k in m['fn'] if k not in n['fn']]; n['st'] = min(320, n['st'] + m['st'] * 6 // 10); n['real'] = min(n['real'], 70)
        q = node(s, n['up'])
        while q and q is not m: q = node(s, q['up'])
        if q: n['up'] = m['up']  # 原來在他底下，現在接他的位置
        for q in s['n']:
            if q['up'] == m['i']: q['up'] = n['i']
        drop(s, m); return ['merge', dict(n=n['nm'], m=m['nm'])]
    if o == 'give':
        k, m, n = a.get('f'), g('a'), g('b'); need(m and n and m is not n, 'NO_NODE'); need(k in m['fn'] or m is H and k in orphan(s), 'NO_FN'); need(k not in n['fn'], 'SAME'); need(m is H or len(m['fn']) > 1, 'LAST'); need(not m['fix'] and not n['fix'], 'FIXED'); need(len(n['fn']) < 6, 'FULL'); m['fn'] = [q for q in m['fn'] if q != k]; n['fn'].append(k); n['real'] = min(n['real'], 75); s['cut'].pop(k, None); return ['give', dict(f=k, n=n['nm'], m=m['nm'])]
    if o == 'take':  # 把每一塊地方自己管的一件事，收回到一個位子上
        k, n = a.get('f'), g('b'); l = [q for q in s['n'] if q['area'] and k in q['fn']]; need(n and not n['area'] and not n['sh'], 'NO_NODE'); need(l, 'NO_FN'); need(all(len(q['fn']) > 1 for q in l), 'LAST'); need(not n['fix'], 'FIXED'); need(k in n['fn'] or len(n['fn']) < 6, 'FULL')
        for q in l: q['fn'] = [x for x in q['fn'] if x != k]
        if k not in n['fn']: n['fn'].append(k)
        n['real'] = min(n['real'], 60); s['cut'].pop(k, None); return ['take', dict(f=k, n=n['nm'], c=len(l))]
    if o == 'how':
        n, h = g(), a.get('how'); need(n, 'NO_NODE'); need(h in f['hows'] and not n['sh'], 'NOT_HERE'); need(h != n['how'], 'SAME'); need(not n['fix'], 'FIXED'); need(n is not H or n['kd'] == 'head', 'HEAD')
        if n['how'] == 'birth': n['h']['loy'] = max(5, n['h']['loy'] - 30)
        n['how'] = h; return ['how', dict(n=n['nm'], h=h)]
    if o == 'under':
        n, m = g(), g('up'); need(n and m and n is not m, 'NO_NODE'); need(n is not H, 'HEAD'); need(not n['fix'] and not n['sh'] and not m['sh'], 'FIXED'); need(n['up'] != m['i'], 'SAME'); q = m
        while q: need(q is not n, 'LOOP'); q = node(s, q['up'])
        n['up'] = m['i']; return ['under', dict(n=n['nm'], m=m['nm'])]
    if o == 'staff':
        n, d = g(), a.get('d'); need(n, 'NO_NODE'); need(d in (20, -20) and type(d) is int, 'BAD_ARGS'); need(not n['sh'], 'SHADOW'); need(n is not H or n['kd'] == 'group' or f['rule'] == 'bill', 'HEAD'); need(20 <= n['st'] + d <= 320, 'LIMIT'); n['st'] += d; return ['staff+' if d > 0 else 'staff-', dict(n=n['nm'])]
    if o == 'seat':
        n = g(); need(n, 'NO_NODE'); need(n is not H, 'HEAD'); need(n['how'] != 'birth', 'BORN'); need(n['how'] in ('pick', 'exam', 'skill', 'age', 'term') and not n['fix'] and not n['sh'], 'NOT_YOURS'); q = n['h']; n['h'] = someone(s, n['how']); n['real'] = min(n['real'], 80); return ['seat', dict(n=n['nm'], q=q['nm'], p=n['h']['nm'])]
    if o == 'own': n = g(); need(n and n['sh'], 'NO_NODE'); n['sh'] = 0; n['nm'] = off_name(s, n['fn'][0]) if n['fn'][0] == 'edict' else n['nm']; n['st'] += 40; n['h']['loy'] = min(95, n['h']['loy'] + 20); return ['own', dict(n=n['nm'])]
    t = a.get('to'); need(t in B['next'].get(s['form'], {}), 'BAD_ARGS'); need(all(q[1] for q in ready(s, t)), 'NOT_READY'); return turn(s, t)
def gone(s, n, m):
    """位子沒了，事情不會沒了：往上落到管他的人身上。"""
    fs = n['fn'][:]
    for k in fs:
        if len(hold(s, k)) == 1:
            s['cut'][k] = s['t']
            if k not in m['fn'] and len(m['fn']) < 6 and not m['fix']: m['fn'].append(k)
    for q in s['n']:
        if q['up'] == n['i']: q['up'] = m['i']
    drop(s, n); return ['cut', dict(n=n['nm'], fs=fs, m=m['nm'])]
def drop(s, n):
    s['n'].remove(n)
    if n['i'] == s['me']: s['me'] = -1; s['role'] = 'see'; note(s, 'myout')
def ready(s, t):
    """要變成另一種社會，條件一條一條看。"""
    o = []; H = s['n'][0]
    for c, v, tx in B['next'][s['form']][t]:
        if c in ('ppl', 'food', 'cash', 'legit'): ok = s[c] >= v if v >= 0 else s[c] < -v
        elif c == 'has': ok = any(n is not H and not n['sh'] and n['real'] >= 80 for n in hold(s, v))
        elif c == 'own': l = [n for n in hold(s, v) if not n['sh']]; ok = len(l) == 1 and not l[0]['area'] and l[0] is not H and l[0]['real'] >= 80
        elif c == 'year': ok = s['t'] - s['ft'] >= v * 4
        elif c == 'win': ok = s['win'] > 0
        elif c == 'perm': ok = any(not n['temp'] and n is not H and (not n['area'] or s['form'] == 'nomad') for n in hold(s, v))
        elif c == 'over': ok = any(n['pow'] > H['pow'] for n in hold(s, v) if n is not H)
        elif c == 'nobirth': ok = not any(n['how'] == 'birth' and (not v or n is not H) for n in s['n'])
        else: l = sorted((n['pow'] for n in s['n'] if n is not H), reverse=True); ok = H['pow'] >= (sum(l[:3]) if v else (l or [0])[0])
        o.append([tx, int(ok)])
    return o
def turn(s, t):
    """換成另一種社會：留得下來的位子留下來，新的事先落在當家的人身上。"""
    a, f = F(s)['n'], B['form'][t]; H = s['n'][0]; s['form'] = t; s['ft'] = s['t']; s['ex'] = [k for k in s['ex'] if k in f['grow'] and k not in f['fn']]; now = set(f['fn']) | set(s['ex'])
    for n in s['n']:
        n['fn'] = [k for k in n['fn'] if k in now]
        if n['how'] not in f['hows'] and n is not H: n['how'] = f['hows'][0] if n['how'] != 'birth' or 'birth' not in f['hows'] else 'birth'
    for n in s['n'][1:]:
        if not n['fn'] or n['sh']:
            for q in s['n']:
                if q['up'] == n['i']: q['up'] = 0
            drop(s, n)
    q = f['o'][0]; H.update(nm=q['nm'], kd=q['kd'], how=q['how'], st=max(q['st'], 100), real=80)
    H['fn'] = [k for k in H['fn'] if k in q['fn'] or not any(k in n['fn'] for n in s['n'][1:])] or [k for k in q['fn'] if not any(k in n['fn'] for n in s['n'][1:])][:2]
    if t == 'nation':
        for n in s['n'][1:]:
            if 'law' in n['fn'] or 'judge' in n['fn'] and len(n['fn']) == 1: n['up'] = -1; n['fix'] = 1
    for n in s['n'][1:]:
        if n['temp'] and t != 'tribe': n['temp'] = 0
    s['ar'] = len([n for n in s['n'] if n['area']]); s['bk'] = {k: s['bk'].get(k, 0) // 2 for k in fns(s)}; s['p0'] = max(1, min(f['ppl'], s['ppl'] * 3 // 2)); s['cut'] = {k: v for k, v in s['cut'].items() if k in s['bk']}; s['cr'] = {}; s['cool'] = 6; bump(s, 'legit', 10)
    return ['form', dict(a=a, b=f['n'])]


# ---------- 改制：准不准 ----------
def hit(s, a):
    """這樣改，誰會痛、誰會高興。"""
    o = a['op']; d = {}; add = lambda i, v: d.__setitem__(i, d.get(i, 0) + v)
    if o == 'cut': add(a['n'], -70); [add(q['i'], 6) for q in s['n'] if q['i'] != a['n'] and q['pow'] < node(s, a['n'])['pow'] and not q['sh']]
    elif o == 'merge': add(a['b'], -60); add(a['a'], 25)
    elif o == 'give': add(a['a'], -34); add(a['b'], 22)
    elif o == 'take': [add(q['i'], -44) for q in s['n'] if q['area'] and a['f'] in q['fn']]; add(a['b'], 22)
    elif o == 'how': add(a['n'], -70 if node(s, a['n'])['how'] == 'birth' else -12); [add(q['i'], -14 if a['n'] else -40) for q in s['n'][1:] if q['how'] == 'birth' and node(s, a['n'])['how'] == 'birth' and q['i'] != a['n']]
    elif o == 'under': add(a['n'], -14)
    elif o == 'staff': add(a['n'], 14 if a['d'] > 0 else -26)
    elif o == 'seat': add(a['n'], -46)
    elif o == 'add' and 'from' in a: add(a['from'], -26)
    elif o == 'own': add(a['n'], 40); [add(q['i'], -10) for q in s['n'][1:] if q['i'] != a['n']]
    return d
def plan(s, a):
    """先算給你看：會變怎樣、誰點頭。不改變狀態。"""
    t = copy.deepcopy(s); t['log'] = []; d0, c0, _ = work(s, 1); p0 = pay(s); msg = apply(t, a); d1, c1, _ = work(t, 1); ch = {}
    for k in d1:
        if k not in c0 or abs(c1[k] - c0[k]) > 2: ch[k] = [d1[k], c0.get(k, 0), c1[k]]
    up = max([min(24, s['bk'].get(k, 0) // 5) + (8 if v[1] < v[0] <= v[2] else 0) for k, v in ch.items() if v[2] > v[1]], default=0); dn = max([min(24, max(0, v[0] - v[2]) // 4) for v in ch.values() if v[2] < v[1]], default=0)
    if a['op'] == 'form': up += 14
    m = any(k in s['wf'] for k in ch) or a['op'] in ('seat', 'how') and any(k in s['wf'] for k in (node(s, a['n']) or {}).get('fn', [])); base = 38 + s['legit'] // 8 + (30 if s['win'] and m else 14 if s['win'] else 0) + up - dn - (6 if p0 < pay(t) else 0); H = hit(s, a); return dict(msg=msg, ch=ch, pay=[p0, pay(t)], vote=ask(s, a, base, H), base=base)
def voters(s, a, H):
    """誰有份點頭：[代號, 名字, 份量, 位子]。"""
    r = F(s)['rule']; n0 = s['n'][0]; V0 = B['voter'].get(r)
    if V0: return [[f'v{i}', q[0], q[1], None] for i, q in enumerate(V0)]
    l = [n for n in s['n'][1:] if not n['sh'] and not n['temp']]
    if r in ('council', 'lords'): l = [n for n in l if n['area']] or l
    if r == 'lords' and not any(node(s, i) and node(s, i)['area'] for i in H) and a['op'] != 'form': l = []
    return [[f'n{n["i"]}', n['nm'], 1, n] for n in l]
def ask(s, a, base, H):
    """算每一個人點不點頭。edict 不用點頭，只看下面會不會照做。"""
    r = F(s)['rule']; L, seats = [], 0
    for k, nm, w, n in voters(s, a, H):
        v = base + s['lob'].get(k, 0) + (roll(s, 25, 'lean', k, s['t'] // 8) - 12)
        if n: v += H.get(n['i'], 0) + (n['h']['loy'] - 50) // 4
        elif r == 'bill': v += min((x for i, x in H.items() if node(s, i) and node(s, i)['sh']), default=0) // 3 - (10 if a['op'] == 'cut' else 0)
        elif H: v += min(H.values()) // 6
        L.append([k, nm, w, clamp(v, 0, 99)])
    big = a['op'] == 'form'
    if r in ('assembly', 'bill'):
        yes = no = 0
        for q in L: here = q[2] * clamp((62 if r == 'bill' else 44) + abs(q[3] - 50) // 2 + s['legit'] // 5, 20, 98) // 100; q.append(here); yes += here * q[3] // 100 if 35 < q[3] < 65 else here if q[3] >= 65 else 0; no += here
        no -= yes; ok = yes + no >= 50 and (yes * 3 >= (yes + no) * 2 if big else yes > no); return dict(rule=r, l=L, yes=yes, no=no, out=100 - yes - no, ok=int(ok), why='' if ok else 'NO_QUORUM' if yes + no < 50 else 'NO_VOTE')
    yes = sum(q[2] for q in L if q[3] >= 50); n = sum(q[2] for q in L); ok = True if r == 'edict' or not n else yes * 4 >= n * 3 if r in ('talk', 'council') else yes * 2 > n or r == 'khan' and yes * 2 == n; return dict(rule=r, l=L, yes=yes, no=n - yes, out=0, ok=int(ok), why='' if ok else 'NO_VOTE')
def reform(s, a, who):
    """真的去改。who：me 你、ai 當家的人自己、whim 沒有出事也要改。"""
    p = plan(s, a); v = p['vote']; r = v['rule']
    if r in ('assembly', 'bill') and who != 'whim':
        s['tries'] += 1; d = roll(s, 13, 'vote', s['t'], s['tries']) - 6; yes, no = max(0, v['yes'] + d), max(0, v['no'] - d // 2); ok = yes + no >= 50 and (yes * 3 >= (yes + no) * 2 if a['op'] == 'form' else yes > no); note(s, 'pass' if ok else 'fail', a=yes, b=no, c=max(0, 100 - yes - no))
        if not ok: bump(s, 'legit', -2); s['last'] = s['t']; return dict(ok=0, yes=yes, no=no)
    else: need(v['ok'] or who == 'whim', 'NO_VOTE')
    mad = {q[0] for q in v['l'] if q[3] < 50}; c, x = apply(s, a); note(s, c, **x); w = sum(n['pow'] for n in s['n'] if f'n{n["i"]}' in mad)
    for n in s['n']:
        if f'n{n["i"]}' in mad: n['h']['loy'] = max(5, n['h']['loy'] - (9 if r == 'edict' else 16))
        if n['t'] == s['t'] and n['real'] <= 20 and not n['sh']: n['sp'] = clamp(18 - w // 14 + (6 if s['win'] else 0), 4, 24)
    if r == 'edict': bump(s, 'legit', -min(8, w // 16))
    if r == 'talk' and mad: d = s['ppl'] * len(mad) * 3 // 100; s['ppl'] -= d; d and note(s, 'leave', c='、'.join(q[1] for q in v['l'] if q[0] in mad), a=d)
    if a['op'] == 'cut': bump(s, 'unrest', 3)
    s['last'] = s['t']; tot(s); return dict(ok=1)
def fix(s, k):
    """這件事做不完的時候，可以怎麼改。最好的排前面。"""
    f = F(s); H = s['n'][0]; l = [n for n in hold(s, k) if not n['sh']]; c = why(s, k)[0]; n = max((q for q in l if not q['area']), key=lambda q: (q['st'], -q['i']), default=None); hw = next(h for h in ('exam', 'skill', 'pick', 'vote', 'lot', 'clan', 'birth') if h in f['hows']); o = []; sh = next((q for q in hold(s, k) if q['sh']), None)
    one = n is not None and n is not H and len(n['fn']) == 1; new = dict(op='add', fn=[k], up=0 if n is None or n is H or len(kids(s, 0)) < f['span'] else n['up'], how=hw)
    if n and n is not H and len(n['fn']) > 1 and not n['fix']: new['from'] = n['i']
    if new['up'] == -1: new['up'] = 0
    if sh: o.append(dict(op='own', n=sh['i']))
    if c == 'SPAN': o.append(dict(op='add', fn=['edict'], up=0, how='pick' if 'pick' in f['hows'] else hw)) if 'edict' in fns(s) and all(q is H or q['sh'] or q['area'] for q in hold(s, 'edict')) else None
    old = n is not None and s['t'] - n['h']['at'] >= 8
    if c == 'WEAK' and old: o.append(dict(op='seat', n=n['i']))
    if c == 'ROT' and n: o += ([dict(op='seat', n=n['i'])] if old else []) + ([dict(op='add', fn=['watch'], up=0, how=hw)] if len(hold(s, 'watch')) < 2 and ('watch' in fns(s) or 'watch' in f['grow']) else [])
    if c == 'MANY': q = sorted((q for q in l if not q['area'] and q is not H), key=lambda q: (-q['st'], q['i'])); len(q) > 1 and o.append(dict(op='merge', a=q[0]['i'], b=q[1]['i']))
    if c == 'UNPAID': q = max((q for q in s['n'][1:] if not q['sh'] and q['st'] > 60), key=lambda q: (q['st'], -q['i']), default=None); q and o.append(dict(op='staff', n=q['i'], d=-20))
    poor = f['pay'] and s['bud'][1] - s['bud'][2] < 4 and s['cash'] < 90
    if poor: q = max((q for q in s['n'][1:] if not q['sh'] and q['i'] not in [m['i'] for m in l] and q['st'] >= 60 and q['fn'] and min(rate(s, x) for x in q['fn']) >= 106), key=lambda q: (min(rate(s, x) for x in q['fn']), -q['i']), default=None); q and o.append(dict(op='staff', n=q['i'], d=-20))
    if poor and s['bk'].get(k, 0) < 90: return tidy(s, o)
    if (one or c in ('GROW', 'NEW')) and n and n is not H and n['st'] < 200: o.append(dict(op='staff', n=n['i'], d=20))
    if c != 'NEW' and (not one or n['st'] >= 200) and (k in fns(s) or k in f['grow']): o.append(new)
    if n and n is not H: o += [dict(op='staff', n=n['i'], d=20)] + ([dict(op='seat', n=n['i'])] if old else [])
    return tidy(s, o)
def tidy(s, o):
    r = []
    for a in o:
        if a in r: continue
        try: apply(copy.deepcopy(s), a); r.append(a)
        except V.Rejected: pass
    return r[:4]


# ---------- 一季 ----------
def quarter(s):
    s['t'] += 1; lives(s); own = tot(s); ledger(s); world(s); minds(s, own); shadows(s); s['win'] = max(0, s['win'] - 1); s['cool'] = max(0, s['cool'] - 1); s['lob'] = {k: v - 6 for k, v in s['lob'].items() if v > 6}; s['lt'] = []
    if not s['win']: s['wf'] = []
    if not s['cr'] and not s['cool']: strike(s)
    if s['cr'] and s['role'] != 'head': face(s, choice(s))
    s['role'] != 'head' and ruler(s); fall(s); tot(s)
    if s['t'] % 4 == 0: past(s)
def past(s): s['hist'].append([s['t'], sum(1 for n in s['n'] if not n['sh']), sum(n['sh'] for n in s['n']), s['ppl'], s['legit'], s['unrest'], len(fns(s))]); len(s['hist']) > 240 and s['hist'].pop(0)
def lives(s):
    H = s['n'][0]; f = F(s)
    if 'hr' in s: family(s)
    if s['reg']:
        s['reg'] -= 1
        if not s['reg'] and s.get('hr', {}).get('kid'): me = H['h'].get('me'); H['h'] = seated(s, s['hr']['kid']); me and H['h'].update(me=1); s['hr'].update(kid={}, of=H['h']['k']); note(s, 'grown')
        elif not s['reg']: me = H['h'].get('me'); H['h'] = someone(s, 'birth', 18); me and H['h'].update(me=1); note(s, 'grown')
    for n in list(s['n']):
        p, y = n['h'], age(s, n['h']); how = n['how']; mine = p.get('me')
        if how == 'all': continue
        if how == 'lot' and (s['t'] - p['at']) % 4 == 0: n['h'] = someone(s, how); mine and lost(s, n); continue
        if how == 'vote' and s['t'] % (16 if s['form'] == 'nation' else 4) == 0:
            keep = roll(s, 100, 'el', n['i'], s['t']) < 25 + s['legit'] // 2 - s['unrest'] // 3
            if not keep:
                n['h'] = someone(s, how)
                if n is H: note(s, 'elect', q=n['h']['nm'], n=n['nm']); mine and n['h'].update(me=1)
                elif mine: lost(s, n)
            continue
        r = roll(s, 1000, 'die', n['i'], s['t']); die = r < 2 + max(0, y - 38) ** 2 // 22; old = how in ('exam', 'pick', 'term') and y >= 72
        if not die and not old: continue
        if n is H and how == 'birth' and not s['reg']: (heir9 if 'hr' in s else heir)(s, n, p, mine); continue
        if n is H and die and how == 'vote' and 'hr' in s: v = max((q for q in s['n'][1:] if not q['sh'] and not q['h'].get('me')), key=lambda q: (q['pow'], -q['i']), default=None); n['h'] = v['h'] if v else someone(s, how); v and v.update(h=someone(s, v['how'])); note(s, 'vice', p=p['nm'], q=n['h']['nm']); bump(s, 'legit', -3); mine and n['h'].update(me=1); continue
        n['h'] = someone(s, how); n['real'] = min(n['real'], 85); (n is H or n['pow'] >= 22) and note(s, 'die' if die else 'retire', n=n['nm'], p=p['nm'], q=n['h']['nm'])
        if mine: n['h'].update(me=1) if n is H else lost(s, n)
def lost(s, n): s['me'] = -1; s['role'] = 'see'; note(s, 'myout')
def heir(s, n, p, mine):
    """當家的人過世。繼承人可能還沒成年：那就由成年人代管，到他滿十八歲為止。"""
    y = clamp(roll(s, 46, 'heir', s['t']) - 2, 3, 40)
    if y < 18: n['h'] = someone(s, 'pick', None, 'f' if roll(s, 100, 'reg', s['t']) < 55 else 'm'); s['reg'] = (18 - y) * 4; note(s, 'regent', p=p['nm'], y=y, q=n['h']['nm']); bump(s, 'legit', -6)
    else:
        n['h'] = someone(s, 'birth', y)
        if roll(s, 100, 'two', s['t']) < 24: note(s, 'heir2', q=n['h']['nm']); bump(s, 'legit', -12); bump(s, 'unrest', 12)
        else: note(s, 'die', n=n['nm'], p=p['nm'], q=n['h']['nm'])
    if mine: n['h']['me'] = 1
# ---------- 接班：誰能接、定好沒有、走了以後會不會吵 ----------
GIRL = dict(nomad=8, kingdom=36)                                    # 女兒算不算數，百分比；王朝不算
SUP = dict(son=(18, 24), bro=(24, 28), neph=(8, 18))
def surname(s, nm): return next((x for x in sorted(B['nm'][s['form']]['sur'], key=lambda x: (-len(x), x)) if x and nm.startswith(x)), nm[:1])
def kin9(s, rel, b, sn):
    k = s['np']; s['np'] += 1; r = lambda m, *p: roll(s, m, 'k9', k, *p); N = B['nm'][s['form']]; sx = 'f' if r(100, 'sx') < GIRL.get(s['form'], 0) else 'm'; u, v = SUP[rel]
    return dict(k=k, nm=sn + N[sx][r(len(N[sx]), 'n')], sx=sx, b=b, abl=24 + r(62, 'a'), amb=12 + r(80, 'm'), sup=u + r(v, 's'), rel=rel, aw=0)
def yr9(s, c): return (s['t'] - c['b']) // 4
def family(s):
    """當家的那一家現在有誰。換了一家人就重新算；同一家就一年一年長大"""
    Z, H = s['hr'], s['n'][0]; p = H['h']
    if s['reg']: pass
    elif H['how'] != 'birth': Z.update(l=[], nm=-1, gd=-1, of=p['k']); return
    elif Z['of'] != p['k']:
        Z.update(l=[], nm=-1, gd=-1, of=p['k'], kid={}); y = age(s, p); sn = surname(s, p['nm']); z = y - 20 - roll(s, 8, 'f9', p['k'])
        for i in range(1 + roll(s, 4, 'f9n', p['k'])):
            if z >= 0: Z['l'].append(kin9(s, 'son', s['t'] - z * 4 - i % 4, sn))
            z -= 2 + roll(s, 5, 'f9g', p['k'], i)
        if y < 62 and roll(s, 100, 'f9b', p['k']) < 55: Z['l'].append(kin9(s, 'bro', p['b'] + 8 + roll(s, 40, 'f9y', p['k']), sn)) if age(s, p) > 28 else None
    if s['t'] % 4 != 1: return
    for c in list(Z['l']):
        y = yr9(s, c)
        if roll(s, 1000, 'd9', c['k'], s['t']) < (55 if y < 3 else 10 if y < 15 else 4 + max(0, y - 38) ** 2 // 10): Z['l'].remove(c); (Z['nm'] == c['k'] or y > 11) and note(s, 'dead9', q=c['nm']); Z.update(nm=-1) if Z['nm'] == c['k'] else None; continue
        c['sup'] = clamp(c['sup'] + ((3 if Z['nm'] == c['k'] else -1 if c['aw'] else 1 if c['amb'] > 60 and y > 17 else 0) if c['sup'] < 70 else -1), 0, 100)
    if not s['reg'] and age(s, p) < 54 and sum(c['rel'] == 'son' for c in Z['l']) < 6 and roll(s, 100, 'b9', p['k'], s['t']) < 24: c = kin9(s, 'son', s['t'], surname(s, p['nm'])); Z['l'].append(c); note(s, 'born9', q=c['nm'])
    if s['role'] != 'head' and not s['reg'] and Z['nm'] < 0:                                                # 不是你當家：他自己會定
        l = [c for c in Z['l'] if c['rel'] == 'son' and yr9(s, c) >= 8]
        if l and roll(s, 100, 'nm9', s['t']) < 34: c = min(l, key=lambda c: (-c['abl'] if s['form'] == 'dynasty' and roll(s, 100, 'by9', s['t']) < 40 else c['b'], c['k'])); Z['nm'] = c['k']; note(s, 'name', q=c['nm'])
def claim(s, c):
    """他站出來，跟他的人有多少"""
    Z = s['hr']; y = yr9(s, c); sons = [q for q in Z['l'] if q['rel'] == 'son']; el = min(sons, key=lambda q: (q['b'], q['k']))['k'] if sons else -1; up = any(yr9(s, q) >= 18 for q in sons); st = s['form'] == 'nomad'
    return c['sup'] + c['abl'] // 2 + (52 if Z['nm'] == c['k'] else 0) + (22 if el == c['k'] else 0) - ((60 if st else 22) if y < 14 else (30 if st else 9) if y < 18 else 0) - (15 if c['aw'] else 0) + (10 if c['rel'] == 'bro' and not up else 0) - (8 if c['rel'] == 'neph' else 0)
def line9(s): return sorted(s['hr']['l'], key=lambda c: (-claim(s, c), c['k']))
def strife(s):
    """要是他今天就走：前兩個人差多少，吵得起來的分數。大於零多半會吵"""
    l = line9(s)
    b = next((c for c in l[1:] if yr9(s, c) >= 16 and c['amb'] >= 40), None)
    if not b: return [-99, None]
    return [30 + (60 - s['legit']) // 3 - (14 if s['t'] - s['hr']['ot'] <= 16 else 0) + (b['amb'] - 60) // 4 - (claim(s, l[0]) - claim(s, b)), b]
def seated(s, c): return dict(k=c['k'], nm=c['nm'], sx=c['sx'], b=min(c['b'], s['t'] - 72), abl=clamp(c['abl'], 15, 95), loy=62, amb=c['amb'], sus=roll(s, 100, 'su9', c['k']), at=s['t'])
def after(s, a, k):
    """換了人以後，家裡的稱呼跟著換"""
    Z = s['hr']; L = [c for c in Z['l'] if c['k'] != a['k'] and c['rel'] != 'neph']; own = []
    for c in L: c['rel'] = 'bro' if a['rel'] == 'son' and c['rel'] == 'son' else 'neph'
    y = yr9(s, a); sn = surname(s, a['nm']); z = y - 20 - roll(s, 6, 'f9', a['k'])
    for i in range(1 + roll(s, 3, 'f9n', a['k'])):
        if z >= 0: own.append(kin9(s, 'son', s['t'] - z * 4 - i % 4, sn))
        z -= 2 + roll(s, 5, 'f9g', a['k'], i)
    Z.update(l=own + L, nm=-1, of=k, x={})
def heir9(s, n, p, mine):
    Z = s['hr']; l = line9(s); d, b = strife(s); d += roll(s, 25, 'hd', s['t']) - 12
    if not l:
        n['h'] = someone(s, 'birth', 20 + roll(s, 22, 'far', s['t'])); n['h']['nm'] = surname(s, p['nm']) + n['h']['nm'][len(surname(s, n['h']['nm'])):]; note(s, 'take2', p=p['nm'], q=n['h']['nm']); bump(s, 'legit', -10); Z['of'] = -1; mine and n['h'].update(me=1); return
    a = l[0]; y = yr9(s, a); A, C = claim(s, a), claim(s, b) if b else 0
    if y < 18:
        g = node(s, Z['gd']); n['h'] = dict(g['h'], at=s['t']) if g and g is not n and not g['h'].get('me') else someone(s, 'pick', None, 'f' if roll(s, 100, 'reg', s['t']) < 55 else 'm')
        if g and g is not n and n['h']['k'] == g['h']['k']: g['h'] = someone(s, g['how'])
        s['reg'] = max(1, 72 - (s['t'] - a['b'])); note(s, 'regent', p=p['nm'], y=y, q=n['h']['nm']); bump(s, 'legit', -2 if g else -8); after(s, a, n['h']['k']); Z['kid'] = a
    else: n['h'] = seated(s, a); after(s, a, a['k']); d > 0 or note(s, 'take', p=p['nm'], q=a['nm'])
    n['h'].pop('me', None); mine and n['h'].update(me=1); Z['gd'] = -1
    if d > 0 and b and any(c['k'] == b['k'] for c in Z['l']):
        Z['x'] = dict(k=b['k'], a=A, b=C); f = next((x for x in B['cr']['heir']['fn'] if x in s['bk']), fns(s)[0]); s['cr'] = dict(k='heir', sv=1 + int(d > 12) + int(d > 26), f=f, why=['HEIR', dict(p=a['nm'], q=b['nm'], a=A, b=C)], t=s['t'], use=0, n=-1); note(s, 'cr', c=B['cr']['heir']['n'], why=s['cr']['why'], sv=s['cr']['sv'])
def claimx(s, k, v):
    """兩個人搶，怎麼收"""
    Z = s['hr']; H = s['n'][0]; x = Z['x']; b = next((c for c in Z['l'] if c['k'] == x.get('k')), None); Z['x'] = {}
    if not b: return
    a = Z['kid'] or dict(nm=H['h']['nm']); lead = x['a'] - x['b']; mil = sum(q['h']['loy'] for q in hold(s, 'war')) // max(1, len(hold(s, 'war')))
    if k == 1: b.update(aw=1, amb=max(10, b['amb'] - 18), sup=max(0, b['sup'] - 12)); s['cash'] = max(0, s['cash'] - 12 * v); bump(s, 'legit', -2); note(s, 'hx1', q=b['nm']); return
    if k == 2: win = lead + (mil - 45) // 2 + roll(s, 61, 'hxf', s['t']) - 24 > 0; bump(s, 'legit', -4 - 3 * v); bump(s, 'unrest', 4 + 4 * v); s['ppl'] = max(12, s['ppl'] * (1000 - 2 * v) // 1000)
    else: win = lead + roll(s, 31, 'hxm', s['t']) - 15 > 0; bump(s, 'legit', 3 if win else -3); bump(s, 'unrest', 2)
    if win: Z['l'].remove(b) if k == 2 else b.update(amb=max(10, b['amb'] - 25), sup=max(0, b['sup'] - 10)); note(s, 'hx2' if k == 2 else 'hx4', p=a['nm'], q=b['nm']); return
    me = H['h'].get('me'); H['h'] = seated(s, b); me and H['h'].update(me=1); s['reg'] = 0; Z['kid'] = {}; after(s, dict(b, rel='bro'), b['k']); note(s, 'hx3' if k == 2 else 'hx5', q=b['nm'])
def crown(s, a):
    """生前能做的：定人、帶在身邊、送去外地、請大家發誓、託孤"""
    Z = s['hr']; o = a.get('op'); H = s['n'][0]; need(H['how'] == 'birth' and not s['reg'], 'NOT_HERE'); need('h' + str(o) not in s['lt'], 'ONCE'); c = next((q for q in Z['l'] if q['k'] == a.get('k') and type(a.get('k')) is int), None); p = 1 if F(s)['pay'] else 0; cost = lambda v: (need(s['cash'] >= v, 'NO_CASH'), s.update(cash=s['cash'] - v))
    if o == 'name':
        need(c, 'NO_KIN'); need(Z['nm'] != c['k'], 'SAME_HEIR'); q = next((q for q in Z['l'] if q['k'] == Z['nm']), None); Z['nm'] = c['k']; sons = [q for q in Z['l'] if q['rel'] == 'son']; el = min(sons, key=lambda q: (q['b'], q['k'])) if sons else None
        if q: q['amb'] = min(100, q['amb'] + 26); bump(s, 'legit', -7); note(s, 'name2', p=q['nm'], q=c['nm'])
        else: note(s, 'name', q=c['nm'])
        if el and el is not c: el['amb'] = min(100, el['amb'] + 12); bump(s, 'legit', -2)
    elif o == 'teach': need(c, 'NO_KIN'); need(yr9(s, c) >= 6, 'TOO_YOUNG9'); cost(4 + 4 * p); c['abl'] = min(92, c['abl'] + 4); c['sup'] = min(90, c['sup'] + 5); c['aw'] = 0; note(s, 'teach', q=c['nm'])
    elif o == 'away': need(c, 'NO_KIN'); need(yr9(s, c) >= 12, 'TOO_YOUNG9'); need(not c['aw'], 'SAME'); need(Z['nm'] != c['k'], 'SAME_HEIR'); cost(5 + 7 * p); c.update(aw=1, sup=max(0, c['sup'] - 16), amb=min(100, c['amb'] + 5)); note(s, 'away', q=c['nm'])
    elif o == 'oath': need(Z['nm'] >= 0, 'NO_KIN'); need(s['t'] - Z['ot'] > 12, 'ONCE'); cost(6 + 10 * p); Z['ot'] = s['t']; note(s, 'oath')
    elif o == 'guard': n = node(s, a.get('n')) if type(a.get('n')) is int else None; need(n and n is not H and not n['sh'] and n['how'] != 'all', 'NO_NODE'); need(Z['gd'] != n['i'], 'SAME'); Z['gd'] = n['i']; note(s, 'guard', p=n['h']['nm'])
    else: need(0, 'BAD_OP')
    s['lt'].append('h' + o); return dict(ok=1)
def ledger(s):
    """收多少、付多少。沒有錢就是沒有錢，不會憑空變出來。"""
    f, g, b = F(s), growth(s), s['bk']; rot = sum(n['rot'] for n in s['n']) // len(s['n']); due = g; got = due * min(100, rate(s, 'share')) // 100 * (100 - rot // 3) // 100 + (min(16, rate(s, 'trade') // 8) if 'trade' in s['cap'] else 0) - b.get('coin', 0) // 12 - (s['threat'] - 60 if s['threat'] > 60 else 0) // 3; got = max(0, got if f['pay'] else got // 6); p = pay(s); out = min(p, s['cash'] + got); s['cash'] = clamp(s['cash'] + got - out - (0 if f['pay'] else s['cash'] // 12), 0, 400); s['bud'] = [due, got, p, out]
def world(s):
    f, b, t = F(s), s['bk'], s['t']
    for k in b: d = clamp((s['dem'][k] - s['cap'][k]) * 300 // max(1, s['dem'][k]), 0, 300) - b[k]; b[k] = clamp(b[k] + (d + 4) // 5 if d > 0 else b[k] - (4 - d) // 5, 0, 300)  # 差多少就會堆到多高
    w = roll(s, 61, 'sky', t) - 30; w = -60 if roll(s, 100, 'dry', t) < 5 else w; p = 8 + w // 2 + (((s['dam'] - 50) // 6) if 'water' in b else 0) + ((min(130, rate(s, 'move')) - 100) // 5 if 'move' in b else 0) + ((min(120, rate(s, 'local')) - 100) // 8 if 'local' in b else 0) - (growth(s) - 100) // 12
    hi = 120 + 2 * min(120, rate(s, 'store')) if 'store' in b else 100 if s['form'] == 'band' else 170; x = s['food'] + p - b.get('store', 0) // 14; s['short'] = max(0, -x); s['food'] = clamp(x, 0, hi)
    if 'water' in b: s['dam'] = clamp(s['dam'] - 3 + min(130, rate(s, 'water')) // 25 - (roll(s, 7, 'rain', t) if t % 4 == 2 else 0), 0, 100)
    s['threat'] = clamp(s['threat'] + roll(s, 15, 'th', t) - 7 + (42 - s['threat']) // 10 - (min(140, rate(s, 'war')) - 100) // 20 if 'war' in b else s['threat'], 0, 100)
    gr = max(-6, (1 + s['legit'] // 30 if s['food'] > 25 else -3) - b.get('health', 0) // 40) * max(0, f['max'] - s['ppl']) // f['max']; x = s['ppl'] * abs(gr); d = x // 1000 + int(roll(s, 1000, 'gr', t) < x % 1000); s['ppl'] = max(12, s['ppl'] + (d if gr >= 0 else -d))
    if s['form'] in ('band', 'tribe') and s['legit'] >= 55 and s['food'] >= 40 and roll(s, 100, 'join', t) < 7: d = s['ppl'] * (6 + roll(s, 10, 'jn', t)) // 100; s['ppl'] += d; note(s, 'join', a=d)
    load = [b.get(k, 0) for k in ('judge', 'order', 'labor', 'local', 'share')]; un = 100 - s['bud'][3] * 100 // s['bud'][2] if s['bud'][2] else 0; rot = sum(n['rot'] for n in s['n']) // len(s['n']); tg = 66 - sum(b.values()) // (4 * len(b)) - rot // 4 + (4 if rate(s, 'rite') >= 100 else -6) - (12 if s['food'] < 20 else 0) - un // 6; bump(s, 'legit', cut6(tg - s['legit'])); tg = 12 + sum(load) // 7 + rot // 4 + (30 if s['food'] < 15 else 0) + (50 - s['legit']) // 4; bump(s, 'unrest', cut6(tg - s['unrest']))
    if un > 20 and t % 4 == 0: note(s, 'nopay', a=s['bud'][2], b=s['bud'][3], c=s['bud'][2] - s['bud'][3])
def cut6(d): return d // 6 if d >= 0 else -(-d // 6)
def minds(s, own):
    H = s['n'][0]; w = min(140, rate(s, 'watch')) if 'watch' in s['cap'] else 60; un = 100 - s['bud'][3] * 100 // s['bud'][2] if s['bud'][2] else 0
    for n in s['n']:
        n['real'] = min(100, n['real'] + n['sp'] + (6 if s['win'] else 0)); n['pow'] += cut4(aim(s, n, own) - n['pow']); p = n['h']; p['loy'] = clamp(p['loy'] + cut6(46 + s['legit'] // 6 + (12 if n['how'] == 'pick' else 0) - p['amb'] // 6 - un // 4 - (10 if n['pow'] > H['pow'] else 0) - p['loy']), 0, 100)
        if F(s)['pay']: n['rot'] = clamp(n['rot'] + (1 if s['t'] % 3 == 0 else 0) + un // 34 + (1 if s['t'] - p['at'] > 32 else 0) + s['bk'].get('post', 0) // 80 - w // 60 - (1 if n['how'] == 'lot' and s['t'] % 2 else 0), 0, 95)
        else: n['rot'] = max(0, n['rot'] - 1)
    if s['me'] >= 0: n = node(s, s['me']); r = min(rate(s, k) for k in n['fn']) if n['fn'] else 100; bump(s, 'fav', (3 if r >= 100 else -2) + (1 if H['h']['sus'] < 40 else 0))
    for n in list(s['n']):  # 打仗才有的位子
        if not n['temp']: continue
        if s['threat'] < 34 and s['t'] - n['t'] > 3:
            if n['h']['amb'] > 62 and n['pow'] + 6 >= H['pow']: n['temp'] = 0; note(s, 'stay', p=n['h']['nm'], n=n['nm'])
            else: note(s, 'temp0', n=n['nm']); gone(s, n, H); s['cut'].pop('war', None)
    if s['form'] == 'tribe' and s['threat'] >= 52 and all(n is H for n in hold(s, 'war')): H['fn'] = [k for k in H['fn'] if k != 'war']; n = put(s, 'warlead', '戰時頭領', 0, ['war'], 'skill', 90, 70, temp=1); note(s, 'temp1', p=n['h']['nm'], n=n['nm'])
def cut4(d): return d // 4 if d >= 0 else -(-d // 4)
def shade(s, k):
    q = B['shadow'].get(s['form'], {}).get(k)
    if not q or any(n['k'] == 'sh' + k or n['sh'] and k in n['fn'] for n in s['n']) or len(s['n']) >= 26: return
    n = put(s, 'sh' + k, q[0], -1, [k], 'vote' if k == 'labor' else 'pick', 70, 60, sh=1); n['rot'] = 30; note(s, 'shadow', n=n['nm'], f=k)
def shadows(s):
    """事情堆著沒有人管，就會有人自己去管。"""
    b = s['bk']; H = s['n'][0]
    if b.get('edict', 0) > 70 and all(n is H for n in hold(s, 'edict')): shade(s, 'edict')
    if s['reg'] and s['form'] == 'dynasty' and s['reg'] % 4 == 1: shade(s, 'post')
    if s['win'] and 'labor' in s['wf'] and b.get('labor', 0) > 40: shade(s, 'labor')
    if b.get('law', 0) > 60: shade(s, 'law')
    if s['form'] == 'nation' and s['t'] > 24 and b.get('trade', 0) > 30: shade(s, 'trade')


# ---------- 出事 ----------
def risk(s, k):
    """現在有多容易出這種事：[百分之幾, 多嚴重]。"""
    b = s['bk']; H = s['n'][0]; step = lambda v, a, c: 1 + int(v >= a) + int(v >= c); rot = sum(n['rot'] for n in s['n']) // len(s['n'])
    if k == 'famine': return [100 if s['short'] else 0, step(s['short'], 14, 34)]
    if k == 'flood': return [2 + max(0, 56 - s['dam']) * 3 // 2 if s['t'] % 4 == 2 and 'water' in b else 0, step(62 - s['dam'], 22, 42)]
    if k == 'revolt': return [max(0, s['unrest'] - 50) * 2, step(s['unrest'], 72, 86)]
    if k == 'split': return [max(0, s['unrest'] - 26) * 2, step(s['unrest'], 60, 80)]
    if k == 'raid': r = min(150, rate(s, 'war')); return [max(0, s['threat'] - 54) * 2, 3 if r < 55 else 2 if r < 85 else 1]
    if k == 'feud': return [12 + b['judge'] // 6 if b['judge'] >= 55 else 0, step(b['judge'], 110, 190)]
    if k == 'graft': return [max(0, rot - 34) * 2, step(rot, 50, 66)]
    if k == 'coup': n = bully(s); return [9 + max(0, n['pow'] - H['pow']) if n and s['legit'] < 64 else 0, 2]
    if k == 'secede': n = rebel(s); return [15 if n else 0, 2]
    if k == 'plague': h = b.get('health', 0); return [1 + h // 9, step(h, 60, 140)]
    if k == 'strike': return [14 + b['labor'] // 8 if b['labor'] >= 55 else 0, step(b['labor'], 110, 190)]
    if k == 'run': return [16 + b['coin'] // 8 if b['coin'] >= 60 or s['cash'] == 0 else 0, step(b['coin'], 110, 190)]
    return [22 if b.get('edict', 0) >= 100 else 0, step(b.get('edict', 0), 160, 230)]
def bully(s): H = s['n'][0]; return max((n for n in s['n'][1:] if ('war' in n['fn'] or 'order' in n['fn']) and n['pow'] + 6 >= H['pow'] and n['h']['loy'] < 42 and n['h']['amb'] > 50 and not n['h'].get('me')), key=lambda n: (n['pow'], -n['i']), default=None)
def rebel(s): return min((n for n in s['n'] if n['area'] and n['h']['loy'] < 32 and not n['h'].get('me')), key=lambda n: (n['h']['loy'], n['i']), default=None) if s['ar'] > 1 else None
def strike(s):
    for k in B['cs'][s['form']]:
        p, v = risk(s, k)
        if p > 0 and roll(s, 100, 'cr', k, s['t']) < p:
            C = B['cr'][k]; f = max([x for x in C['fn'] if x in s['bk']] or [fns(s)[0]], key=lambda x: (s['bk'][x], -C['fn'].index(x) if x in C['fn'] else 0)); w = why(s, f); n = bully(s) if k == 'coup' else rebel(s) if k == 'secede' else None
            if n: w = ['STRONG' if k == 'coup' else 'COLD', dict(n=n['nm'], p=n['h']['nm'], head=s['n'][0]['nm'])]
            elif w[0] == 'OK': w = [dict(famine='SKY', flood='SKY', raid='FOE', plague='SICK').get(k, 'LUCK'), {}]
            s['cr'] = dict(k=k, sv=v, f=f, why=w, t=s['t'], use=0, n=n['i'] if n else -1); note(s, 'cr', c=C['n'], why=w, sv=v); return
def choice(s):
    """當家的人自己怎麼選：勤快又心軟的先做事，其他的看運氣。"""
    l = B['cr'][s['cr']['k']]['opt']; p = s['n'][0]['h']; r = roll(s, 100, 'pick', s['t']); return l[0]['k'] if r < 30 + p['abl'] // 2 else l[1]['k'] if r < 82 else l[2]['k']
def face(s, k):
    c = s['cr']; need(c, 'NO_CR'); C = B['cr'][c['k']]; o = next((q for q in C['opt'] if q['k'] == k), None); need(o, 'BAD_ARGS'); e = o['e']; v = c['sv']; z = lambda x: x * (2 + v) // 3 if x >= 0 else -(-x * (2 + v) // 3); H = s['n'][0]; note(s, 'face', c=C['n'], o=o['t'])
    for q in ('food', 'cash', 'legit', 'unrest', 'dam', 'threat'):
        if q in e: s[q] = clamp(s[q] + z(e[q]), 0, 400 if q in ('food', 'cash') else 100)
    if 'ppl' in e: s['ppl'] = max(12, s['ppl'] * (100 + (e['ppl'] if e['ppl'] < -9 else e['ppl'] * v)) // 100)
    if 'rot' in e:
        for n in s['n']: n['rot'] = clamp(n['rot'] + e['rot'], 0, 95)
    if 'loy' in e:
        for n in s['n'][1:]: n['h']['loy'] = clamp(n['h']['loy'] + e['loy'], 0, 100)
    if 'jam' in e: s['bk']['edict'] = max(0, s['bk']['edict'] + e['jam'])
    if 'head' in e: H['h']['b'] += e['head']
    if 'shadow' in e: shade(s, e['shadow'])
    if 'army' in e:
        for n in hold(s, 'war'): n['pow'] = min(100, n['pow'] + 6)
    if 'raid' in e:
        r = min(150, rate(s, 'war')) + roll(s, 41, 'fight', s['t']) - 20 if 'war' in s['cap'] else 40; ok = r >= (s['threat'] + v * 8 if e['raid'] == 2 else s['threat'] - 10); s['threat'] = max(0, s['threat'] - (46 if ok and e['raid'] == 2 else 24)); note(s, 'win' if ok else 'lose')
        if ok:
            bump(s, 'legit', 8 if e['raid'] == 2 else 3)
            for n in hold(s, 'war'): n['pow'] = min(100, n['pow'] + (10 if e['raid'] == 2 else 3))
        else: bump(s, 'legit', -12); s['food'] = max(0, s['food'] - 24); s['ppl'] = max(12, s['ppl'] * (100 - v) // 100)
    if 'hrx' in e: claimx(s, e['hrx'], v)
    if 'coup' in e: rise(s, e['coup'], node(s, c['n']))
    if 'sec' in e: part(s, e['sec'], node(s, c['n']))
    s['win'], s['wf'], s['cr'], s['cool'] = 8, [x for x in C['fn'] if x in s['bk']] or [c['f']], {}, 3; s['rf'] = 0; tot(s)
def might(s, n): return sum((q['st'] * q['h']['loy'] // 100) for q in s['n'][1:] if q is not n and ('war' in q['fn'] or 'order' in q['fn']) and q['h']['loy'] >= 40)
def rise(s, k, n):
    """有人要奪權。"""
    H = s['n'][0]
    if not n: return
    if k == 2 and might(s, n) + roll(s, 60, 'siege', s['t']) >= n['st'] + 10: m = max((q for q in s['n'][1:] if q is not n), key=lambda q: (q['h']['loy'], -q['i'])); note(s, 'coup2', m=m['nm'], p=n['h']['nm']); n['h'] = someone(s, 'pick'); n['pow'] = n['pow'] // 2; return
    if k == 1: n['h']['loy'] = min(90, n['h']['loy'] + 45); n['h']['amb'] = max(10, n['h']['amb'] - 24); n['pow'] = min(100, n['pow'] + 12); 'edict' in s['bk'] and 'edict' not in n['fn'] and len(n['fn']) < 6 and n['fn'].append('edict'); note(s, 'coup1', p=n['h']['nm']); return
    note(s, 'coup3', p=n['h']['nm'], n=H['nm']); p = n['h']; mine = H['h'].get('me'); H['h'] = p; p['loy'] = 80; n['h'] = someone(s, n['how'] if n['how'] != 'birth' else 'pick'); s['reg'] = 0; bump(s, 'legit', -18); bump(s, 'unrest', 8)
    if mine: s['role'] = 'see'; note(s, 'myout')
def part(s, k, n):
    if not n: return
    if k == 1: n['h']['loy'] = min(90, n['h']['loy'] + 46); return
    if k == 2 and might(s, n) + roll(s, 60, 'march', s['t']) >= n['st'] - 20: n['h'] = someone(s, 'pick'); n['h']['loy'] = 78; note(s, 'win'); return
    if k == 2: note(s, 'lose')
    d = s['ppl'] // max(2, s['ar'] + 1); s['ppl'] -= d; note(s, 'gone', n=n['nm'], a=d); gone_area(s, n)
def gone_area(s, n):
    for q in s['n']:
        if q['up'] == n['i']: q['up'] = 0
    drop(s, n); s['ar'] = max(1, s['ar'] - 1); s['p0'] = max(1, s['p0'] * s['ar'] // (s['ar'] + 1))
def fall(s):
    """撐不下去：退回比較簡單的樣子。"""
    s['bad'] = s['bad'] + 1 if s['legit'] <= 6 and s['unrest'] >= 70 else 0
    if s['bad'] < 3: return
    t = B['fall'].get(s['form']); s['bad'] = 0; H = s['n'][0]
    if t:
        a, f, p = F(s)['n'], B['form'][t], H['h']; note(s, 'fall', a=a, b=f['n'])
        for n in s['n'][1:]:
            if n['i'] == s['me']: s['me'] = -1; s['role'] = 'see'; note(s, 'myout')
        s.update(form=t, ft=s['t'], n=[], nn=0, ex=[], bk={k: 0 for k in f['fn']}, cut={}, ar=f.get('ar', 0), reg=0, ppl=min(s['ppl'], f['ppl'] * 5 // 4), p0=f['ppl'], lob={})
        for q in f['o']: put(s, q['k'], q['nm'], q['up'], q['fn'], q['how'], q['st'], 70, kd=q.get('kd', ''), area=q.get('area', 0), fix=q.get('fix', 0), temp=q.get('temp', 0))
        H = s['n'][0]
        if H['how'] != 'all': H['h'] = p
        elif p.get('me'): H['h']['me'] = 1
    s.update(legit=38, unrest=40, food=max(30, s['food']), cr={}, cool=8)
    if not t: mine = H['h'].get('me'); H['h'] = someone(s, H['how']); mine and H['h'].update(me=1)


# ---------- 當家的人不是你的時候 ----------
def ruler(s):
    H = s['n'][0]; p = H['h']; r = F(s)['rule']
    if s['win'] and s['t'] - s['last'] >= 2 and s['rf'] < 2:
        L = sorted(s['wf'], key=lambda k: (-s['bk'].get(k, 0), k)); x = min(s['bk'], key=lambda k: (-s['bk'][k], k)); L += [x] if s['bk'][x] >= 90 and x not in L else []
        for k in L:
            if s['bk'].get(k, 0) < 24 and why(s, k)[0] in ('OK', 'BUSY', 'MANY', 'GROW', 'NEW'): continue
            for a in fix(s, k)[:3]:
                try: ok = plan(s, a)['vote']['ok']
                except V.Rejected: continue
                if ok and reform(s, a, 'ai')['ok']: s['rf'] += 1; return
        if s['t'] - s['stk'] > 12 and max([s['bk'].get(k, 0) for k in s['wf']] or [0]) >= 24: s['stk'] = s['t']; note(s, 'stuck', f=s['wf'][0])
    if s['t'] % 4 != 3 or s['win'] or H['kd'] != 'head' or r == 'bill': return
    l = [n for n in s['n'][1:] if not n['sh'] and not n['area'] and not n['fix'] and not n['temp'] and (p['sus'] >= 90 or {'edict', 'post', 'war', 'order'} & set(n['fn']))]; n = max(l, key=lambda q: (q['pow'], -q['i']), default=None)
    if n and s['t'] - s['whm'] > 20 and p['sus'] >= 58 and n['pow'] * 100 >= H['pow'] * 48 and roll(s, 100, 'whim', s['t']) < 34: s['whm'] = s['t']; note(s, 'whim', p=p['nm'], n=n['nm']); reform(s, dict(op='cut', n=n['i']), 'whim'); return
    for f in ('law', 'trade', 'health', 'labor', 'post', 'watch', 'water', 'road', 'coin', 'store'):  # 能幹的當家人偶爾會先動手
        if f in F(s)['grow'] and f not in fns(s) and p['abl'] >= 66 and growth(s) >= 112 and roll(s, 100, 'fore', f, s['t']) < 5:
            try: reform(s, dict(op='add', fn=[f], up=0, how=next(h for h in ('exam', 'pick', 'skill', 'vote', 'birth') if h in F(s)['hows'])), 'ai')
            except V.Rejected: pass
            return
def urge(s, a):
    """你不是當家的人：去勸他。"""
    H = s['n'][0]; p = H['h']; n = node(s, s['me']); need(n, 'NO_AUTHORITY'); need(s['t'] not in s['lt'], 'ONCE'); q = plan(s, a); mine = hit(s, a).get(n['i'], 0); v = 20 + s['fav'] // 3 + (q['base'] - 38) - (p['sus'] // 3 if mine > 0 else 0) - (14 if hit(s, a).get(0, 0) < 0 else 0); s['lt'].append(s['t']); bump(s, 'fav', -12)
    if v < 50: return dict(ok=0, v=v)
    need(q['vote']['ok'], 'NO_VOTE'); return dict(reform(s, a, 'ai'), v=v)


# ---------- 給畫面看的 ----------
def view(s):
    own = work(s)[2]; f = F(s); H = s['n'][0]; O = orphan(s); N = []
    for n in s['n']:
        l = n['fn'] + (O if n is H else []); N.append(dict(i=n['i'], load=max((s['bk'].get(k, 0) for k in l), default=0), rate=min((s['cap'][k] * 100 // max(1, s['dem'][k]) for k in l), default=100), over=max(0, len(kids(s, n['i'])) - f['span']), kids=len(kids(s, n['i'])), fn=l, age=age(s, n['h'])))
    bad = sorted((k for k in fns(s) if s['bk'][k] >= 20 or s['cap'][k] * 100 < s['dem'][k] * 90), key=lambda k: (-s['bk'][k], s['cap'][k] * 100 // max(1, s['dem'][k]), k)); return dict(n=N, orphan=O, bad=[[k, why(s, k)] for k in bad], next={t: ready(s, t) for t in B['next'].get(s['form'], {})}, risk={k: risk(s, k)[0] for k in B['cs'][s['form']]}, g=growth(s), **(dict(hr=dict(l=[[c['k'], yr9(s, c), claim(s, c)] for c in line9(s)], d=strife(s)[0])) if 'hr' in s else {}))
CMD = ('tick', 'do', 'lobby', 'face', 'urge', 'feed', 'world', 'crown')
def fed(s): return 'w' not in s or s['w']['fed'] >= s['w']['y0'] + s['t'] // 4
class Polity:
    """存檔就是開頭的設定，加上你下過的指令。"""
    def __init__(self, o, rows=()):
        self.o = copy.deepcopy(o) if type(o) is dict else {}; self.s = genesis(self.o); self.rows = []
        for op, a in rows: self.send(op, a)
    def send(self, op, a=None):
        need(op in CMD, 'BAD_OP'); a = a or {}; need(type(a) is dict, 'BAD_ARGS'); s = copy.deepcopy(self.s); r = {}
        if op == 'tick':
            n = a.get('n', 1); need(type(n) is int and 1 <= n <= 40, 'BAD_ARGS'); need(not s['cr'], 'FACE_IT'); k = 0
            need(fed(s), 'NO_FACTS')
            while k < n and not s['cr'] and fed(s):
                quarter(s); k += 1
                if a.get('halt') and any(z[0] == s['t'] and z[1] in HALT for z in s['log']): break
            r = dict(n=k); a = dict(n=k)
        elif op == 'world':
            need('w' in s, 'NO_WORLD'); z = F9.realm(s, a)
            if z: note(s, 'sky', i=z['i'], k=z['k'], food=z['food'], ppl=z['ppl'])
        elif op == 'do': need(s['role'] == 'head', 'NO_AUTHORITY'); need(not s['cr'], 'FACE_IT'); r = reform(s, a, 'me')
        elif op == 'urge': need(s['role'] == 'seat', 'NO_AUTHORITY'); r = urge(s, a)
        elif op == 'lobby':
            need(s['role'] == 'head', 'NO_AUTHORITY'); k = a.get('v'); need(type(k) is str and (k[:1] == 'v' and k[1:].isdigit() and int(k[1:]) < len(B['voter'].get(F(s)['rule'], ())) or k[:1] == 'n' and k[1:].isdigit() and node(s, int(k[1:]))), 'BAD_ARGS'); need(k not in s['lt'], 'ONCE'); c = 4 if not F(s)['pay'] else 14; need(s['cash'] >= c, 'NO_CASH'); s['cash'] -= c; s['lob'][k] = s['lob'].get(k, 0) + 18; s['lt'].append(k)
        elif op == 'crown': need('hr' in s, 'BAD_OP'); need(s['role'] == 'head', 'NO_AUTHORITY'); need(not s['cr'], 'FACE_IT'); r = crown(s, a)
        elif op == 'face': need(s['role'] == 'head', 'NO_AUTHORITY'); face(s, a.get('k'))
        else:  # 天下那邊親自去了一趟
            c = s['cr']; q = a.get('q'); need(c, 'NO_CR'); need(not c['use'], 'USED'); need(B['cr'][c['k']].get('link') == a.get('k') and type(q) is int and 0 <= q <= 100, 'BAD_ARGS'); c['use'] = 1; c['sv'] = max(1, c['sv'] - 1) if q >= 60 else min(3, c['sv'] + 1) if q < 30 else c['sv']; bump(s, 'legit', q // 12); note(s, 'back', o='很順利' if q >= 60 else '不太順利' if q < 30 else '還可以')
        check(s); self.s = s
        if op == 'tick' and self.rows and self.rows[-1][0] == 'tick' and self.rows[-1][1]['n'] + a['n'] <= 40: self.rows[-1] = ['tick', dict(n=self.rows[-1][1]['n'] + a['n'])]
        else: self.rows.append([op, copy.deepcopy(a)])
        return r
    def save(self): return dict(schema=1, o=copy.deepcopy(self.o), rows=copy.deepcopy(self.rows), digest=V.digest(self.s))
    @staticmethod
    def load(d): need(type(d) is dict and d.get('schema') == 1, 'BAD_ARGS'); g = Polity(d['o'], d['rows']); need(V.digest(g.s) == d['digest'], 'SAVE_MISMATCH'); return g
HALT = ('cr', 'whim', 'coup3', 'form', 'fall', 'regent', 'heir2', 'stay', 'shadow', 'cut', 'myout', 'elect', 'temp1', 'take', 'take2', 'vice', 'hx3', 'hx5')
def check(s):
    I = [n['i'] for n in s['n']]; assert len(set(I)) == len(I) and I[0] == 0; F0 = set(fns(s))
    for n in s['n']:
        assert n['up'] == -1 or n['up'] in I, n; assert set(n['fn']) <= F0 and len(set(n['fn'])) == len(n['fn']), n; assert age(s, n['h']) >= 18, n; q, c = n, 0
        while q and q['up'] != -1: q = node(s, q['up']); c += 1; assert c < 40
    assert s['bud'][3] <= s['bud'][2] and s['cash'] >= 0 and s['ppl'] >= 12
def _boot():
    import json, pathlib
    init(json.loads((pathlib.Path(__file__).resolve().parent.parent / 'content/polity/polity.json').read_text('utf-8')))
_boot()

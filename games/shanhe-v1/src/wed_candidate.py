"""婚姻：說親、議聘、成禮、婚後、分開、守寡。照社會、時代、階級走不同的步驟，內容在 content/saga/wed.json。

一門親事是一串步驟（s['wd']），像生產一樣走完才往下過日子。成了家，兩個人的關係記在 s['mr'][妻子]：
lv 情分、rs 她在這個家站得穩不穩、ml 婆媳、dw 嫁妝（算她自己的）、owe 還欠娘家的聘禮、sv 還要替女方家做幾年工。
成家的人都滿十八歲，由 check 把關。JavaScript 版 web/wed_core.js 逐函式對應。
"""
import json
from src import genome_candidate as G, valley_candidate as V
from src import saga_candidate as S
need, clamp, roll = V.need, V.clamp, V.roll
X = json.loads((V.BASE.parent / 'saga' / 'wed.json').read_text('utf-8'))
RICH = ('lord', 'official', 'merchant', 'chief', 'head'); POOR = ('tenant', 'labor', 'hand', 'low', 'bond'); PAIR = {'hard.kind': -8, 'hard.stub': -8, 'bold.wary': -5, 'merry.quiet': 5, 'curi.quiet': 4, 'bold.curi': 5, 'kind.merry': 6, 'kind.quiet': 5, 'kind.wary': 4}


# ---------- 說親 ----------
def rank(s, c): return S.CHAIN[s['so']].index(c)
def way_of(s, p):
    a = s['p'][p]; k = X['map'][s['so']][s['era']][s['cls']]
    if (a.get('last') or a.get('ex')) and s['so'] in ('farm', 'town') and s['era'] not in ('stone', 'now') and k != 'given': return 'again'
    if k == 'trade' and s['so'] == 'farm' and (a['ed'] >= 1 or p != s['who'] and roll(s, 100, 'mod', p) < 40): return 'civil'
    return k
def suits(x, y): return 6 if x == y else PAIR.get('.'.join(sorted((x, y))), 0)
def cand(s, p, tag, skip=()):
    """媒人口中的人，和真的那個人。"""
    c = S.mate(s, s['p'][p]['sx'], S.yr(s, p), tag, skip); r = roll(s, 100, 'mhid', tag); h = '' if r < 58 else 'ill' if r < 66 else 'owe' if r < 74 else 'heart' if r < 83 else 'temper' if r < 92 else 'age'
    if h == 'age' and c['y'] > 56: h = ''
    c.update(hid=h, bro=int(roll(s, 100, 'mbro', tag) < 60), say=min(95, c['v'] + roll(s, 15, 'msay', tag)), ts=c['tr'])
    if h == 'temper': c['tr'] = 'hard'; c['ts'] = 'stub'
    return c
def start(s, p):
    me = int(p == s['who']); k = way_of(s, p); w = X['way'][k]; c = []
    for j in range(w['n']): c.append(cand(s, p, f"{s['t']}-{p}-{j}", [z['nm'] for z in c]))
    s['wd'] = dict(p=p, me=me, way=k, steps=list(w['steps'] if me else w['sub']), n=0, c=c, q=-1, off=[], a=60, h=0, o=0, f=50, s=45, ml=50, ask=0, paid=0, dw=0, land=0, owe=0, sv=0 if k == 'camp' and s['p'][p]['sx'] == 'f' else w['sv'], live=w['live'], met=w['own'], tru=0, dig=0, mo=0, keep=0, kid=0, lent=0); s['seen'][f'{p}.wd'] = s['t']; s['flag'].pop('alone', 0) if me else None
    S.note(s, 'wdgo', p, way=k)
    if k == 'given': pick(s, 0)
def step(s): z = s['wd']; return z['steps'][z['n']]
def price(s, c):
    """對方開口的數目：看女方是什麼人家、本事、年紀，還有今年的收成。荒年的聘禮比較低。"""
    z = s['wd']; W = X['way'][z['way']]['price']; a = s['p'][z['p']]; girl = a['sx'] == 'f'; b = W.get(s['cls'] if girl else c['cls'], max(W.values()))
    if not b: return 0
    v = max(a['sk'].values()) if girl else c['say']; y = S.yr(s, z['p']) if girl else c['y']; return max(1, b * (100 + (v - 55) // 2 - (15 if y >= (40 if s['era'] == 'now' else 28) else 0)) // 100 * (72, 86, 100, 106)[s['luck']] // 100)
def pick(s, j):
    z = s['wd']; c = z['c'][j]; a = s['p'][z['p']]; g = f"{s['t']}-{z['p']}-{j}"; z['q'] = j; t = a['tr'][0] if a['tr'] else 'kind'; own = 14 if z['met'] else 0
    v = 52 + (rank(s, c['cls']) - rank(s, s['cls'])) * 11 + clamp(s['name'] // 3, -12, 12) + (max(a['sk'].values()) - 45) // 5 + roll(s, 11, 'ma', g) - 5
    if S.inks(s) and len(a['mk']) < 2: v -= 18
    if 'brand' in a['mk']: v -= 12
    if S.yr(s, z['p']) >= (40 if s['era'] == 'now' else 30): v -= 8
    if s['era'] == 'song' and a['sx'] == 'f' and s['cls'] in RICH and 'feet' not in a['sc']: v -= 8
    z['a'] = 70 if z['way'] == 'given' else clamp(v, 5, 95); z['h'] = clamp(30 + roll(s, 31, 'mh', g) + suits(t, c['tr']) + own, 0, 100); z['o'] = clamp(30 + roll(s, 31, 'mo2', g) + suits(t, c['tr']) + own - (24 if c['hid'] == 'heart' else 0), 0, 100); z['ask'] = price(s, c)
def end(s, how, **d): z = s['wd']; S.note(s, 'wdend', z['p'], how=how, x=z['c'][z['q']]['nm'] if z['q'] >= 0 else '', me=z['me'], way=z['way']); s['wd'] = {}
def back(s, how):
    """這一家不談了：還有別家就回頭再看，沒有就算了。"""
    z = s['wd']; z['off'].append(z['q']); nm = z['c'][z['q']]['nm']
    if z['way'] == 'given': z['c'].append(cand(s, z['p'], f"{s['t']}-{z['p']}-g{len(z['c'])}", [c['nm'] for c in z['c']])); S.note(s, 'wdback', z['p'], how=how, x=nm); pick(s, len(z['c']) - 1); z['n'] = 0; return
    if len(z['off']) >= len(z['c']) or z['paid']: end(s, how); return
    S.note(s, 'wdback', z['p'], how=how, x=nm); z.update(n=0, q=-1, a=60, h=0, o=0, ask=0, met=X['way'][z['way']]['own'], tru=0)


# ---------- 一步一步 ----------
def sis(s): p = s['wd']['p']; return next((q for q in S.sibs(s, p) if S.here(s, q) and s['p'][q]['sx'] == 'f' and S.yr(s, q) >= 18 and not s['p'][q]['sp']), '')
def test(s, c):
    """婚事和婚後才用得到的條件。"""
    k = c[0]; z = s['wd']
    if k == 'ws': return s['p'][z['p']]['sx'] == c[1]
    if k == 'wsub': return z['me'] == 1 - c[1]
    if k == 'afford': return s['goods'] >= z['ask']
    if k == 'short': return s['goods'] < z['ask']
    if k == 'half': return s['goods'] * 2 >= z['ask']
    if k == 'nobro': return not z['c'][z['q']]['bro']
    if k == 'sis': return bool(sis(s))
    if k in ('dower', 'nodower'): return (s['so'] in ('farm', 'town') and s['era'] != 'stone') == (k == 'dower')
    if k == 'rich': return s['cls'] in RICH or s['goods'] >= z['ask']
    w = s['who']; a = s['p'][w]; m = cur(s)
    if k == 'haskid': return any(S.here(s, q) for q in S.kids(s, w))
    if k == 'hasgirl': return any(S.here(s, q) and s['p'][q]['sx'] == 'f' for q in S.kids(s, w))
    if k == 'son': return S.cmp(sum(1 for q in S.kids(s, w) if S.alive(s, q) and s['p'][q]['sx'] == 'm'), c[1], c[2])
    if k == 'homekin': return bool(natal(s, w))
    if k == 'dwx': return S.cmp(s.get('dwx', 0), c[1], c[2])
    if k == 'nat': return bool(s['nat']) == bool(c[1])
    if k == 'kidself': return s['so'] in ('forage', 'tribe', 'herd') or s['era'] in ('clean', 'now')
    if k == 'widowed': l = a.get('last', ''); return bool(l) and not a['sp'] and s['p'][l]['at'] == 'dead' and s['t'] - s['p'][l]['dt'] <= c[1]
    if m is None: return False
    if k == 'wseize': return m['way'] == 'seize'
    if k == 'oweok': return s['goods'] >= m['owe']
    if k in ('lv', 'rs', 'ml', 'dw', 'owe', 'sv'): return S.cmp(m[k], c[1], c[2])
    if k == 'wyrs': return S.cmp((s['t'] - m['t']) // 4, c[1], c[2])
    if k == 'inlaw': h = s['p'][hus(s, w)]; return bool(h['ma']) and S.here(s, h['ma'])
    if k == 'moved': return a['sx'] == 'f' and m['live'] == 'his' and bool(s['nat'])
    if k == 'live': return m['live'] in c[1:]
    if k == 'safe': return bool(safe(s)) == bool(c[1])
    if k == 'conc': return any(s['p'][q].get('co') == hus(s, w) and S.here(s, q) for q in s['p']) == bool(c[1])
    if k == 'due': return m['due'] == 1
    if k == 'up0': return rank(s, s['cls']) < rank(s, m['c0']) if m['c0'] in S.CHAIN[s['so']] else False
    if k == 'hid': return m['hid'] == c[1]
    if k == 'keep': return m['keep'] == c[1]
    raise KeyError(k)
def opts(s):
    z = s['wd']; k = step(s)
    if k == 'pick': return [dict(k=str(j), t='', e=[]) for j in range(len(z['c'])) if j not in z['off']] + ([dict(k='dig', t='', e=[], g='s')] if not z['dig'] else []) + [dict(k='no', t='', e=[])]
    return [o for o in X['step'][k]['opts'] if all(S.test(s, c) for c in o.get('if', []))]
def choose(s, k):
    z = s['wd']; o = next((o for o in opts(s) if o['k'] == k), None); need(o is not None, 'BAD_ARGS'); st = step(s); p = z['p']; key = f"w{s['t']}.{p}.{st}.{len(z['off'])}"; r = 1; q = z['q']
    if st == 'pick':
        if k == 'no': end(s, 'no'); return dict(st=st, o=k, r=1, x=p, q=-1)
        if k == 'dig':  # 託人去打聽
            z['dig'] = 1; s['food'] = max(0, s['food'] - 6); r = int(roll(s, 100, 'dig', key) < clamp(56 + (s['p'][s['who']]['sk']['talk'] - 30) // 3, 30, 92)); z['tru'] = r; return dict(st=st, o=k, r=r, x=p, q=-1)
        tru = z['tru']; pick(s, int(k)); z['tru'] = tru; z['mo'] += X['step'][st]['mo']; z['n'] += 1; s['log'].append([s['t'], 'wdid', p, dict(st=st, o=k, r=1, x=z['c'][int(k)]['nm'])]); return dict(st=st, o=k, r=1, x=p, q=int(k))
    s['log'].append([s['t'], 'wdid', p, dict(st=st, o=k, r=1, x=z['c'][q]['nm'])]); rec = s['log'][-1][3]; z['mo'] += X['step'][st]['mo']; z['go'] = ''
    S.apply(s, o['e'], '', key)
    if 'p' in o: r = int(roll(s, 100, 'wodds', key) < S.odds(s, o)); rec['r'] = r; S.apply(s, o['ok'] if r else o['no'], '', key + 'z')
    how = z.pop('go', '')
    if how == 'end': end(s, 'quit')
    elif how == 'back': back(s, 'self')
    elif z['a'] < 24 and z['way'] != 'given' and not z['paid']: back(s, 'they')
    if s['wd'] and s['wd'] is z and how != 'back' and z['q'] == q:
        z['n'] += 1
        if z['n'] >= len(z['steps']): marry(s)
        elif step(s) == 'price' and z['a'] < 42 and not X['way'][z['way']]['own']: back(s, 'they')  # 談到聘禮以前，對方先說不
    return dict(st=st, o=k, r=r, x=p, q=q)
def prefer(s, pol):
    z = s['wd']; l = opts(s)
    if step(s) == 'pick':
        if pol == 's' and not z['dig']: return 'dig'
        def f(o): c = z['c'][int(o['k'])]; return (c['say'] + (14 if c['cls'] == s['cls'] else 0) - rank(s, c['cls']) * (10 if pol == 'r' else 0) - (30 if z['tru'] and c['hid'] else 0), -int(o['k']))
        return max((o for o in l if o['k'].isdigit()), key=f)['k']
    if step(s) == 'price' and pol == 'c' and any(o['k'] == 'join' for o in l) and roll(s, 100, 'pj', s['t'], z['p']) < 45: return 'join'
    for g in (pol, 'c', 's', 'r'):
        for o in l:
            if o.get('g') == g: return o['k']
    return l[0]['k']
def auto(s, pol='c'):
    n = 0
    while s['wd'] and n < 60: choose(s, prefer(s, pol)); n += 1
    if s['wd']: end(s, 'no')


# ---------- 效果 ----------
def op(s, z, key, x=''):
    k = z[0]; n = z[-1]; w = s['wd']; W = s['who']
    if k == 'w': f = z[1]; w[f] = max(0, w[f] + n) if f in ('dw', 'mo') else clamp(w[f] + n, 0, 100); return
    if k == 'wmet': w['met'] = 1; return
    if k == 'wtruth': w['tru'] = 1; return
    if k in ('wback', 'wend'): w['go'] = k[1:]; return
    if k in ('wpay', 'wloan', 'wpart', 'wkin') and s['p'][w['p']]['sx'] == 'm' and s['so'] in ('farm', 'town') and s['era'] != 'stone': c = w['c'][w['q']]['cls']; w['dw'] += w['ask'] * (120 if c in RICH else 25 if c in POOR else 60) // 100  # 女方回的嫁妝：有錢人家回得比聘禮多，窮人家回得少
    if k == 'wpay': w['paid'] = w['ask'] * n // 100; s['goods'] = max(0, s['goods'] - w['paid']); return
    if k == 'wloan': w['lent'] = max(0, w['ask'] - s['goods']); s['goods'] = 0; w['paid'] = w['ask']; s['flag']['debt'] = min(9, s['flag'].get('debt', 0) + 2); return
    if k == 'wpart': h = (w['ask'] + 1) // 2; w['paid'] = h; w['owe'] = w['ask'] - h; s['goods'] = max(0, s['goods'] - h); return
    if k == 'wkin': w['paid'] = w['ask']; s['goods'] = max(0, s['goods'] - w['ask']); return
    if k == 'wwork': w['sv'] = clamp((w['ask'] + 4) // 5, 1, 5); return
    if k == 'wjoin': w['live'] = 'hers'; w['ask'] = 0; w['steps'] = w['steps'][:w['n'] + 1] + ['enter']; return
    if k == 'wswap': q = sis(s); s['p'][q]['at'] = 'away'; S.hist(s, q, 'wedout', way='swap'); S.note(s, 'wedout', q); return
    if k == 'wtake': s['goods'] += w['ask'] * n // 100; return
    if k == 'wdow': w['dw'] += w['ask'] * n // 100; return
    if k == 'wadd': s['goods'] = max(0, s['goods'] - w['ask'] * n // 100); return
    if k == 'wland': w['land'] = 1; return
    if k == 'wkeep': w['keep'] = 1; return
    if k == 'wkid': w['kid'] = 1; return
    if k == 'wlove': c = cand(s, w['p'], f"{s['t']}-{w['p']}-love", [c['nm'] for c in w['c']]); c['hid'] = ''; w['c'][w['q']] = c; w.update(h=78, o=78, met=1, tru=1); return
    m = cur(s)
    if k in ('lv', 'rs', 'ml'):
        if m: m[k] = clamp(m[k] + n, 0, 100)
    elif k in ('dw', 'owe'):
        if m: m[k] = max(0, m[k] + n)
    elif k == 'oweall':
        if m: s['goods'] = max(0, s['goods'] - m['owe']); m['owe'] = 0
    elif k == 'part': part(s, z[1])
    elif k == 'svend': svend(s, z[1])
    elif k == 'seek': s['flag'].pop('alone', 0); start(s, W) if not s['p'][W]['sp'] and not s['over'] else None
    elif k == 'conc': concubine(s, key)
    elif k == 'adopt': adopt(s, key)
    elif k == 'levir': levir(s, key)
    elif k == 'zhao': zhao(s, key)
    elif k == 'kidgo':
        if x in s['p'] and not s['p'][x]['sp']: start(s, x)
    elif k == 'kidfree': free(s, x)
    elif k == 'pawn': pawn(s, n)
    elif k == 'seize': seize(s, key)
    elif k == 'unseize': part(s, 'back'); kids_in(s)
    elif k == 'kidsin': kids_in(s)
    else: raise KeyError(k)


# ---------- 成家 ----------
def hus(s, p): a = s['p'][p]; return p if a['sx'] == 'm' else a['sp']
def wife(s, p): a = s['p'][p]; return p if a['sx'] == 'f' else a['sp']
def of(s, p): return s['mr'].get(wife(s, p)) if s['p'][p]['sp'] else None
def cur(s): return of(s, s['who']) if s['who'] else None
def record(s, h, w, **d):
    s['mr'][w] = {**dict(way='plain', t=s['t'], lv=50, rs=50, ml=50, dw=0, land=0, bp=0, owe=0, sv=0, due=0, live='his', c0=s['cls'], keep=0, mourn=0, hid='', old=1, end='', te=0), **d}; return s['mr'][w]
def link(s, a, b, **d): s['p'][a]['sp'] = b; s['p'][b]['sp'] = a; h, w = (a, b) if s['p'][a]['sx'] == 'm' else (b, a); return record(s, h, w, **d)
def natal(s, p):
    """娘家（或本家）還在的大人和沒成家的弟妹。"""
    a = s['p'][p]; return [q for q in s['p'] if s['p'][q]['at'] == 'away' and (q in (a['ma'], a['pa']) or q in S.sibs(s, p) and not s['p'][q]['sp'] and S.yr(s, q) < 18)] if any(x and S.alive(s, x) for x in (a['ma'], a['pa'])) else []
def leave_home(s, p, cls, kid=1):
    """搬到對方家：原來的人留在原來的地方。"""
    s['nat'] = dict(cls=s['cls']); K = S.kids(s, p) if kid else []
    for x in S.home(s):
        if x != p and x not in K: s['p'][x]['at'] = 'away'
    s['cls'] = cls; c = S.cl(s); s['food'] = c['food'] * 7 // 10; s['goods'] = c['goods'] * 7 // 10
def elders(s, i, y, n, tag):
    for j in range(n): v = clamp(y + 20 + roll(s, 9, 'iny', tag, j), 40, 68); g = S.adult(s, S.person(s, 'fm'[j], s['t'] - 4 * v, G.encode(S.founder(s, f'inlaw-{tag}-{j}'))), v); s['p'][i]['ma' if j == 0 else 'pa'] = g
def marry(s):
    z = s['wd']; s['wd'] = {}; p = z['p']; q = dict(z['c'][z['q']]); a = s['p'][p]; h = q['hid']; q['y'] += 3 if h == 'age' else 0; girl = a['sx'] == 'f'; live = z['live']; me = z['me']; move = 0
    info = dict(way=z['way'], lv=clamp((z['h'] + z['o']) // 2 + 6 - (12 if h in ('heart', 'temper') else 0), 8, 92), rs=clamp(z['s'] + min(20, z['dw'] // 3), 5, 95), ml=clamp(z['ml'] + (z['a'] - 50) // 5, 5, 95), dw=z['dw'], land=z['land'], bp=z['paid'], owe=z['owe'], sv=z['sv'], live=live, keep=z['keep'], hid=h, old=q['old'])
    if not me:
        first = not any(s['p'][x]['sp'] for x in S.kids(s, s['who']) if S.here(s, x)); stay = first and (not girl or live == 'hers' or S.soc(s)['ways'] != 'pa') and S.yr(s, s['who']) >= 36
        if stay: i = S.bring(s, q); link(s, p, i, **info, c0=s['cls']); S.hist(s, p, 'wed', x=i, move=0, way=z['way']); S.note(s, 'joined', p, x=i, way=z['way'])
        else: a['at'] = 'away'; a['out'] = q['nm']; S.hist(s, p, 'wedout', way=z['way']); S.note(s, 'wedout', p, way=z['way'], y=q['nm'])
        S.up(s, p, 'st', -8); s['name'] = clamp(s['name'] + (z['f'] - 50) // 8, -50, 100); return
    if girl and live == 'his' or not girl and live == 'hers': move = 1; leave_home(s, p, q['cls'], not girl or z['way'] != 'again' or z['kid'])
    elif live == 'own':
        o = [x for x in S.sibs(s, p) if S.here(s, x) and S.yr(s, x) >= 10]
        if o:
            for x in S.home(s):
                if x != p and x not in S.kids(s, p): s['p'][x]['at'] = 'away'
            s['food'] = max(20, s['food'] // 2); s['goods'] = s['goods'] * 2 // 3
        if girl and s['so'] == 'town': s['cls'] = q['cls']
    i = S.bring(s, q); link(s, p, i, **info, c0=s['cls']); a['nx'] = s['t'] + 1; S.hist(s, p, 'wed', x=i, move=move, way=z['way']); S.note(s, 'wed', p, x=i, move=move, way=z['way'], mo=z['mo']); S.up(s, p, 'st', -12); s['flag'].pop('alone', 0)
    if h == 'ill': S.up(s, i, 'hp', -28)
    elif h == 'owe': s['goods'] = max(0, s['goods'] - 5)
    if h and not z['tru']: S.note(s, 'truth', i, h=h)
    if move:
        s['name'] = s['name'] // 2
        elders(s, i, q['y'], max(1, q['old']) if live == 'hers' else q['old'], i)
    s['name'] = clamp(s['name'] + (z['f'] - 50) // 6, -50, 100)


# ---------- 婚後 ----------
def safe(s):
    """三不去：替公婆守過孝、一起窮過後來富貴、沒有娘家可以回。回傳是哪一條。"""
    w = s['who']; m = cur(s)
    if not m: return ''
    if m['mourn']: return 'mourn'
    if m['c0'] in S.CHAIN[s['so']] and rank(s, s['cls']) < rank(s, m['c0']): return 'poor'
    if s['p'][w]['sx'] == 'f' and s['nat'] and not natal(s, w): return 'none'
    if s['p'][w]['sx'] == 'm' and not m['old']: return 'none'
    return ''
def year(s):
    """每年：情分慢慢變，做工抵聘禮的年數一年一年少。"""
    if s['flag'].get('pawn'):
        s['flag']['pawn'] -= 1
        if not s['flag']['pawn']: unpawn(s, 1)
    m = cur(s)
    if not m: return
    w = s['who']; a = s['p'][w]; b = s['p'][a['sp']]; t = suits(a['tr'][0] if a['tr'] else 'kind', b['tr'][0] if b['tr'] else 'kind'); base = 40 + roll(s, 37, 'fit', hus(s, w), wife(s, w)) + t * 2 - (14 if m['hid'] in ('heart', 'temper') else 0); d = roll(s, 11, 'lvy', s['t']) - 5 + (base - m['lv']) // 6 - (3 if a['st'] >= 75 else 0); m['lv'] = clamp(m['lv'] + d, 0, 100)  # 合不合得來是兩個人本來的事，日子只是讓它慢慢露出來
    m['rs'] = clamp(m['rs'] + (2 if m['rs'] < 62 else -1 if m['rs'] > 86 else 0), 0, 100)
    if m['lv'] >= 70: S.up(s, w, 'st', -4); S.up(s, a['sp'], 'st', -4)
    elif m['lv'] < 28: S.up(s, w, 'st', 5); S.up(s, a['sp'], 'st', 5)
    if m['land']: s['food'] += 8
    if m['sv'] > 0:
        m['sv'] -= 1
        if not m['sv']: m['due'] = 1
def died(s, p):
    for k, m in s['mr'].items():
        if m['end']: continue
        if k == p or s['p'][k].get('last') == p and not s['p'][k]['sp']: m['end'] = 'dead'; m['te'] = s['t']; s['dwx'] = m['dw'] if s['who'] == k else s.get('dwx', 0)
        h = s['p'][k]['sp']
        if h and p in (s['p'][h]['ma'], s['p'][h]['pa']) and s['p'][p]['at'] == 'dead' and S.here(s, k): m['mourn'] = 1
def bore(s, m, kid):
    r = s['mr'].get(m)
    if r and not r['end']: boy = s['p'][kid]['sx'] == 'm' and s['so'] in ('farm', 'town'); r['rs'] = clamp(r['rs'] + (10 if boy else 4), 0, 100); r['lv'] = clamp(r['lv'] + 3, 0, 100)
def go_natal(s, p):
    N = natal(s, p); c = s['nat'].get('cls', s['cls'])
    for x in S.home(s):
        if x != p: s['p'][x]['at'] = 'away'
    for x in N: s['p'][x]['at'] = 'home'
    s['cls'] = c if c in S.B['cls'][s['so']][s['era']] else s['cls']; q = S.cl(s); s['food'] = q['food'] * 6 // 10; s['goods'] = q['goods'] * 3 // 10; s['nat'] = {}
def part(s, how):
    """分開。how：her 女方回去、mut 兩個人說好、sold 被主人賣走、dead 守寡以後回娘家。"""
    w = s['who']; a = s['p'][w]; o = a['sp']
    if how == 'dead':
        dw = s.get('dwx', 0); go_natal(s, w); s['goods'] += dw; s['dwx'] = 0; S.note(s, 'gohome', w); return
    if not o: return
    m = cur(s); b = s['p'][o]; a['sp'] = b['sp'] = ''; a['ex'] = o; b['ex'] = w; moved = bool(s['nat'])
    if m: m['end'] = how; m['te'] = s['t']
    S.hist(s, w, 'part', x=o, how=how); S.note(s, 'parted', w, x=o, how=how); dw = m['dw'] if m else 0
    if how != 'sold' and moved and (a['sx'] == 'f') == (m['live'] == 'his' if m else True):
        go_natal(s, w)
        if a['sx'] == 'f': s['goods'] += dw
    else:
        b['at'] = 'away'; b['pg'] = -1
        for q in S.kids(s, w):
            if s['so'] == 'forage' and a['sx'] == 'm' and S.here(s, q) and S.yr(s, q) < 6: s['p'][q]['at'] = 'away'
        if b['ma'] and S.here(s, b['ma']) and b['ma'] not in (a['ma'], a['pa']) and a['sx'] == 'f' and not moved:
            for q in (b['ma'], b['pa']):
                if q and S.here(s, q): s['p'][q]['at'] = 'away'
    S.up(s, w, 'st', 10); s['seen'][f'{w}.wd'] = s['t']
def svend(s, to):
    """替女方家做完工：留下，或帶人回自己家。女方家照規矩備好東西送他們走。"""
    m = cur(s); w = s['who']; a = s['p'][w]
    if not m: return
    m['due'] = 0; m['sv'] = 0; gift = max(2, S.cl(s)['goods'] // 4)
    if to == 'stay' or m['way'] != 'elope': m['lv'] = clamp(m['lv'] + 4, 0, 100); return
    if a['sx'] == 'm':
        keep = S.kids(s, w) + [w, a['sp']]; N = natal(s, w)
        for x in S.home(s):
            if x not in keep: s['p'][x]['at'] = 'away'
        for x in N: s['p'][x]['at'] = 'home'
        s['cls'] = s['nat'].get('cls', s['cls']); s['nat'] = {}
    else: leave_home(s, w, s['cls']); s['p'][a['sp']]['at'] = 'home'; elders(s, a['sp'], S.yr(s, a['sp']), m['old'], a['sp'])
    s['goods'] += gift; m['dw'] += gift; m['live'] = 'his'; S.note(s, 'sentoff', w, n=gift)
def concubine(s, key):
    w = s['who']; h = hus(s, w)
    if not h: return
    i = S.bring(s, S.mate(s, 'm', min(30, S.yr(s, h)), 'co-' + key)); a = s['p'][i]; a['b'] = max(a['b'], s['t'] - 4 * 28); a['co'] = h; a['nx'] = s['t'] + 1; S.note(s, 'conc', i)
def adopt(s, key):
    w = s['who']; h = hus(s, w); f = wife(s, w); i = S.person(s, 'm', s['t'] - 8 - roll(s, 16, 'ady', key), G.encode(S.founder(s, 'adopt-' + key))); q = s['p'][i]; q.update(ma=f, pa=h, ad=1, nd=1, wn=1); q['nm'] = S.pick_name(s, i); S.note(s, 'adopt', i)
def levir(s, key):
    """夫家的弟弟接過去。兩個人都是大人。"""
    w = s['who']; a = s['p'][w]
    if a['sp'] or a['sx'] != 'f': return
    y = clamp(S.yr(s, w) - 6 + roll(s, 10, 'lvr', key), 18, 60); q = S.mate(s, 'f', y, 'lev-' + key); q['y'] = y; old = s['mr'].get(w, {}); i = S.bring(s, q); f = a.get('last', '')
    if f in s['p']: s['p'][i]['ma'], s['p'][i]['pa'] = s['p'][f]['ma'], s['p'][f]['pa']
    link(s, w, i, way='levir', lv=30 + roll(s, 24, 'lvl', key), rs=clamp(old.get('rs', 50), 30, 95), ml=old.get('ml', 50), dw=old.get('dw', 0), c0=s['cls'], live='his'); s['goods'] += 4; a['nx'] = s['t'] + 2; S.hist(s, w, 'wed', x=i, move=0, way='levir'); S.note(s, 'wed', w, x=i, move=0, way='levir', mo=0)
def pawn(s, n):
    """典妻：立一張紙，妻子到別人家住幾年。跟著丈夫的話，她離開這個家；跟著她的話，她做的事都算別人家的。"""
    w = s['who']; a = s['p'][w]
    if not a['sp']: return
    s['flag']['pawn'] = n; f = wife(s, w); S.hist(s, f, 'pawn', y=n); S.note(s, 'pawn', f, y=n); s['p'][f]['pg'] = -1
    if f != w: s['p'][f]['at'] = 'away'
def unpawn(s, back):
    if 'pawn' not in s['flag']: return
    s['flag'].pop('pawn'); w = s['who']; a = s['p'][w]; f = a['sp'] if a['sx'] == 'm' else w
    if f and f in s['p'] and s['p'][f]['at'] == 'away': s['p'][f]['at'] = 'home'
    if back and a['sp']: s['flag']['pawnb'] = 1; S.note(s, 'pawnback', f); s['p'][f]['nx'] = s['t'] + 4
def kids_in(s):
    for q in S.kids(s, s['who']):
        if s['p'][q]['at'] == 'away' and not s['p'][q]['sp'] and S.yr(s, q) < 18: s['p'][q]['at'] = 'home'
def seize(s, key):
    """守寡的人被搶走：孩子留在原來的家。兩個人都是大人。"""
    w = s['who']; a = s['p'][w]
    if a['sp']: return
    q = S.mate(s, a['sx'], S.yr(s, w) + 6, 'sz-' + key); leave_home(s, w, 'tenant' if s['so'] == 'farm' else s['cls'], 0); i = S.bring(s, q); link(s, w, i, way='seize', lv=8 + roll(s, 10, 'szl', key), rs=18, ml=30, c0=s['cls'], live='his'); a['nx'] = s['t'] + 6; S.hist(s, w, 'wed', x=i, move=1, way='seize'); S.note(s, 'wed', w, x=i, move=1, way='seize', mo=0)
def zhao(s, key):
    """招一個人進門：房子、田和孩子都留著。"""
    w = s['who']; a = s['p'][w]
    if a['sp']: return
    q = S.mate(s, a['sx'], S.yr(s, w), 'zh-' + key); i = S.bring(s, q); old = s['mr'].get(w, {}); link(s, w, i, way='door', lv=34 + roll(s, 26, 'zhl', key), rs=70, dw=old.get('dw', 0), c0=s['cls'], live='hers'); a['nx'] = s['t'] + 1; S.hist(s, w, 'wed', x=i, move=0, way='door'); S.note(s, 'wed', w, x=i, move=0, way='door', mo=0)
def free(s, x):
    """孩子自己找到的人。"""
    if x not in s['p'] or s['p'][x]['sp']: return
    start(s, x); z = s['wd']
    if z['q'] < 0: pick(s, max(range(len(z['c'])), key=lambda j: (suits(s['p'][x]['tr'][0] if s['p'][x]['tr'] else 'kind', z['c'][j]['tr']), -j)))
    z.update(h=76, o=76, met=1, paid=min(s['goods'], z['ask'] // 3)); s['goods'] -= z['paid'] if s['p'][x]['sx'] == 'm' else 0; marry(s)
def ensure(s, p):
    a = s['p'][p]
    if a['sp'] and a['sp'] in s['p'] and not of(s, p): link(s, p, a['sp'], way=X['map'][s['so']][s['era']][s['cls']], t=s['t'] - 8, live='his' if S.soc(s)['ways'] == 'pa' else 'own')
def sure(s, p):
    """這一年會不會有人來說親（百分比）。窮、沒有爸媽張羅、身體有殘、年紀大，都比較少人來。"""
    a = s['p'][p]; y = S.yr(s, p); m = a['sx'] == 'm'; c = 56 if not m else 33; k = 14
    if y < S.ripe(s, a['sx']): return 0  # 還沒有到這個時代成家的年紀
    if m and s['cls'] in POOR: c = 27; k = 27
    elif m and s['cls'] in RICH: c = 46; k = 7
    if s['era'] == 'now': c, k = (13, 26) if m and s['cls'] in POOR else (18, 15) if m else (21, 15)  # 很多人一個人過
    if (m or s['era'] == 'now') and roll(s, 100, 'lot', p) < k and s['so'] != 'forage': c = c * 14 // 100  # 兄弟多、分不到田、沒有人願意替他開口
    if m and s['so'] in ('farm', 'town', 'herd'):
        if not any(x and S.alive(s, x) for x in (a['ma'], a['pa'])): c = c * 70 // 100
        if any(x in a['sc'] for x in ('limp', 'hand')) or 'brand' in a['mk']: c = c * 60 // 100
    if y >= (39 if s['era'] == 'now' else 30): c = c * (45 if m and s['cls'] in POOR else 65) // 100
    if (a.get('last') or a.get('ex')) and not m and s['so'] in ('farm', 'town'): c = c * (30 if s['cls'] in RICH and s['era'] == 'song' else 60) // 100
    if S.inks(s) and len(a['mk']) < 2: c = c // 3
    return c
def view(s):
    z = s['wd']; k = step(s); c = z['c'][z['q']] if z['q'] >= 0 else {}; return dict(k=k, p=z['p'], o=[[o['k'], S.odds(s, o) if 'p' in o else -1] for o in opts(s)], h=z['h'] if z['met'] and c else -1, w=z['o'] if z['met'] and c else -1, hid=(c['hid'] or 'ok') if z['tru'] and c else '', sis=sis(s))

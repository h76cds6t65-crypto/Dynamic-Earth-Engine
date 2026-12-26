"""世界落到一個人身上：地圖上這一年的事，怎麼進到「一輩子」「誰說了算」「河谷一年」。

地圖一年一年把事實餵進來（feed）。還沒過的年不餵，所以這一份狀態裡不會有很久以後的事。
死亡率用地圖上那一場災在那一縣的死亡率，不另外抽一場；一個人只死一次，一場災在一家只算一次（E053、E148、E163）。
JavaScript 版 web/fate_core.js 逐函式對應。S 是 saga_candidate，由它在載入時交進來。
"""
import json
from src import valley_candidate as V
C = json.loads((V.BASE.parent / 'world' / 'world.json').read_text('utf-8')); CARD = {c['k'][2:]: c for c in C['list']}
KINDS = ('quake', 'wave', 'slide', 'erupt', 'cold', 'storm', 'flood', 'drought', 'locust', 'plague', 'fire', 'solar'); NEWS = ('realm', 'lang', 'fall', 'rise', 'script', 'place', 'coin', 'come', 'tech', 'lost')
ERAS = ('stone', 'iron', 'song', 'clean', 'now'); RICH = ('lord', 'official', 'chief', 'head', 'merchant'); AHEAD = 7; S = None
need, clamp, roll = V.need, V.clamp, V.roll
def bind(saga): global S; S = saga
def int_(x, a, b): return type(x) is int and a <= x <= b
def str_(x, n): return type(x) is str and len(x) <= n
def begin(o):
    """開局時的那一縣、那一年。"""
    need(type(o) is dict and set(o) == {'c', 'y', 'r'} and int_(o['c'], 0, 572) and int_(o['y'], -4000, 2990) and str_(o['r'], 40), 'BAD_ARGS'); return dict(c=o['c'], c0=o['c'], y0=o['y'], r=o['r'], fed=o['y'] - 1, lk={}, er={}, q=[], got=[], hit=[], at=-1)
def year(s): return s['w']['y0'] + s['t'] // 4
def shape(a, eras):
    ok = type(a) is dict and set(a) == {'y', 'c', 'era', 'luck', 'hits', 'news'} and int_(a['y'], -4000, 3000) and int_(a['c'], 0, 572) and a['era'] in eras and int_(a['luck'], -1, 1) and type(a['hits']) is list and type(a['news']) is list and len(a['hits']) <= 12 and len(a['news']) <= 3; need(ok, 'BAD_ARGS')
    for h in a['hits']: need(type(h) is dict and set(h) == {'i', 'k', 'd', 'f', 'b', 'q', 'to'} and int_(h['i'], 0, 99999) and h['k'] in KINDS and int_(h['d'], 0, 60000) and int_(h['f'], 0, 400) and int_(h['b'], 0, 900) and int_(h['q'], 0, 3) and int_(h['to'], -1, 572), 'BAD_ARGS')
    for n in a['news']: need(type(n) is dict and set(n) == {'k', 'i', 'a', 'b'} and n['k'] in NEWS and str_(n['i'], 40) and str_(n['a'], 24) and str_(n['b'], 24), 'BAD_ARGS')

# ---------- 一輩子 ----------
def feed(s, a):
    """收下一年的事實。同一年同樣的內容再送一次，什麼都不會發生；內容不同就拒絕（E290）。"""
    need('w' in s, 'NO_WORLD'); w = s['w']; shape(a, ERAS); h = V.digest(a)[:12]; old = next((z for z in w['got'] if z[0] == a['y'] and z[1] == a['c']), None)
    if old: need(old[2] == h, 'CONFLICT'); return {}
    need(a['c'] == w['c'] and a['y'] == w['fed'] + 1, 'STALE'); need(a['y'] <= year(s) + AHEAD, 'TOO_SOON'); w['fed'] = a['y']; w['got'] = (w['got'] + [[a['y'], a['c'], h]])[-10:]; y = str(a['y']); t0 = (a['y'] - w['y0']) * 4
    if a['luck'] >= 0: w['lk'][y] = a['luck']
    w['er'][y] = a['era']
    for z in a['hits']:
        if z['i'] not in w['hit'] and t0 + z['q'] > w['at']: w['q'].append([max(s['t'] + 1, t0 + z['q']), 0, dict(z)])  # 搬來以前的不算，同一場不算兩次
    for i, z in enumerate(a['news']): w['q'].append([max(s['t'] + 1, t0 + i + 1), 1, dict(z)])
    w['q'].sort(key=lambda z: (z[0], z[1], str(z[2]['i']))); return {}
def ready(s, n):
    """接下來 n 季會走到的每一年，是不是都已經有事實。沒有就不能走，不能默默跳過。"""
    return 'w' not in s or s['w']['fed'] >= s['w']['y0'] + (s['t'] + n) // 4
def luck(s, z):
    """好壞年。會餓死很多人的荒年只從地圖來；平常的歉收由當地自己抽。"""
    if 'w' not in s: return z
    l = s['w']['lk'].pop(str(year(s)), -1); z = max(1, z); return z if l < 0 else min(z, l)
def turn(s):
    """新的一年：這裡會的事變了，日子就跟著變。只看當地，不看年份；失傳會退回去（E124、E313）。"""
    if 'w' not in s: return
    w = s['w']; y = year(s); e = w['er'].pop(str(y), ''); w['er'] = {k: v for k, v in w['er'].items() if int(k) > y}; w['lk'] = {k: v for k, v in w['lk'].items() if int(k) >= y}
    if not e or e == s['era']: return
    if s['lab'] or s['wd']: w['er'].setdefault(str(y + 1), e); return
    if e not in S.B['cls'][s['so']]: return
    L = list(S.B['cls'][s['so']][e]); O = list(S.B['cls'][s['so']][s['era']]); o = s['era']; s['era'] = e
    if s['cls'] not in L: s['cls'] = L[min(O.index(s['cls']), len(L) - 1)]
    S.note(s, 'era', '', a=o, b=e)
    if s['who']: S.hist(s, s['who'], 'era', a=o, b=e)
def due(s):
    """這一季到期的事。"""
    if 'w' not in s: return
    w = s['w']
    while w['q'] and w['q'][0][0] <= s['t']:
        _, k, z = w['q'].pop(0)
        if k: news(s, z)
        else: strike(s, z)
        if 'w' not in s or w is not s['w']: break
def news(s, n):
    S.note(s, 'news', '', **n)
    if n['k'] == 'fall':
        for p in S.home(s): S.up(s, p, 'st', 8); S.buf(s, p, 'vio', 170, 8)
def big(h): return h['d'] >= 20 or h['b'] >= 12 or h['f'] >= 40
def strike(s, h):
    s['w']['hit'] = (s['w']['hit'] + [h['i']])[-12:]; c = CARD[h['k']]; S.note(s, 'hit', '', i=h['i'], k=h['k'], c=s['w']['c']); who = s['who'] and not s['over'] and not s['lab']
    if c['when'] == 'after' or not who or not big(h) or h.get('now'): toll(s, h, 100); loss(s, h, 100)
    if who and not s['over'] and big(h) and not h.get('now'): s['en'] += 1; s['ev'].append(dict(i=s['en'], k='w_' + h['k'], x='', h=h)); s['seen'][f"{s['who']}.w_{h['k']}"] = s['t']
def toll(s, h, pct):
    """地圖上那一場在這一縣的死亡率，照年紀和家裡的底子調一點。孩子和老人比較多，有錢的人家比較少。"""
    cls = 75 if s['cls'] in RICH else 120 if S.poorhome(s) else 100
    for p in list(S.home(s)):
        if s['p'][p]['at'] != 'home' or not s['die'] and S.qa(s, p) < 4: continue
        y = S.yr(s, p); n = h['d'] * 10 * (145 if y < 5 else 100 if y < 15 else 85 if y < 60 else 150) // 100 * cls // 100 * pct // 100
        if roll(s, 1000000, 'wtoll', h['i'], p) < min(900000, n): S.kill(s, p, 'w_' + h['k'])
def loss(s, h, pct):
    """賠幾天工，折成糧和家當。最多拿走六成，剩下的是帶得走的。"""
    n = sum(1 for p in S.home(s) if S.yr(s, p) >= 15); v = h['b'] * n * pct // 300; f = min(s['food'] * 6 // 10, v); s['food'] -= f; s['goods'] -= min(s['goods'] * 6 // 10, (v - f) // 60)
def op(s, z):
    """牌上的三種效果。回傳是不是這裡管的。"""
    h = s.get('w', {}).get('cur'); k = z[0]
    if k not in ('wtoll', 'wloss', 'wmove'): return False
    need(bool(h), 'STALE')
    if k == 'wtoll': toll(s, h, z[1])
    elif k == 'wloss': loss(s, h, z[1])
    elif not s['over']: move(s, h['to'])
    return True
def move(s, to):
    """逃到別的縣。地圖上那一場的災民去哪裡，就去哪裡。舊地方還沒到的事不再和這一家有關。"""
    w = s['w']; o = w['c']; need(0 <= to < 573 and to != o, 'BAD_ARGS'); y = year(s); w.update(c=to, q=[], lk={}, er={}, fed=y - 1, got=[], at=s['t']); s['food'] //= 2; s['goods'] = s['goods'] * 6 // 10; s['name'] = s['name'] // 2 if s['name'] >= 0 else -(-s['name'] // 2); s['flag'].pop('debt', None)
    if s['cls'] in ('lord', 'owner', 'official', 'merchant', 'chief', 'head'): S.shift(s, 1)
    S.note(s, 'moved', s['who'], a=o, b=to); S.hist(s, s['who'], 'moved', a=o, b=to)
def leave(s):
    """他走了，牌還沒回答：那一場照樣算在家裡其他人身上，只算一次。"""
    if 'w' in s: s['w']['q'][:0] = [[s['t'] + 1, 0, dict(e['h'], now=1)] for e in s['ev'] if 'h' in e and CARD[e['h']['k']]['when'] == 'before']


# ---------- 誰說了算 ----------
def realm(s, a):
    """這一年整個國受的災。倉裡少掉、人口少掉、堤壞掉。內部的危機照原來的規則自己長出來。"""
    need(type(a) is dict and set(a) == {'y', 'food', 'ppl', 'i', 'k', 'n'} and int_(a['y'], -4000, 3000) and int_(a['food'], 0, 60) and int_(a['ppl'], 0, 300) and int_(a['i'], -1, 99999) and (a['k'] == '' or a['k'] in KINDS) and int_(a['n'], 1, 573), 'BAD_ARGS')
    y = s['w']['y0'] + s['t'] // 4; h = V.digest(a)[:12]
    if s['w']['fed'] == a['y']: need(s['w']['got'] == h, 'CONFLICT'); return None
    need(a['y'] == s['w']['fed'] + 1 and a['y'] <= y + 1, 'STALE'); s['w'].update(fed=a['y'], got=h); s['food'] = max(0, s['food'] - a['food']); s['ppl'] = max(12, s['ppl'] - s['ppl'] * a['ppl'] // 1000)
    if a['k'] in ('flood', 'storm', 'slide', 'wave', 'quake') and a['ppl'] + a['food'] > 0: s['dam'] = max(0, s['dam'] - 6 - a['food'] // 4)
    return a if a['i'] >= 0 and (a['food'] >= 4 or a['ppl'] >= 1) else None


# ---------- 河谷一年 ----------
def sky(o):
    """河裡的水是平常的幾成：[旱季, 雨季]。"""
    need(type(o) is list and len(o) == 2 and all(int_(x, 50, 150) for x in o), 'BAD_ARGS'); return list(o)

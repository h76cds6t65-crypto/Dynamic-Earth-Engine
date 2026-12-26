"""親手操縱和職業：可重現的亂數指令串，包含不合法指令。Python 與 JavaScript 共用。用法：python3 -m tests.fuzz_hand 局數 步數 | node tests/check_tile.js"""
import json, random, sys
from src import tile_candidate as T, valley_candidate as V
K, W = T.K9, T.K8
def stick(r, x):
    """一秒的亂按：走、跑、跳、揮、擋、換武器、伸手。有時候朝著該去的地方走。"""
    h, m = x['h'], x['me']; l = []; n = K.BEATS; z = K.step(x); goal = None
    if z: q = z.get('p') or [z.get('a') or z.get('b') or (z.get('at') or [[m['x'], m['y']]])[0]]; q = q[0] if type(q[0]) is list else q; goal = (z['b'] if h['load'] and 'b' in z else q)
    elif x['k'] == 'battle': e = [g for g in x['gr'] if g['sd'] == 1 and T.up(g)]; goal = [e[0]['x'], e[0]['y']] if e else None
    a = K.ang(goal[0] - m['x'], goal[1] - m['y']) if goal and r.random() < .8 else r.randrange(4096); go = r.choice([0, 45, 100, 100])
    while n: c = min(n, r.randint(1, 8)); n -= c; b = r.choice([0, 0, 4, 4, 4, 8, 8, 1, 64, 2]) | r.randrange(4) << 4 | (r.randrange(8) << 7 if r.random() < .12 else 0); l.append([c, a, go, (a + r.choice([0, 0, 0, r.randint(-600, 600)])) & 4095, r.randint(-300, 200), b])
    return l
def make(seed, n):
    r = random.Random(9000 + seed); o = dict(seed=f'hd-{seed}', side=r.choice(T.B['sides'])); era = r.choice([None, None, *W.ERAS])
    if era: o['era'] = era
    if r.random() < .3: o['me'] = dict(nm='小河', y=r.choice([9, 15, 18, 40, 70]), sx=r.choice('fm'))
    if seed % 2: o["rw"] = 1
    g = T.Realm(o); rows = []
    for _ in range(n):
        s = g.s; x = s['on']; js = s.get('w', {}).get('js', []); u = r.random()
        if u < .05: op, a = r.choice([('hand', dict(on=3)), ('hand', dict(on=0)), ('ans', dict(k=9)), ('job', dict(op='zz')), ('job', dict(op='take', k='king', p='port', h=5)), ('job', dict(op='take', k='make', p='moon', h=5)), ('job', dict(op='set', i=77, h=3)), ('run', dict(n=2, i=[[20, 0, 0, 0, 0, 0]])), ('run', dict(n=1, i=[[19, 0, 0, 0, 0, 0]])), ('run', dict(n=1, i=[[20, 0, 200, 0, 0, 0]])), ('run', dict(n=1, i=[])), ('enter', dict(at='r1c1', job=1))])
        elif not x:
            v = r.random(); w = s['cue'] and r.choice(s['cue'])
            if v < .22 or not js and v < .5: op, a = 'job', dict(op='take', k=r.choice(list(W.J)), p=r.choice(W.PLACES), h=r.randint(1, 9), way=r.choice(list(W.WAY)))
            elif js and v < .3: j = r.choice(js); op, a = 'job', r.choice([dict(op='quit', i=j['i']), dict(op='set', i=j['i'], h=r.randint(1, 12)), dict(op='set', i=j['i'], way=r.choice(list(W.WAY)))])
            elif js and v < .62: j = r.choice(js); op, a = 'enter', dict(at=T.cid(*T.L(s).place[j['p']]['k']), job=j['i'])
            elif w and v < .78 and w['k'] not in T.B['big']: op, a = 'enter', dict(at=w['at'], cue=w['i'], **{'as': r.choice(['see', 'lead'])})
            elif s['big'] and v < .84: op, a = 'enter', dict(at=r.choice(s['big']['cells']), big=1, on=r.randrange(-1, 4))
            elif w and v < .86 and w['k'] in T.B['big']: op, a = 'begin', dict(cue=w['i'], **{'as': r.choice(['see', 'lead'])})
            elif s['big'] and v < .9: op, a = 'pass', dict(m=r.choice([30, 60, 240]))
            else: op, a = 'day', dict(n=r.randint(1, 30))
        else:
            h = x.get('h'); z = K.step(x); v = r.random()
            if not h or not h['on']: op, a = ('hand', {}) if v < .7 else ('run', dict(n=r.randint(1, 60))) if v < .93 else ('leave', {})
            elif z and z['v'] == 'ask' and v < .5: op, a = 'ans', dict(k=r.randrange(4))
            elif v < .93: op, a = 'run', dict(n=1, i=stick(r, x))
            elif v < .95: op, a = 'hand', dict(on=0)
            elif v < .965: op, a = 'go', dict(x=5, y=5)
            else: op, a = 'leave', {}
        try: g.send(op, a); code = ''
        except V.Rejected as e: code = str(e)
        rows.append([op, a, code, V.digest(g.s)[:16] if len(rows) % 3 == 0 else ''])
    return dict(o=o, rows=rows, land=[], end=V.digest(g.s), view=V.digest(T.view(g.s)), save=V.digest(g.save()), work=V.digest(W.view(g.s)))
if __name__ == '__main__': N, n = int(sys.argv[1]), int(sys.argv[2]); print(json.dumps([make(i, n) for i in range(N)]))

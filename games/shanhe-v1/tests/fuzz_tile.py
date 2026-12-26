"""地塊場景：可重現的亂數指令串，包含不合法指令，還有地形抽樣。Python 與 JavaScript 共用。用法：python3 -m tests.fuzz_tile 局數 步數 | node tests/check_tile.js"""
import json, random, sys
from src import span_candidate as P, tile_candidate as T, valley_candidate as V
def make(seed, n, x0=None):
    r = random.Random(seed); o = dict(seed=f'tl-{seed}', side=r.choice(T.B['sides'])); g = None; o.update(x0 or {})
    if r.random() < .3: o['me'] = dict(nm=r.choice(['小河', '阿 1', 'Ana']), y=r.choice([9, 17, 18, 40, 70]), sx=r.choice('fm'))
    if seed % 2: o['rw'] = 1
    g = T.Realm(o); S, rows, L = o['side'], [], T.L(g.s); W = [S * T.C, S * T.R]; land = [[x, y, L.height(x, y), -1 if L.water(x, y) is None else L.water(x, y)] for x, y in ((r.randrange(W[0]), r.randrange(W[1])) for _ in range(60))]
    for _ in range(n):
        s = g.s; x = s['on']; q = r.choice(s['cue']); bad = r.random() < .08
        if bad: op, a = r.choice([('fly', {}), ('go', dict(x=-1, y=5)), ('go', dict(x='a', y=1)), ('enter', dict(at='r99c0')), ('enter', dict(at='r1c1', cue=99)), ('pick', dict(k='zz')), ('leave', {}), ('order', dict(g=0, k='go', x=5, y=5)), ('run', dict(n=0)), ('day', dict(n=99)), ('send', dict(cue=0)), ('enter', dict(at=7)), ('begin', dict(cue=99)), ('begin', dict(cue=q['i'], via=['r99c1'])), ('pass', dict(m=0)), ('go', dict(on=r.randrange(-1, 12))), ('go', dict(on='a')), ('opt', dict(k='zz')), ('opt', dict(k=5)), ('enter', dict(at='r1c1', big=1)), ('enter', dict(at=q['at'], big=1, on='a'))])
        elif not x:
            k = r.random()
            b = s['big']; w = P.options(s); big = [c for c in s['cue'] if c['k'] in T.B['big']]
            if b and k < .72:
                u = r.random()
                if w and u < .5: op, a = 'opt', dict(k=r.choice(w)['k'])
                elif u < .72: op, a = 'enter', dict(at=r.choice(P.where(s, b) if r.random() < .8 else b['cells']), big=1, **({'on': r.randrange(-1, 6)} if r.random() < .6 else {}))
                else: op, a = 'pass', dict(m=r.choice([1, 7, 30, 60, 180, 600, 1440]), halt=r.randint(0, 1))
            elif not b and big and k < .3: c = r.choice(big); op, a = 'begin', dict(cue=c['i'], **{'as': r.choice(['see', 'lead', 'lead'])}, **({'via': [T.cid(*r.choice(sorted(L.mid))) for _ in range(r.randint(1, 2))]} if r.random() < .25 else {}))
            elif k < .5: op, a = 'enter', dict(at=q['at'], cue=q['i'], **({'as': r.choice(['see', 'lead', 'lead'])}))
            elif k < .62: op, a = 'enter', dict(at=T.cid(r.randrange(T.R), r.randrange(T.C)), **(dict(p=[r.randrange(-2 if bad else 0, s['side']) for _ in 'xy']) if s.get('geo') and r.random() < .6 else {}))
            elif k < .7: op, a = 'send', dict(cue=q['i'])
            else: op, a = 'day', dict(n=r.randint(1, 5))
        else:
            k = r.random(); w = T.options(s)
            if x.get('big') and k > .97: op, a = 'go', dict(on=r.randrange(len(x['gr']) + 1))
            elif w and k < .3: op, a = 'opt' if x.get('big') else 'pick', dict(k=r.choice(w)['k'])
            elif k < .72: op, a = 'run', dict(n=r.randint(1, 60))
            elif k < .84: m = x['me']; d = S // 6; op, a = 'go', dict(x=T.clamp(m['x'] + r.randint(-d, d), 0, S - 1), y=T.clamp(m['y'] + r.randint(-d, d), 0, S - 1), run=r.randint(0, 1))
            elif k < .94 and x['k'] == 'battle': op, a = 'order', dict(g=r.randrange(len(x['gr'])), k=r.choice(['hold', 'go', 'hit', 'shoot', 'free']), x=r.randrange(S), y=r.randrange(S), e=r.randrange(len(x['gr'])))
            elif k > .95 or x['end']: op, a = 'leave', {}
            else: op, a = 'run', dict(n=30)
        try: g.send(op, a); code = ''
        except V.Rejected as e: code = str(e)
        rows.append([op, a, code, V.digest(g.s)[:16] if len(rows) % 4 == 0 else ''])
    return dict(o=o, rows=rows, land=land, end=V.digest(g.s), view=V.digest(T.view(g.s)), save=V.digest(g.save()))
if __name__ == '__main__': N, n = int(sys.argv[1]), int(sys.argv[2]); print(json.dumps([make(i, n) for i in range(N)]))

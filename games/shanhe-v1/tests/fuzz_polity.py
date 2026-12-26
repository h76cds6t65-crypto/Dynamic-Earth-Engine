"""社會結構：可重現的亂數指令串，包含不合法指令。Python 與 JavaScript 共用。用法：python3 -m tests.fuzz_polity 局數 步數 | node tests/check_polity.js"""
import json, random, sys
from src import polity_candidate as P, valley_candidate as V
from tests.polity_bot import go, PATHS
def path(i): g = go(*PATHS[i % len(PATHS)], f'fz{i}'); rows = [[a, b, '', ''] for a, b in g.rows]; return dict(o=g.o, rows=rows, views=None, end=V.digest(g.s), save=V.digest(g.save()))  # 一路玩到變成別種社會，再到 JavaScript 重播
def op(r, s):
    N = [n['i'] for n in s['n']]; f = P.fns(s) + P.F(s)['grow']; H = P.F(s)['hows'] + ['birth', 'zz'][:r.random() < .1]; k = r.choice(P.OPS + ('add', 'add', 'give', 'staff', 'seat', 'cut')); n = lambda: r.choice(N) if r.random() < .96 else r.choice([99, 'a', None])
    if k == 'add': fs = r.sample(f, r.randint(1, min(2, len(f)))); a = dict(op=k, fn=fs, up=n(), how=r.choice(H)); (r.random() < .5) and a.update({'from': next((q['i'] for q in s['n'] if fs[0] in q['fn']), 0)}); (r.random() < .1) and a.update(nm=r.choice(['新衙門', '', '太長太長太長太長太長'])); return a
    return dict(cut=lambda: dict(op=k, n=n()), merge=lambda: dict(op=k, a=n(), b=n()), give=lambda: dict(op=k, f=r.choice(f), a=n(), b=n()), take=lambda: dict(op=k, f=r.choice(f), b=n()), how=lambda: dict(op=k, n=n(), how=r.choice(H)), under=lambda: dict(op=k, n=n(), up=n()), staff=lambda: dict(op=k, n=n(), d=r.choice([20, -20, 20, 7])), seat=lambda: dict(op=k, n=n()), own=lambda: dict(op=k, n=n()), form=lambda: dict(op=k, to=r.choice(list(P.B['next'].get(s['form'], {})) + ['zz'])))[k]()
def make(seed, n, x0=None, facts=None):
    r = random.Random(seed); o = dict(seed=f'po-{seed}', form=r.choice(P.B['order']), role=r.choice(['head', 'head', 'seat', 'see'])); f = P.B['form'][o['form']]
    if o['role'] == 'seat': o['seat'] = r.choice(f['o'][1:])['k']
    if seed % 3: o['hr'] = 1
    o.update(x0 or {})
    if r.random() < .4: o['me'] = dict(nm=r.choice(['小河', '阿 1', 'Ana']), y=r.choice([18, 40, 70]), sx=r.choice('fm'))
    g = P.Polity(o); rows, views = [], []
    for i in range(n):
        s = g.s; k = r.random()
        if facts and (not P.fed(s) and k < .9 or r.random() < .03): c, a = 'world', facts(r, s)
        elif k < .04: c, a = r.choice([('fly', {}), ('tick', dict(n=0)), ('do', dict(op='zz')), ('face', dict(k='zz')), ('lobby', dict(v='n999')), ('lobby', dict(v=3)), ('feed', dict(k='flood', q=50)), ('do', {}), ('urge', dict(op='cut', n=1))])
        elif s['cr']: c, a = ('feed', dict(k=P.B['cr'][s['cr']['k']].get('link', 'flood'), q=r.randint(0, 100))) if k < .2 else ('face', dict(k=r.choice(P.B['cr'][s['cr']['k']]['opt'])['k'])) if k < .9 else ('tick', {})
        elif 'hr' in s and k < .13: L = s['hr']['l']; c, a = 'crown', dict(op=r.choice(['name', 'name', 'teach', 'away', 'oath', 'guard', 'zz']), k=r.choice([q['k'] for q in L] + [999]) if r.random() < .95 else 'a', n=r.choice([q['i'] for q in s['n']]))
        elif k < .34: c, a = 'tick', dict(n=r.choice([1, 1, 4, 8, 40]), halt=r.randint(0, 1))
        elif k < .44: c, a = 'lobby', dict(v=r.choice(['v0', 'v1', 'v2', 'v7'] + [f'n{q["i"]}' for q in s['n']]))
        elif k < .6 and s['bk']: b = max(s['bk'], key=lambda x: (s['bk'][x], x)); l = P.fix(s, b); c, a = ('urge' if s['role'] == 'seat' else 'do', r.choice(l)) if l else ('tick', {})
        else: c, a = 'urge' if s['role'] == 'seat' else 'do', op(r, s)
        try: g.send(c, a); code = ''
        except V.Rejected as e: code = str(e)
        rows.append([c, a, code, V.digest(g.s)[:16] if len(rows) % 3 == 0 else ''])
        if i % 9 == 0: b = max(g.s['bk'], key=lambda x: (g.s['bk'][x], x)); views.append(V.digest([P.view(g.s), P.fix(g.s, b)])[:16])
    return dict(o=o, rows=rows, views=views, end=V.digest(g.s), save=V.digest(g.save()))
if __name__ == '__main__': N, n = int(sys.argv[1]), int(sys.argv[2]); print(json.dumps([make(i, n) for i in range(N)] + [path(i) for i in range(min(N, 20))]))

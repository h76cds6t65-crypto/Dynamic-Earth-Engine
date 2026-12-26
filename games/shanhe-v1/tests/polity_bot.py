"""社會結構的自動玩家：照條件一步一步把一種社會變成另一種。給單元測試和對拍用。"""
from src import polity_candidate as P, valley_candidate as V
B = P.B
def want(s, to):
    H = s['n'][0]; hs = P.F(s)['hows']; h = next(x for x in ('exam', 'skill', 'pick', 'vote', 'lot', 'clan') if x in hs)
    for (c, v, _), (_, ok) in zip(B['next'][s['form']][to], P.ready(s, to)):
        if ok: continue
        if c in ('has', 'own'):
            l = [n for n in P.hold(s, v) if not n['sh'] and n is not H]
            if not l: return dict(op='add', fn=[v], up=0, how=h)
            if c == 'own':
                ar = [n for n in l if n['area']]
                if ar and len(l) == len(ar): return dict(op='add', fn=[v], up=0, how=h)
                if ar: return dict(op='take', f=v, b=next(n for n in l if not n['area'])['i'])
                if len(l) > 1: return dict(op='merge', a=l[0]['i'], b=l[1]['i'])
        if c == 'nobirth': return dict(op='how', n=next(n for n in s['n'] if n['how'] == 'birth' and (not v or n is not H))['i'], how=h)
def go(form, to, seed, years=150):
    g = P.Polity(dict(seed=seed, form=form, role='head'))
    for _ in range(years * 4):
        s = g.s
        if s['form'] != form or s['role'] != 'head': break
        if s['cr']: g.send('face', dict(k=B['cr'][s['cr']['k']]['opt'][0]['k'])); continue
        a = dict(op='form', to=to) if all(x[1] for x in P.ready(s, to)) else want(s, to); done = 0
        if a:
            for t in range(2):
                try: g.send('do', a); done = 1; break
                except V.Rejected as e:
                    if str(e) != 'NO_VOTE' or t: break
                    for v in P.plan(s, a)['vote']['l']:
                        if v[3] < 50:
                            try: g.send('lobby', dict(v=v[0]))
                            except V.Rejected: pass
        s = g.s
        if s['win'] and not done:
            k = max(s['bk'], key=lambda k: (s['bk'][k], k))
            for x in P.fix(s, k)[:2]:
                try:
                    if P.plan(s, x)['vote']['ok']: g.send('do', x); break
                except V.Rejected: pass
        g.send('tick', dict(n=1))
    return g
PATHS = [('band', 'tribe'), ('tribe', 'nomad'), ('tribe', 'kingdom'), ('tribe', 'city'), ('nomad', 'kingdom'), ('nomad', 'dynasty'), ('city', 'nation'), ('kingdom', 'dynasty'), ('kingdom', 'city'), ('dynasty', 'nation')]

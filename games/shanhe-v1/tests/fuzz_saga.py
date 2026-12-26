"""一生：可重現的亂數指令串，包含不合法指令。Python 與 JavaScript 共用。用法：python3 -m tests.fuzz_saga 局數 步數 | node tests/check_saga.js"""
import json, random, sys
from src import saga_candidate as S, valley_candidate as V, life_candidate as L
def make(seed, n):
    r = random.Random(seed); so = r.choice(S.B['order']); era = r.choice(list(S.B['cls'][so])); o = dict(seed=f'sg-{seed}', so=so, era=era, cls=r.choice(list(S.B['cls'][so][era])), sex=r.choice(['f', 'm', '']), die=int(r.random() < .9)); o.update({'rt': 1} if seed % 3 else {}); o.update({'hr': 1} if seed % 4 else {}); g = S.Life(o); rows = []; pol = r.choice(['', '', 'c', 's', 'r'])
    for _ in range(n):
        s = g.s; w = s['who']; z = [('aim', dict(k=r.choice(['play', 'work', 'food', 'rest', 'carry', 'tell', 'home', 'craft', 'talk', 'x']))), ('name', dict(nm=r.choice(['小河', '', 'Ana 1', '雨']))), ('choose', dict(i=r.randint(0, 9), k='c')), ('pass', {}), ('follow', dict(to=r.choice(['next', 'p1', 'p9']))), ('labauto', {}), ('zzz', {}), ('seek', {}), ('wedauto', dict(by=r.choice(['c', 's', 'r', 'z']))), ('wed', dict(k=r.choice(['pay', '0', 'no']))), ('pass', dict(by=r.choice(['c', 's', 'r', 'q', 3])))]
        if r.random() < .12: op, a = r.choice(z)
        elif s['lab']: op, a = ('lab', dict(k=r.choice(L.lab_opts(s['lab']['x']) + ['nope'] * (r.random() < .1)))) if r.random() < .7 else ('labauto', {})
        elif s['wd']: op, a = ('wed', dict(k=r.choice([o['k'] for o in S.W.opts(s)] + ['nope'] * (r.random() < .1)))) if r.random() < .9 else ('wedauto', dict(by=r.choice('csr')))
        elif not s['over'] and r.random() < .1 and S.may(s): op, a = 'seek', {}
        elif s['over']: h = S.heirs(s); op, a = 'follow', dict(to=r.choice(h) if h else 'next')
        elif s['ev'] and not pol: e = r.choice(s['ev']); op, a = 'choose', dict(i=e['i'], k=r.choice([q['k'] for q in S.EV[e['k']]['opts']]))
        elif r.random() < .25: op, a = 'aim', dict(k=r.choice(list(S.B['aims'][S.stage(s, w)])))
        else: op, a = 'pass', dict(by=pol) if pol else {}
        try: g.send(op, a); code = ''
        except V.Rejected as e: code = str(e)
        rows.append([op, a, code, V.digest(g.s)[:16] if len(rows) % 5 == 0 else ''])
        if g.s['end']: break
    return dict(o=o, rows=rows, end=V.digest(g.s), view=V.digest(S.view(g.s)))
if __name__ == '__main__': json.dump([make(i + int(sys.argv[3]) if len(sys.argv) > 3 else i, int(sys.argv[2])) for i in range(int(sys.argv[1]))], sys.stdout)

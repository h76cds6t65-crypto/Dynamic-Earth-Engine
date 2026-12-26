"""活在地圖裡的一生：真的事實、故意加重的災、不合法的餵法混在一起，兩核心比對。
用法：python3 -m tests.fuzz_world 局數 步數 [起始種子] | node tests/check_saga.js
另外三種玩法：… 起始種子 polity | node tests/check_polity.js；tile | node tests/check_tile.js；valley | node tests/check_core.js"""
import json, pathlib, random, sys
from src import fate_candidate as F, life_candidate as L, saga_candidate as S, valley_candidate as V, world_candidate as X
PAGE = pathlib.Path(__file__).resolve().parent.parent / 'page'
def heavy(r, f):
    """把真的事實換成很重的災，逼出每一種牌、每一種時代轉換。"""
    f = json.loads(json.dumps(f))
    if r.random() < .35: k = r.choice(F.KINDS); f['hits'] = [dict(i=90000 + r.randrange(400), k=k, d=r.choice([0, 30, 900, 20000, 60000]), f=r.choice([0, 80, 400]), b=r.choice([0, 20, 300, 900]), q=r.randrange(4), to=r.choice([-1, r.randrange(573)]))] + f['hits'][:3]
    if r.random() < .3: f['luck'] = r.choice([-1, 0, 1])
    if r.random() < .12: f['era'] = r.choice(F.ERAS)
    if r.random() < .1: f['news'] = [dict(k=r.choice(F.NEWS), i='t1', a='甲', b='乙')]
    return f
def make(W, seed, n):
    r = random.Random(seed); c, y = r.randrange(573), r.choice([-3000, -900, 200, 900, 1082, 1500, 1750, 1840, 1890, 1930, 1980, 2020]); b = W.born(c, y, f'fw{seed}', S.B['cls']); o = dict(seed=f'fw-{seed}', so=b['so'], era=b['era'], cls=b['cls'], sex=r.choice(['f', 'm', '']), die=int(r.random() < .85), w=dict(c=c, y=y, r='base')); o.update({'rt': 1} if seed % 3 else {}); o.update({'hr': 1} if seed % 4 else {}); g = S.Life(o); rows = []; pol = r.choice(['', '', 'c', 's', 'r']); hot = r.random() < .6; gave = {}
    def step(op, a):
        try: g.send(op, a); code = ''
        except V.Rejected as e: code = str(e)
        rows.append([op, a, code, V.digest(g.s)[:16] if len(rows) % 4 == 0 else '']); return code
    for _ in range(n):
        s = g.s; w = s['w']; k = r.random()
        if s['end'] or s['over'] and not S.heirs(s): break
        if k < .03: a = r.choice(list(gave.values())) if gave else {}; a = json.loads(json.dumps(a)); a and r.random() < .5 and a.update(luck=0 if a['luck'] else 1); step('world', a); continue
        if k < .05: step('world', r.choice([{}, dict(y=1), dict(W.facts(w['c'], w['fed'] + 1), y=w['fed'] + 3), dict(W.facts(w['c'], w['fed'] + 1), era='gold'), dict(W.facts(w['c'], w['fed'] + 1), c=(w['c'] + 1) % 573)])); continue
        need = 24 if s['over'] else S.span(s) if s['who'] and not s['lab'] else 0
        if not F.ready(s, need) and r.random() < .95:
            f = W.facts(w['c'], w['fed'] + 1); f = heavy(r, f) if hot else f; gave[f['y'], f['c']] = f; step('world', f); continue
        if s['lab']: step('lab', dict(k=r.choice(L.lab_opts(s['lab']['x'])))) if r.random() < .3 else step('labauto', {})
        elif s['wd']: step('wed', dict(k=r.choice([q['k'] for q in S.W.opts(s)]))) if r.random() < .6 else step('wedauto', dict(by=r.choice('csr')))
        elif s['over']: h = S.heirs(s); step('follow', dict(to=r.choice(h) if h else 'next'))
        elif s['ev'] and not pol: e = r.choice(s['ev']); step('choose', dict(i=e['i'], k=r.choice([q['k'] for q in S.EV[e['k']]['opts']])))
        elif r.random() < .1 and S.may(s): step('seek', {})
        else: step('pass', dict(by=pol) if pol else {})
    return dict(o=o, rows=rows, end=V.digest(g.s), view=V.digest(S.view(g.s))), g
def realms(W, i, n):
    """誰說了算：真的一國，真的災，偶爾加重或亂送。"""
    from tests import fuzz_polity as Z
    r = random.Random(i); c, y = r.randrange(573), r.choice([-2500, -400, 300, 1082, 1600, 1880, 1950, 2015])
    def facts(r, s):
        f = W.realm_facts(c, s['w']['fed'] + 1); k = r.random()
        if k < .2: f.update(food=r.choice([0, 20, 60]), ppl=r.choice([0, 5, 300]), i=5, k=r.choice(F.KINDS))
        elif k < .25: f['y'] += r.choice([-1, 2])
        elif k < .28: f = {}
        return f
    return Z.make(i, n, dict(w=dict(c=c, y=y, r='base'), form=W.form(c, y), ppl=r.choice([40, 5000, 900000, 80000000]), role=r.choice(['head', 'see'])), facts)
def tiles(W, i, n):
    """天下：真實地勢。"""
    from tests import fuzz_tile as Z
    r = random.Random(i)
    while 1:
        c, y = 176 if i % 4 == 0 else r.randrange(573), r.choice([-400, 1082, 1700, 1950])
        try: return Z.make(i, n, dict(geo=W.geo(c, y), bg=W.guard(c, y), side=r.choice([500000, 1000000, 2000000, 5000000]), **({'vl': 1} if c == 176 else {})))
        except V.Rejected: pass  # 十座左右的小島，十角分的高程裡沒有夠大的陸地
def valleys(W, i, n):
    from tests import fuzz_valley as Z
    r = random.Random(i); return Z.make(n, i, [r.randrange(50, 151), r.randrange(50, 151)])[0]
if __name__ == '__main__':
    W = X.load(PAGE); N, n, z, k = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0, sys.argv[4] if len(sys.argv) > 4 else 'saga'
    json.dump([{'saga': lambda W, i, n: make(W, i, n)[0], 'polity': realms, 'tile': tiles, 'valley': valleys}[k](W, i + z, n) for i in range(N)], sys.stdout, ensure_ascii=False)

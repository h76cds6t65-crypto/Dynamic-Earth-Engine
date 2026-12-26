"""權力交接：Python 算一遍，交給 tests/check_heir.js 比。python3 -m tests.fuzz_heir [幾條線] [幾題] [種子] | node tests/check_heir.js"""
import hashlib, json, pathlib, random, sys
from src import heir_candidate as F
def dig(v): return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:20]
def facts(g):
    a = g.randrange(1, 46); L = []
    for _ in range(g.randrange(0, 9)):
        if a > 0: L.append(a)
        a -= g.randrange(1, 6)
    return dict(kids=L, named=g.randrange(2), bro=g.randrange(2), mom=g.randrange(2), gen=g.randrange(2), mood=g.randrange(-5, 106))
def main(n=12, m=400, z=1):
    f = F.load(pathlib.Path(__file__).resolve().parent.parent / 'page'); g = random.Random(z); q = []; caps = sorted(p['cap'] - 1 for p in f.w.H['pol'].values())
    for c in g.sample(caps, min(len(caps), n // 2)) + [g.randrange(f.w.n) for _ in range(n - n // 2)]:
        q.append(['chain', [c], dig(f.chain(c))])
        for _ in range(8): y = g.randrange(-4100, 3000); p = f.at(c, y); q += [['at', [c, y], dig(p)], ['facts', [c, y], dig(f.facts(c, y))], ['path', [c, p['g']], dig(f.path(c, p['g']))], ['tally', [c, y, y + 400], dig(f.tally(c, y, y + 400))]]
    for _ in range(m): k = g.choice(list(f.F['set'])); o = facts(g); q += [['odds', [k, o], dig(f.odds(k, o))], ['hold', [k, o], dig(f.hold(k, o))]]
    json.dump(dict(keys=list(f.w.K), names=f.w.nm, q=q), sys.stdout)
if __name__ == '__main__': main(*map(int, sys.argv[1:]))

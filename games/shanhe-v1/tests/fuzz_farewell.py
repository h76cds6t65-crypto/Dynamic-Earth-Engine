"""生與死：Python 算一遍，交給 tests/check_farewell.js 比。python3 -m tests.fuzz_farewell [問幾題] [種子] | node tests/check_farewell.js"""
import hashlib, json, pathlib, random, sys
from src import farewell_candidate as F
def dig(v): return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:20]
def main(n=300, z=1):
    f = F.load(pathlib.Path(__file__).resolve().parent.parent / 'page'); g = random.Random(z); q = []
    for _ in range(n):
        y = g.choice([g.randrange(-4000, 2990), g.randrange(0, 2300)]); c = g.randrange(f.w.n); h = g.choice(f.houses(c, y)); p = g.randrange(1000, 9000000)
        for k, a in (('houses', (c, y)), ('rite', (c, y, h[0], h[3])), ('causes', (c, y, h[0])), ('guards', (c, y, h[0], h[3])), ('toll', (c, y, p, p + g.randrange(-p // 9, p // 9))), ('yard', (c, y))): q.append([k, a, dig(getattr(f, k)(*a))])
    json.dump(dict(keys=list(f.w.K), names=f.w.nm, q=q), sys.stdout)
if __name__ == '__main__': main(*map(int, sys.argv[1:]))

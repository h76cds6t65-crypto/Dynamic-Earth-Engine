"""道路：Python 算一遍，交給 tests/check_road.js 比。python3 -m tests.fuzz_road [問幾題] [種子] | node tests/check_road.js"""
import hashlib, json, pathlib, random, sys
from src import road_candidate as R
def dig(v): return hashlib.sha256(json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()[:20]
def main(n=120, z=1):
    r = R.load(pathlib.Path(__file__).resolve().parent.parent / 'page'); g = random.Random(z); q = []
    for _ in range(n):
        y = g.randrange(-4000, 3001); j = g.randrange(len(r.E)); c, d = g.randrange(r.n), g.randrange(r.n)
        k, a = g.choice([('at', (j, y)), ('county', (c, y)), ('trip', (c, d, y, g.choice(['fee', 'day']))), ('trip', (c, d, y, 'day', ['road', 'wild'])), ('spread', (c, y, g.choice(['fee', 'day']))), ('plan', (j, y, g.randrange(2, 8), g.randrange(2), g.choice([0, 300, 700, 1000]), g.choice([500, 20000])))]); q.append([k, a, dig(getattr(r, k)(*a))])
    json.dump(dict(keys=list(r.w.K), names=r.w.nm, E=dig(r.E), W=dig([r.RV, r.SEA, r.order, r.adj]), S=[dig(x) for x in r.S], log=dig(r.log), big=dig([r.big, r.CN]), q=q), sys.stdout)
if __name__ == '__main__': main(*map(int, sys.argv[1:]))

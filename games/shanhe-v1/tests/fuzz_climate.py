"""氣候：亂改一通，兩種語言各算一次。用法：python3 -m tests.fuzz_climate 組數 | node tests/check_climate.js"""
import json, random, sys
from pathlib import Path
from src import climate_candidate as K
def main(N, z=0):
    C0 = K.load(Path(__file__).resolve().parents[1] / 'page'); o = []
    for i in range(N):
        r = random.Random(i + z); L = []
        for _ in range(r.randrange(0, 5)):
            a = r.randrange(-4000, 2990); w = r.choice([['all'], ['lat', *sorted(r.sample(range(-100, 600), 2))], ['at', r.randrange(573), r.randrange(50, 3000)], ['c', *r.sample(range(573), r.randrange(1, 9))]]); L.append(dict(a=a, b=min(3000, a + r.choice([7, 40, 300, 2500])), t=r.randrange(-100, 101), p=r.randrange(-900, 2001), w=w))
        C = K.Climate(C0.J, C0.pt, [c for c in range(573) if C0.irr[c] == 400], L, C0.chill); q = []
        for _ in range(40):
            c, y, d, s = r.randrange(573), r.choice([r.randrange(-4000, 3001), *(e['a'] + r.randrange(0, 60) for e in L)]) if L else r.randrange(-4000, 3001), r.randrange(0, 365), r.randrange(9); y = min(3000, y); T, R = C.year(c, y); g, w, v = C.crop(c, T, R)
            q.append([c, y, d, s, T, R, g, w, v, C.ratio(c, y), C.dry(c, y), C.wet(c, y), C.world(y), int(C.cold(y)), *C.day(c, y, d, s), int(C.ice(c, y, d % 12, s & 1)), C.kind(T, R), C.harvest(g, w), C.food(c, y), C.wont(c, y)])
        u = C.out() if i % 5 == 0 else None; o.append(dict(L=L, q=q, u=u and [''.join(u), [K.lift(u[c], y) for c, y in ((k * 7 % 573, -4000 + k * 97 % 7000) for k in range(60))]]))
    print(json.dumps(o))
if __name__ == '__main__': main(*map(int, sys.argv[1:]))

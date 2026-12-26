"""出兵：隨便挑地方、年份、人數、怎麼走，兩種語言各算一次。用法：python3 -m tests.fuzz_march 組數 [種子] | node tests/check_march.js"""
import hashlib, json, random, sys
from pathlib import Path
from src import climate_candidate as K, march_candidate as M, road_candidate as RD, world_candidate as X
from src.tech_rules_candidate import KEYS, NODES
def dig(o): return hashlib.sha256(json.dumps(o, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()).hexdigest()[:20]
def main(N, z=0):
    P = Path(__file__).resolve().parents[1] / 'page'; W = X.load(P); R = RD.Roads(W, json.loads((P / 'way.json').read_text('utf-8'))['l']); C = K.load(P); C2 = K.load(P, [dict(a=900, b=1500, t=-30, p=-200), dict(a=1800, b=2500, t=25)]); A = [M.March(W, R, C), M.March(W, R, C2)]; o = []; Wr = A[0].wars()
    for i in range(N):
        r = random.Random(i + z); y = r.randrange(-3900, 2900); a, b = r.sample(range(573), 2); s = i % 3 == 0
        if r.random() < .8: b = min((c for c in range(573) if c != a), key=lambda c: (abs(R.far(a, c) - r.randrange(150, 1500)), c)) if r.random() < .6 else b
        g = A[int(s)]; m = g.most(a, y); q = dict(a=a, b=b, y=y, d=r.randrange(365), n=r.choice([m, max(100, m // 3), max(100, m // 20), r.randrange(50, 200000)]), mode=r.choice(M.MODE), feed=r.choice(M.FEED), guard=r.choice([0, 0, 100, 300, 500]), cut=[[r.randrange(120), r.randrange(40)] for _ in range(r.randrange(3))], seed=r.randrange(99)); q['crew'] = r.choice([0, q['n'] // 2, q['n'], q['n'] * 3, q['n'] * 7])
        try: v = dig(g.run(q)); e = ''
        except ValueError as x: v = ''; e = str(x)
        o.append([int(s), q, v, e])
    p = []
    for i in range(z % 5, len(Wr), max(1, 5 * 40 // max(1, N))): x = A[0].past(i, Wr); p.append([i, dig(x) if x else ''])
    print(json.dumps(dict(keys=KEYS, names={k: NODES[k]['name'] for k in KEYS}, L=C2.L, q=o, p=p, w=dig(Wr)), ensure_ascii=False))
if __name__ == '__main__': main(*map(int, sys.argv[1:]))

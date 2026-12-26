"""地塊、房子和城牆：Python 算一遍，和 JavaScript 版比。用法：python3 -m tests.fuzz_burg 幾個縣 起始種子 | node tests/check_burg.js"""
import hashlib, json, pathlib, random, sys
from src import burg_candidate as G, tile_candidate as T, valley_candidate as V, world_candidate as WC
B = pathlib.Path(__file__).resolve().parent.parent
def dig(v): return hashlib.sha256(json.dumps(v, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()).hexdigest()[:20]
def main(n=30, seed=0):
    r = random.Random(f'burg{seed}'); W = WC.load(B / 'page'); o = []
    for i in range(n):
        c = 176 if i % 6 == 0 else r.randrange(W.n); y = r.choice([-3000, -500, 200, 1082, 1600, 1900, 2000]); run = dict(seed=f'at{c}', side=r.choice([1000000, 1000000, 1000000, 500000, 2000000]), geo=W.geo(c, y), **({'rw': 1} if i % 3 else {}), **({'vl': 1} if c == 176 else {})); rows = []
        try: L = T.land(run['seed'], run['side'], run['geo'], run.get('vl', 0), run.get('rw', 0)); M = T.lots(L)
        except V.Rejected:  # 太小的島
            o.append(dict(o=run, bad=1)); continue
        for _ in range(4):
            k = r.randrange(-1, 8); t = f"{k}|{r.randrange(1001)}|{r.randrange(2)}|{int(r.random() < .2)}|" + ''.join('1' if r.random() < .75 else '0' for _ in G.WALL) + (f"|{r.choice([0, 40, 90, 300, 800, 3000, 9000, 60000, 250000])}|{r.randrange(47)}" if r.random() < .8 else ''); p = G.plan(M, T.spec(t)); yd = r.choice(G.YARD + ('house', 'none')); bg = r.randrange(2); q = G.tombs(M, T.spec(t), p, yd, bg); q['g'] = [list(z) for z in q['g']]; q['big'] = q['big'] and list(q['big']); bk = p['bk']; hh = [G.houses(M, p, bk[z]) for z in sorted({0, len(bk) // 2, len(bk) - 1})] if bk else []; a9 = [r.randrange(-1, 8), r.randrange(1001), r.randrange(100, 90000), r.randrange(100, 60000000), r.randrange(2), r.randrange(900000000)]; rows.append([t, dig(p), G.words(p), yd, bg, dig(q), dig(hh), a9, G.size(*a9)])
        o.append(dict(o=run, m=dig([[q['p'], q['c'], q['h'], q['a'], q['nb'], q['ax'], q['t'], q['fr'], q.get('w', 0), q.get('g', 0)] for q in M['plots']]), n=len(M['plots']), rl=dig([M['roads'], M['lanes'], M['trk'], [w['p'] for w in L.road]]), town=[L.place['port'][z] for z in 'xyz'], rows=rows))
    print(json.dumps(o, ensure_ascii=False))
if __name__ == '__main__': main(*map(int, sys.argv[1:]))

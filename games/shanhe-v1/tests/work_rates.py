"""職業的統計：每一種各跑幾個世界，看多半做不做得到。數字用來調整，不是驗收。
用法：python3 -m tests.work_rates [世界數]"""
import json, sys
from src import tile_candidate as T
from tests.bots import PL
W = T.K8; J = W.J
def run(jobs, days, sk, seed, hand=None, way='norm'):
    s = T.Realm(dict(seed=seed, side=1000000)).s; W.boot(s)
    for k, h in jobs: s['w']['sk'][k] = sk; W.apply(s, dict(op='take', k=k, p=PL[k] if len(jobs) == 1 or 'farm' not in J[k]['so'] else 'farm1', h=h, way=way))
    for _ in range(days):
        s['day'] += 1
        if hand is not None:
            for j in s['w']['js']: j['tq'] = hand
        W.day(s)
    return s['w']
def rate(jobs, sk, N, **o):
    ok, tired = {}, 0
    for i in range(N):
        w = run(jobs, 240, sk, f's{i}', **o); tired += w['tired']
        for z in w['hist']: ok.setdefault(z[2], []).append(z[4])
    return {k: round(sum(v) * 100 / len(v)) for k, v in ok.items()}, tired // N
if __name__ == '__main__':
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 12; out = {}
    for k in J: f = J[k]['hn']; out[k] = [rate([(k, f)], sk, N)[0][k] for sk in (0, 300, 700)] + [rate([(k, f)], 0, N, hand=h)[0][k] for h in (90, 25)]; print(f"{J[k]['name']}：剛學 {out[k][0]}%、會做 {out[k][1]}%、很熟 {out[k][2]}%；天天親手做到 90 分 {out[k][3]}%、只有 25 分 {out[k][4]}%", flush=True)
    many = []
    for jb in ([('grow', 6), ('herd', 4)], [('heal', 6), ('rite', 4)], [('make', 5), ('build', 5)], [('grow', 5), ('make', 4), ('guard', 3)], [('hunt', 4), ('make', 4), ('teach', 3), ('heal', 3)], [('trade', 6), ('book', 5)], [('grow', 7), ('make', 7)]): r = rate(jb, 400, N); many.append([jb, r]); print('、'.join(f"{J[k]['name']} {h} 小時" for k, h in jb), '→', '、'.join(f"{J[k]['name']} {v}%" for k, v in r[0].items()), f'，疲累 {r[1]}', flush=True)
    json.dump(dict(one=out, many=many), open('/tmp/work_rates.json', 'w'), ensure_ascii=False)

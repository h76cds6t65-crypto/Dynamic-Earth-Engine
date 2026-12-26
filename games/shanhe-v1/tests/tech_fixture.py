"""測試用的小世界，加上材料：二十四縣，從前 3000 年到 2100 年。全部是編的。"""
try:
    from tests.disaster_fixture import code, mini
except ImportError:
    from disaster_fixture import code, mini
Y = [-3000, -2500, -2000, -1500, -1000, -500, 50, 500, 1000, 1500, 1700, 1800, 1850, 1900, 1950, 2000, 2050, 2100]
try:
    from src.tech_rules_candidate import SK
except ImportError:
    from tech_rules_candidate import SK


def tech_mini():
    W = mini()
    n, k = 24, len(Y)
    pop = [160000 + 50000 * (c % 5) for c in range(n)]
    big = [1, 1, 2, 2, 3, 5, 6, 7, 9, 14, 20, 30, 40, 60, 90, 180, 190, 180]
    ore = [0] * n
    for i, s in enumerate(SK):
        ore[(i * 5) % n] |= 1 << i
        ore[(i * 7 + 3) % n] |= 1 << i
    W.update(Y=Y, B=[''.join(code(p * b) for p in pop) for b in big], T=[''.join(code(3000 * b) for _ in range(n)) for b in big], E=[chr(35 + min(89, 24 + q * 4)) * (len(W['ed']) // 3) for q in range(k)], lk=['5' * n] * k,
             own=[[0, 0, 4, 1 if c % 6 < 3 else 2] for c in range(n)], chill=[[1300, 1850]], tw=dict(ore=ore, farm=[-3000] * n, write=[-1500 + 40 * c for c in range(n)]))
    return W


CALM = {k: 0 for k in ('quake', 'erupt', 'storm', 'flood', 'drought', 'plague', 'solar')}
CONFIGS = [{'seed': 3}, {'seed': 3, 'tseed': 8, 'dial': CALM}, {'seed': 5, 'off': ['book']}, {'seed': 5, 'off': ['mind']}, {'seed': 6, 'off': ['ore'], 'dial': {'plague': 4000, 'germ': 2500, 'tough': 300}}, {'seed': 7, 'off': ['loss']}, {'seed': 8, 'tech': {'spark': 3000, 'open': 200, 'teach': 300, 'copy': 0, 'keep': 100, 'ore': 200, 'talk': 2000}}]

if __name__ == '__main__':
    import hashlib
    import json
    import os
    import sys
    D = os.path.dirname(os.path.abspath(__file__))
    sys.path[:0] = [D, D + '/../src']
    import disaster_engine_candidate as G
    j = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    W = tech_mini()
    w = G.World(W)
    open(D + '/tech_mini_world.json', 'w').write(j(W))
    open(D + '/tech_configs.json', 'w').write(j(CONFIGS))
    open(D + '/tech_vectors.json', 'w').write(j([hashlib.sha256(j(G.run(w, c)).encode()).hexdigest() for c in CONFIGS]))
    print('寫好三個檔')

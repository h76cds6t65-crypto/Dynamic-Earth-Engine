"""測試用的小世界：二十四個縣、兩國、一條河、一座火山、一條颱風路徑。全部是編的。"""
import base64

Y = [-200, -100, 0, 100, 200, 300, 400, 500, 600]


def code(v):
    ch = lambda x: chr(35 + x // 90) + chr(35 + x % 90)
    return ch(v) if v < 100 else ch(100 + int(str(v)[:3]) - 100 + 900 * (len(str(v)) - 3))


def mini():
    n, k = 24, len(Y)
    at = [(27000 + (c % 6) * 180, 4900 + (c // 6) * 180) for c in range(n)]
    ed = [(c, c + 1) for c in range(n) if c % 6 < 5] + [(c, c + 6) for c in range(n - 6)]
    pop = [400000 + 90000 * (c % 5) for c in range(n)]
    adj = [sorted({b for a, b in ed if a == c} | {a for a, b in ed if b == c}) for c in range(n)]
    own = [[0, 1] if c % 6 < 3 else [0, 0, 2, 2] for c in range(n)]
    co = [[(300, 500, 650, 800, 900, 950)[c % 6], 20, 300 if c % 6 == 5 else 0, 700, 400 if c // 6 == 2 else 0, int(c // 6 == 2), 550, int(c % 6 == 5), 30000, 1000] for c in range(n)]
    return dict(
        v=1, Y=Y, B=[''.join(code(p * (6 + q) // 10) for p in pop) for q in range(k)], T=[''.join(code(9000 * (1 + q)) for _ in range(n)) for q in range(k)], E=[chr(35 + 60) * len(ed)] * k, EV=[0] + [round(2 * 10 ** (i / 13)) for i in range(89)], ed=[v for a, b in ed for v in (a, b, 220)], lk=['5' * n] * k,
        pt=[[x, y, x + 25, y + 10, x - 20, y - 15] for x, y in at], co=co, adj=adj, riv=[['試河', 3, [17, 16, 15, 14, 13, 12]]], cell=[v for x, y in at[::3] for v in (x + 30, y + 20, 80, -1, 1, 10, 60000)] + [28100, 5200, 88, 20, 0, 90, 30000], b=1030,
        trk=[[28300, 5600, 60, 28000, 5400, 110, 27800, 5200, 120, 27400, 5000, 70]], ty=40, vol=[['試山', 27300, 5000, 10, 7]], mask=dict(w=8, h=8, s=1, lo0=0, la0=0, d=base64.b64encode(bytes(8)).decode()),
        tech=dict(water=[-150] * n, brick=[-100] * n, paper=[100] * n, ship=[200] * n, steam=[350] * n, rail=[400] * n, electric=[450] * n, net=[550] * n), loss=[], own=own, pol={'1': [[[-9999, '甲國']], 1], '2': [[[-9999, '乙國']], 5]}, chill=[[0, 100]], cast=[], hold=[])


CONFIGS = [
    {}, {'seed': 9}, {'dial': {'quake': 0, 'erupt': 0, 'storm': 0, 'flood': 0, 'drought': 0, 'plague': 0, 'solar': 0}}, {'dial': {'quake': 3000, 'big': 1300, 'house': 2000, 'warm': 40, 'storm': 2500, 'wind': 1200, 'flood': 2500, 'drought': 2500, 'plague': 4000}}, {'off': ['state', 'trade'], 'dial': {'ahead': 150, 'heal': 500}},
    {'off': ['guard', 'chain'], 'dial': {'relief': 0, 'tough': 300, 'tax': 1600}}, {'add': [{'y': 50, 'k': 'quake', 'c': 7, 'mag': 82}, {'y': 60, 'k': 'storm', 'c': 11, 'wind': 130}, {'y': 70, 'k': 'flood', 'c': 14, 'size': 3}, {'y': 80, 'k': 'erupt', 'c': 8, 'vei': 7}, {'y': 90, 'k': 'plague', 'c': 0, 'fresh': 1}, {'y': 120, 'k': 'drought', 'c': 9, 'size': 3, 'years': 4}, {'y': 560, 'k': 'solar', 'c': 1, 'force': 3}]}]

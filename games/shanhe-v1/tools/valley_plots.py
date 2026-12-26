"""把示範河谷原本畫好的地塊，整理成地圖和 3D 地形共用的一份。
用法：python3 -m tools.valley_plots。讀 page/world.json、page/history.json，寫 content/tile/valley.json 和 page/valley.json（內容相同）。
每一塊地的邊界照原本的線，不改；相鄰的兩塊共用同一串點。"""
import json, math, pathlib
B = pathlib.Path(__file__).resolve().parent.parent
def rings(C, k):
    """圍住第 k 塊地的線接成一圈，取最大的那一圈。方向都轉成一樣的。"""
    L = [(c[2:] if c[0] == k else [v for i in range(len(c) - 2, 1, -2) for v in c[i:i + 2]]) for c in C if (c[0] == k) != (c[1] == k)]; o = []
    while L:
        r = L.pop(0)
        while r[:2] != r[-2:]:
            n = next((i for i, c in enumerate(L) if c[:2] == r[-2:]), None)
            if n is None: break
            r = r + L.pop(n)[2:]
        o.append(r[:-2] if r[:2] == r[-2:] else r)
    a = lambda p: abs(sum(p[i] * p[(i + 3) % len(p)] - p[(i + 2) % len(p)] * p[i + 1] for i in range(0, len(p), 2)))
    return max(o, key=a)
def main():
    D = json.loads((B / 'page/world.json').read_text('utf-8')); H = json.loads((B / 'page/history.json').read_text('utf-8')); V = D['valley']; n = len(V['plots']); va, vb = V['va'], V['vb']; r = V['roads'][0]
    j = min(range(0, len(r) - 2, 2), key=lambda i: math.hypot(r[i] - va[0], r[i + 1] - va[1])); dx, dy = r[j + 2] - r[j], r[j + 3] - r[j + 1]; l = math.hypot(dx, dy)
    o = dict(c=D['vp'] - 1, q=V['q'], w=int(V['km'] * 1e6), k=177, rw=int(V['bw'] * V['km'] * 1e6), u=[round(dx / l * 1024), round(dy / l * 1024)], va=va, vb=vb, roads=V['roads'], bridge=V['bridge'], river=V['river'],
             plots=[rings(V['C'], i + 1) for i in range(n)], **{'c_': [p['x'] for p in V['plots']]}, h=[round(p['h'] * 1000) for p in V['plots']], sd=[p['sd'] for p in V['plots']], t=[p['t'] for p in V['plots']], fr=H['frank'])
    o['at'], o['c'] = o['c'], o.pop('c_'); t = json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    for f in ('content/tile/valley.json', 'page/valley.json'): (B / f).write_text(t, 'utf-8')
    print(n, '塊地', len(t), '字')
if __name__ == '__main__': main()

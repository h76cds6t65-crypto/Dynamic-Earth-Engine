"""把 content/world/farewell.txt 轉成 farewell.json，順便檢查。python3 -m tools.build_farewell"""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
FORM = 'band nomad tribe city kingdom dynasty nation'.split(); ERA = 'stone iron song clean now'.split(); SOC = 'forage tribe farm herd town'.split()
GV = {'狩獵採集社會': 'forage', '山林部落': 'tribe', '農耕村落': 'farm', '游牧社會': 'herd', '城鎮': 'town'}; EV = {'早期農村': 'stone', '古代': 'iron', '近古': 'song', '消毒之後': 'clean', '現代': 'now'}
YARD = 'cairn house jar row tower mound none church stele stone sky cliff tree'.split()
def need(ok, why):
    if not ok: raise SystemExit(why)
def rng(t): a, b = t.split('-'); return [int(a), int(b)]
def day(t):
    m = re.fullmatch(r'(-1|\d+|d|m)(?:\+(\d+))?', t); need(m, t); return [{'d': -2, 'm': -3}.get(m[1]) if m[1] in 'dm' else int(m[1]), int(m[2] or 0)]
def life():
    """docs/life_history.md 第 3 節的表：一歲內、十五歲前夭折的千分比，十五歲後再活幾年（乘十），母親每千次生產（乘十）"""
    base = json.loads((ROOT / 'content/saga/base.json').read_text('utf-8'))['cls']; o = {}
    for l in (ROOT / 'docs/life_history.md').read_text('utf-8').split('\n'):
        f = [x.strip() for x in l.strip('|').split('|')]
        if len(f) == 7 and f[0] in GV and f[1] in EV and '%' in f[3]:
            so, e = GV[f[0]], EV[f[1]]; k = [k for k, v in base[so][e].items() if v['name'] == f[2]]; need(len(k) == 1, l)
            o.setdefault(so, {}).setdefault(e, {})[k[0]] = [round(float(f[3][:-1]) * 10), round(float(f[4][:-1]) * 10), round(float(f[5].split()[0]) * 10), round(float(f[6]) * 10)]
    for so in base:
        for e in base[so]: need(set(o.get(so, {}).get(e, {})) == set(base[so][e]), f'life {so} {e}')
    return o, {so: {e: {k: v['name'] for k, v in d.items()} for e, d in x.items()} for so, x in base.items()}
def main():
    o = dict(schema=1, note='由 tools/build_farewell.py 產生，不要直接改', rite={}, turn=[], cause=[], guard=[], ref={}); cur = None
    for n, l in enumerate((ROOT / 'content/world/farewell.txt').read_text('utf-8').split('\n'), 1):
        if not l.strip() or l[0] == '#': continue
        f = [x.strip() for x in l.split('|')]; at = f'第 {n} 行：{l[:60]}'
        if l[0] == '@':
            need(len(f) == 7, at); cur = o['rite'][f[0][1:].strip()] = dict(form=f[1], era=f[2].split(), n=f[3], like=f[4], ref=f[5].split(), yard=f[6], r={}, s=[], b=[]); need(f[1] in FORM and f[6] in YARD and set(cur['era']) <= set(ERA), at)
        elif re.match(r'r\d', l):
            need(len(f) == 12 and f[11] in ('h', 'm', 'g'), at); cur['r'][f[0][1:]] = [f[1], *map(int, f[2:6]), *f[6:12]]
        elif f[0] == 's': need(4 <= len(f) <= 6, at); cur['s'].append([*day(f[1]), f[2], f[3], int(f[4]) if len(f) > 4 and f[4] else 0, int(f[5]) if len(f) > 5 and f[5] else 5])
        elif f[0] == 'b': need(len(f) == 4, at); cur['b'] = f[1:]
        elif f[0] == 'v':
            need(len(f) == 15, at); b, m = f[5].split(':'); o['turn'].append(dict(k=f[1], form=f[2].split(), era=f[3].split(), clim=f[4].split() if f[4] == '*' else [int(x) for x in f[4].split()], bel=b if not b.isdigit() else int(b), min=int(m), r=rng(f[6]), day=int(f[7]), body=f[8], at=f[9], mark=f[10], bring=f[11], t=f[12], yard=f[13], src=f[14])); need(f[13] in YARD, at)
        elif f[0] == 'c': need(len(f) == 6, at); o['cause'].append([f[1], f[2].split(), f[3].split(), f[4], f[5]])
        elif f[0] == 'g':
            need(len(f) == 14, at); o['guard'].append(dict(k=f[1], n=f[2], form=f[3].split(), tech=[] if f[4] == '*' else f[4].split(), era=f[5].split(), so=f[6].split(), clim=f[7].split() if f[7] == '*' else [int(x) for x in f[7].split()], r=rng(f[8]), of=f[9], v=int(f[10]), by=f[11], t=f[12], src=f[13]))
        elif f[0] == 'q': o['ref'][f[1]] = [f[2], f[3] if len(f) > 3 else '']
        else: need(0, at)
    for k, r in o['rite'].items():
        need(r['b'] and r['s'] and r['r'] and all(x in o['ref'] for x in r['ref']), k); need(not any(v[-1] == 'h' for v in r['r'].values()) or any(o['ref'][x][1] for x in r['ref']), k + ' 標了 h 卻沒有網址')
    for k, r in o['rite'].items():
        for x in map(int, r['r']): need(any(q[0] == -2 and q[1] < 2 and q[4] <= x <= q[5] for q in r['s']), f'{k} 第 {x} 階沒有下葬那一步')
    for g in o['cause']: need(set(g[1]) <= set(FORM + ['*']) and set(g[2]) <= set(ERA + ['*']) and g[4] in 'hmg', g)
    for g in o['guard']: need(set(g['form']) <= set(FORM + ['*']) and set(g['era']) <= set(ERA + ['*']) and set(g['so']) <= set(SOC + ['*']) and g['src'] in ('h', 'm', 'g'), g)
    o['life'], o['cls'] = life(); s = json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    for p in ('content/world/farewell.json', 'page/farewell.json'): (ROOT / p).write_text(s, 'utf-8')
    print(f"{len(o['rite'])} 套規矩，{sum(len(r['r']) for r in o['rite'].values())} 種階層，{sum(len(r['s']) for r in o['rite'].values())} 個步驟，{len(o['guard'])} 樣預防，{len(o['cause'])} 種走法；{len(s.encode()) // 1024} KB")
if __name__ == '__main__': main()

"""把 content/world/heir.txt 轉成 heir.json，順便檢查。python3 -m tools.build_heir"""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
FORM = 'band nomad tribe city kingdom dynasty nation'.split(); ERA = 'stone iron song clean now'.split()
CODE = 'son any bro kin queen pick lot vote vice fight coup'.split(); LOW = 'gov war house dep'.split()
def need(ok, why):
    if not ok: raise SystemExit(why)
def rng(t): a, _, b = t.partition('-'); return [int(a), int(b or a)]
def main():
    o = dict(schema=1, note='由 tools/build_heir.py 產生，不要直接改', set={}, ref={}); cur = None
    for n, l in enumerate((ROOT / 'content/world/heir.txt').read_text('utf-8').split('\n'), 1):
        if not l.strip() or l[0] == '#': continue
        f = [x.strip() for x in l.split('|')]; at = f'第 {n} 行：{l[:60]}'; k = f[0]
        if l[0] == '@':
            need(len(f) == 7 and f[1] in FORM and set(f[2].split()) <= set(ERA) and f[6] in ('h', 'm', 'g'), at)
            cur = o['set'][f[0][1:].strip()] = dict(form=f[1], era=f[2].split(), n=f[3], like=f[4], ref=f[5].split(), src=f[6], w={}, t=[], s=[], p=[], x=[], l={})
        elif k == 'w':
            q = f[1].split(); w = dict(zip(q[::2], map(int, q[1::2]))); need(set(w) <= set(CODE) and sum(w.values()) == 1000, at); cur['w'] = {c: w.get(c, 0) for c in CODE}
        elif k == 'n':
            need(len(f) == 9, at); cur.update(kill=int(f[1]), abd=int(f[2]), term=int(f[3]), age=rng(f[4]), gap=rng(f[5]), fem=int(f[6]), nm=int(f[7]), kid=int(f[8]))
        elif k == 't': need(len(f) == 6, at); cur['t'] = f[1:]
        elif k == 's': need(len(f) == 4, at); cur['s'].append([int(f[1]), f[2], f[3]])
        elif k == 'p': need(len(f) == 3, at); cur['p'].append(f[1:])
        elif k == 'x': need(len(f) == 4 and f[3] in 'hmg', at); cur['x'].append(f[1:])
        elif k == 'l': need(len(f) == 5 and f[1] in LOW and f[4] in 'hmg', at); cur['l'][f[1]] = f[2:]
        elif k == 'r': o['ref'][f[1]] = [f[2], f[3] if len(f) > 3 else '']
        else: need(0, at)
    seen = {}
    for k, r in o['set'].items():
        need(r['w'] and len(r['t']) == 5 and r['s'] and r['p'] and r['x'] and set(r['l']) == set(LOW) and 'kill' in r, k); need(all(x in o['ref'] for x in r['ref']), k)
        need(r['s'] == sorted(r['s'], key=lambda q: q[0]), k + ' 步驟沒有照日子排'); need(r['src'] != 'h' or any(o['ref'][x][1] for x in r['ref']), k + ' 標了 h 卻沒有網址')
        for e in r['era']: need((r['form'], e) not in seen, f'{k} 和 {seen.get((r["form"], e))} 重複'); seen[r['form'], e] = k
    for f in FORM:
        for e in ERA: need((f, e) in seen, f'少了 {f} {e}')
    s = json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    for p in ('content/world/heir.json', 'page/heir.json'): (ROOT / p).write_text(s, 'utf-8')
    print(f"{len(o['set'])} 套規矩，{sum(len(r['s']) for r in o['set'].values())} 個步驟，{sum(len(r['x']) for r in o['set'].values())} 種出事，{len(o['set']) * 4} 個往下的位子；{len(s.encode()) // 1024} KB")
if __name__ == '__main__': main()

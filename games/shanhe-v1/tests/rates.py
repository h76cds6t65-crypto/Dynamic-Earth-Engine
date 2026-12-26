"""算出各時代的母子死亡率，拿來和史料比。python3 -m tests.rates [每個時代幾次生產]
接生的人假設：15% 醫護（照護 74）、35% 有經驗的長輩（52）、35% 鄰居（30）、15% 沒有人（8）。這個比例是假設，會影響總平均。"""
import random, sys
from collections import Counter
from src import valley_candidate as V, life_candidate as L, genome_candidate as G
MIX = ((74, .15), (52, .35), (30, .35), (8, .15)); GEN = [(G.express(G.founder('d', f'c{i}', V.W['pool'])), G.express(G.founder('d', f'm{i}', V.W['pool']))) for i in range(400)]; WK = [27, 27, 28, 26, 26, 27, 27, 25, 24, 23, 27, 27, 28, 26, 27, 27, 26, 28, 27, 22]
def births(ei, care, n):
    E = L.T['eras'][ei]
    for i in range(n):
        g, m = GEN[i % 400]; k = f'{ei}|{i}|{care}'; z = L.rr(k, 1000, 'pos'); par = L.rr(k, 4, 'par'); age = 18 + L.rr(k, 25, 'age'); kit = set(L.bag(E, care)) | {t for t in E['tools'] if L.rr(k, 100, 'kit', t) < 58 - 9 * sum(L.T['tools'][t][2].values())}
        x = L.lab_new(k, g, m, 'mf'[i % 2], WK[L.rr(k, 20, 'ga')], 88, 'ok' if z < 846 else 'back' if z < 956 else 'breech' if z < 992 else 'trans', par, 58, 280, age, care, int(care > 10), 0, ei, kit, 1, int(L.rr(k, 1000, 'tox') < (24 if par else 58) + (22 if age >= 35 else 0)))
        while x['st'] != 'name': L.lab_act(x, L.lab_auto(x))
        yield x, g
def year(ei, xs):
    """把活下來的孩子放進同一個家，走 36 旬。母親不在的，由父親帶。"""
    s = V.genesis('cal', 'observer', None, None, dict(k=L.EK[ei], die=1))
    for j, (x, g) in enumerate(xs):
        c = f'b{j}'; s['who'][c] = dict(name='x', sex=x['sex'], mother='luo-zhi', father='bob'); m = 'luo-zhi' if x['mom'] != 'dead' else 'none'
        s['people'][c] = dict(home='B', age=0, temper=[0] * 8, skill=[0] * 8, load=0, brk=0, hab=[], dna=s['people']['bob']['dna'], traits=[], vig=L.vigor(x, g), born={}, life=[], weak=0, baby=dict(m=m, f='bob', t=0, g=x['g'], w=x['w'], wl=[x['w']], feed='milk', night='turns', ill=0, tet=x['tet'], wrap=int('cloth' in x['kit'] or 'hide' in x['kit']), bond={'luo-zhi': 30}, mile=[], nat=[50] * 3))
    s['vill']['B']['kids'] += len(xs); first = 0
    for t in range(36):
        s['t'] = t; s['acc']['B']['cash'] = 10 ** 6; s['log'] = []
        for p in ('bob', 'luo-zhi'): s['people'][p]['load'] = 250
        L.infants(s); first = len(s['gone']) if t == 2 else first
    return first, len(s['gone']), Counter(z['why'] for z in s['gone'].values())
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12000; print('| 時代 | 母親過世 | 其中醫護在場 | 沒有人在場 | 生產中死產 | 出生後一個月 | 一年內 | 臍風 |\n|---|---|---|---|---|---|---|---|')
    for ei, E in enumerate(L.T['eras']):
        T = 0; M = 0; by = {}; still = br = 0; kids = []; why = Counter()
        for care, w in MIX:
            xs = list(births(ei, care, int(n * w))); T += len(xs); d = Counter(x['mwhy'] for x, _ in xs if x['mom'] == 'dead'); d['fever'] = sum(x['fever'] for x, _ in xs if x['mom'] != 'dead') / 1000 * E['fever'] / 100; d['weak'] = sum(x['mom'] == 'crit' for x, _ in xs) * .07; m = sum(d.values()); why += Counter(d); M += m; by[care] = m / len(xs) * 1000
            still += sum(x['dead'] and x['why'] == 'still' for x, _ in xs); br += sum(x['dead'] and x['why'] == 'breath' for x, _ in xs); kids += [z for z in xs if not z[0]['dead']]
        random.Random(1).shuffle(kids); q = [year(ei, kids[a:a + 150]) for a in range(0, min(len(kids), 3000), 150)]; nb = min(len(kids), 3000); b = br / (len(kids) + br); one = b + (1 - b) * sum(z[0] for z in q) / nb; yr = b + (1 - b) * sum(z[1] for z in q) / nb; tet = sum(z[2]['tet'] for z in q) / nb
        print(f"| {E['name']} | {M / T * 1000:.0f}‰ | {by[74]:.0f}‰ | {by[8]:.0f}‰ | {still / T * 1000:.0f}‰ | {one * 1000:.0f}‰ | {yr * 1000:.0f}‰ | {tet * 1000:.0f}‰ |")
        print(f"<!-- 母親死因 " + '、'.join(f"{L.T['why'][k][0]} {v / T * 1000:.1f}‰" for k, v in why.most_common()) + ' -->')

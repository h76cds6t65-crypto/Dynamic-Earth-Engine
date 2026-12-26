"""出生與死亡：每一種政體、每一種人家，怎麼防死、怎麼送人。

地圖上的一縣一年 → 這裡有哪幾種人家 → 每一種人家照哪一套規矩、花多少、守多久、用得到哪些預防。
規矩的文字在 content/world/farewell.txt，這支只做挑選和計算。只讀地圖的資料，不寫回去。

想法：
1. 採集、部落、放牧的人住在別人的國家裡，照自己的規矩送人；種田的和城裡的人照那一國的規矩。
2. 規矩看政體和時代；同一套規矩裡，每一種階層下葬的日子、花費、守喪、葬的地方都不同。
3. 信仰和氣候會讓規矩改樣子：信白石誓的當天就葬，沙地裡的身子自己會乾。
4. 預防要兩個條件：這裡有人會，而且這一家用得到。

全部整數，只用標準函式庫。網頁版 page/farewell_core.js 逐函式對應，tests/test_farewell.py 比對兩邊。
史料和假設寫在 docs/map/FAREWELL_RULES.md。
"""
import json, pathlib
from . import world_candidate as X
RANK = dict(head=4, lord=4, chief=4, official=4, merchant=3, owner=2, artisan=2, common=2, tenant=1, labor=1, low=1, hand=1, bond=0)
SHARE = X.World.CLS                                                # 各種人家的多少，和抽出生同一張表
OLD, MID = ('stone', 'iron'), ('song', 'clean')
KIDS, BABY = 40, 3                                                 # 一到十四歲過世的平均活四年、不滿一歲的平均活三個月（單位是十分之一年）
def fits(l, v): return l[0] == '*' or v in l

class Farewell:
    def __init__(s, w, F):
        s.w, s.F = w, F; s.by = {(r['form'], e): k for k, r in F['rite'].items() for e in r['era']}
    def bel(s, c, y):
        """這一縣的人信什麼，百分比。編號照 lore.json 的 faith"""
        q = s.w.q(y); return {int(b): ord(v[q]) - 35 for b, v in s.w.L['b'][c].items() if ord(v[q]) > 35}
    def form(s, c, y, so):
        """這種人家照誰的規矩。so 是空的代表當家的那一家"""
        f, e = s.w.form(c, y), s.w.era(c, y)
        if so in ('forage', 'tribe', 'herd'): return dict(forage='band', tribe='tribe', herd='nomad')[so]
        if so and f == 'band': return 'tribe'
        if so and f == 'nomad': return 'tribe' if e in OLD else 'kingdom' if e in MID else 'nation'   # 草原國家裡種田、住城的人
        return f
    def key(s, c, y, so):
        f, e = s.form(c, y, so), s.w.era(c, y); return s.by.get((f, e)) or s.by['nation', 'now' if e == 'now' else 'clean']
    def houses(s, c, y):
        """這裡有哪幾種人家：[社會, 階層, 叫什麼, 第幾階, 千分之幾]"""
        e = s.w.era(c, y); o = []
        for so, w in s.w.ways(c, y).items():
            l = s.F['cls'][so].get(e)
            if not l: continue
            t = sum(SHARE[k] for k in l)
            for k, n in l.items(): o.append([so, k, n, RANK[k], w * SHARE[k] // t])
        if s.w.own(c, y): o.insert(0, ['', '', '當家的那一家', 5, 0])
        return o
    def turn(s, c, y, f, r):
        """信仰、氣候讓規矩改樣子。照順序，第一個對上的算"""
        e = s.w.era(c, y); z = s.w.D['P'][c]['y']; b = s.bel(c, y)
        for t in s.F['turn']:
            if not (fits(t['form'], f) and fits(t['era'], e) and fits(t['clim'], z) and t['r'][0] <= r <= t['r'][1]): continue
            if t['bel'] == 'look':
                if s.w.look(c, y) < t['min']: continue
            elif t['bel'] != '*' and b.get(t['bel'], 0) < t['min']: continue
            return t
        return None
    def row(s, k, r):
        """同一套規矩裡最接近的階層；一樣近就用低的"""
        R = s.F['rite'][k]['r']; return R[str(min((int(x) for x in R), key=lambda x: (abs(x - r), x)))]
    def rite(s, c, y, so, r):
        """這種人家怎麼送人"""
        k = s.key(c, y, so); R = s.F['rite'][k]; a = s.row(k, r); t = s.turn(c, y, R['form'], r); day = t['day'] or a[1] if t else a[1]; mo = a[2]; st = []
        for n, p, name, txt, lo, hi in R['s']:
            if not lo <= r <= hi: continue
            if n >= 0:
                d = n + 1 if 0 < n < 7 else n                       # 當天是第一天，隔天是第二天
                if t and day < d <= a[1]: continue                 # 提早下葬，中間的步驟就沒有了
            elif n == -1: d = -1
            elif n == -2:
                if 14 <= p <= 100 and p > mo: continue             # 守喪比較短的人家，不做後面的
                d = day + p
            else:
                if mo < 7: continue
                d = max(day, mo)
            st.append([d, name, txt])
        i = {id(x): j for j, x in enumerate(st)}; st.sort(key=lambda x: (x[0], i[id(x)]))
        g = dict(body=a[5], at=a[6], mark=a[7], bring=a[8])
        if t: g = {x: t[x] or g[x] for x in g}
        return dict(k=k, n=R['n'], like=R['like'], ref=R['ref'], who=a[0], day=day, mourn=mo, cost=a[3], men=a[4], **g, tale=a[9], src=a[10], yard=t['yard'] if t else R['yard'], turn=t['t'] if t else '', steps=st, birth=R['b'])
    def causes(s, c, y, so):
        """走法不同，送法也不同：[哪一種, 說明, 依據]"""
        f, e = s.F['rite'][s.key(c, y, so)]['form'], s.w.era(c, y); o = []; seen = set()
        for k, F, E, t, src in s.F['cause']:
            if k not in seen and fits(F, f) and fits(E, e): seen.add(k); o.append([k, t, src])
        return o
    def can(s, g, c, y):
        """這一縣會不會：空白分開的要全部會，斜線分開的會一樣就好"""
        return all(any(s.w.on(x, c, y) for x in t.split('/')) for t in g['tech'])
    def guards(s, c, y, so, r):
        """怎麼防：[編號, 用得到嗎]。2 用得到；1 這裡有，但輪不到這一家；0 是給更窮的人家的"""
        f, e, z = s.F['rite'][s.key(c, y, so)]['form'], s.w.era(c, y), s.w.D['P'][c]['y']; o = []
        for g in s.F['guard']:
            if not (fits(g['form'], f) and fits(g['era'], e) and fits(g['clim'], z) and (g['so'][0] == '*' or not so or so in g['so']) and s.can(g, c, y)): continue
            o.append([g['k'], 1 if r < g['r'][0] else 0 if r > g['r'][1] else 2])
        return o
    def life(s, so, e, cls):
        """[一歲內夭折, 十五歲前夭折（千分比）, 十五歲後再活（十分之一年）, 母親每千次生產（乘十）, 平均活幾年（十分之一年）]"""
        if not so: so, cls = ('town', 'official') if e != 'stone' else ('farm', 'lord')
        a, b, l, m = s.F['life'][so][e][cls]; return [a, b, l, m, (a * BABY + (b - a) * KIDS + (1000 - b) * (150 + l)) // 1000]
    def toll(s, c, y, pop, nxt):
        """這一縣一年大約生幾個、走幾個。pop 是現在的人口，nxt 是十年後的。假設各種人家的年紀分布都是穩定的"""
        e = s.w.era(c, y); o = dict(dead=0, baby=0, kid=0, mom=0); t = sum(h[4] for h in s.houses(c, y)) or 1
        for so, k, _, r, w in s.houses(c, y):
            if not so: continue
            a, b, _, m, z = s.life(so, e, k); d = pop * w * 10 // (t * z); o['dead'] += d; o['baby'] += d * a // 1000; o['kid'] += d * (b - a) // 1000; o['mom'] += d * m // 10000
        o['born'] = max(0, o['dead'] + (nxt - pop) // 10); o['grown'] = o['dead'] - o['baby'] - o['kid']; return o
    def yard(s, c, y):
        """外面看得到的墓地：[樣子, 有沒有大墓]。照這裡最多的那種人家"""
        w = s.w.ways(c, y); so = max(w, key=lambda k: (w[k], k)); a = s.rite(c, y, so, 2)['yard']; g = s.w.own(c, y); big = 0
        if g and s.w.H['pol'][str(g)]['cap'] - 1 == c: k = s.key(c, y, ''); big = int(s.F['rite'][k]['yard'] == 'mound' and not s.turn(c, y, s.F['rite'][k]['form'], 5))
        return [a, big]
def load(page): p = pathlib.Path(page); return Farewell(X.load(p), json.loads((p / 'farewell.json').read_text('utf-8')))

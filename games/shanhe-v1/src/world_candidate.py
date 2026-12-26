"""接點：地圖上的一縣、一年，對住在那裡的人是什麼樣的處境。

地圖那邊有七千年的世界，人物這邊有一個人的一生。這支只做中間那一段：讀地圖的資料，算出
時代、社會、哪一國、這一年發生什麼、地勢、這個人的 DNA。只讀，不寫回去，也不抽新的災。

守的規則（v0.11）：
- 時代只看當地現在會什麼，不看公元幾年。同一年，兩個縣可以是兩個時代（E057、E124、E313）。
- 失傳就是退回去。會消毒的人都死了，這裡就不再是「消毒之後」（E313）。
- 災只有地圖上那一場，編號相同，不另外抽（E148、E163）。
- facts() 一次只給一年。人物那邊最多先領七年，放在規則裡等，view() 不會說（E022、E083、E289）。
- 人物的事另外記成收據，地圖的歷史一個字都不改（E093、E116、E309）。

全部整數，只用標準函式庫。網頁版 page/world_core.js 逐函式對應，tests/test_world.py 比對兩邊。
"""
import hashlib, json, pathlib
if __package__:
    from . import genome_candidate as G
else:
    import genome_candidate as G

ERAS = ('stone', 'iron', 'song', 'clean', 'now')
SOC = ('forage', 'tribe', 'farm', 'herd', 'town')
KINDS = ('quake', 'wave', 'slide', 'erupt', 'cold', 'storm', 'flood', 'drought', 'locust', 'plague', 'fire', 'solar')
Y0, Y1 = -4000, 2990            # 可以出生的年份。地圖的資料到公元三千年
CROP = {'cold': 1, 'drought': 1, 'locust': 1, 'flood': 0, 'erupt': 0, 'storm': 0}   # 會壞收成的災；1 是一連好幾年
SEAS = {'flood': (1, 2), 'storm': (1, 2), 'drought': (0,), 'locust': (1,), 'cold': (1,), 'fire': (0, 3)}  # 通常在哪一季；沒寫的四季都可能
# 值得一個普通人記得的技術。知識有幾百樣，日子真的變了的只有這些
FELT = ('farm', 'ditch', 'plough', 'pot', 'bronze', 'write', 'iron', 'ironpl', 'canal', 'brick', 'weave', 'cotton', 'silk', 'paper', 'print', 'porcelain', 'tile', 'wheelw', 'chain', 'champa', 'newcrop', 'road', 'ride', 'ship', 'powder', 'gun', 'exam', 'school', 'spinw', 'match', 'inoc', 'vacc', 'steam', 'mill', 'rail', 'telegraph', 'sewer', 'germ', 'sew', 'photo', 'phone', 'bulb', 'electric', 'bike', 'engine', 'film', 'radio', 'fert', 'tract', 'plane', 'antib', 'fridge', 'tv', 'polio', 'pill', 'pubsch', 'computer', 'cont', 'ac', 'pc', 'web', 'cellp', 'smartp', 'solar', 'llm', 'eco')
WALL = 'pali moatw rammed bast barb defend brickw hollow starf fortc wire shelt samx xbow treb gun'.split()
OWN = ('上渡城', '下渡莊')                          # 示範河谷兩岸，和地圖上標的名字一樣
WARE = ('城', '莊', '村', '寮', '營', '地')   # 天下那張圖的六個聚落，接在縣名後面


def d1(s, i): return ord(s[i]) - 35
def d2(s, i): return d1(s, i) * 90 + d1(s, i + 1)
def h32(*p): return int.from_bytes(hashlib.sha256('|'.join(map(str, p)).encode()).digest()[:4], 'big')
def last(a, y, i=0):
    """排好的清單裡，不晚於 y 的最後一筆。"""
    o = None
    for v in a:
        if v[i] > y: break
        o = v
    return o


class World:
    """get(檔名) 回傳那一份資料。檔名和 page/ 裡相同。"""
    def __init__(s, get, keys=None, names=None):
        s.D, s.H, s.Z, s.N, s.C, s.M, s.U, s.E, s.L, s.R = (get(f) for f in ('world.json', 'history.json', 'disaster.json', 'tech.json', 'culture.json', 'marks.json', 'turn.json', 'econ.json', 'lore.json', 'relief.json'))
        s.n = len(s.D['P']); s.Y = s.H['Y']; s.kind = [k[0] for k in s.Z['kind']]; s.st = {}; s.sp = {}
        if keys is None:
            if __package__: from . import tech_rules_candidate as T
            else: import tech_rules_candidate as T
            keys = T.KEYS; names = {k: T.NODES[k]['name'] for k in T.KEYS}
        s.K = {k: i for i, k in enumerate(keys)}; s.nm = names; s.by = [[] for _ in range(s.n)]
        for i, e in enumerate(s.Z['ev']):
            h = e['h']
            for j in range(0, len(h), 10): s.by[d2(h, j)].append((i, j))
        s.lost = {}
        for l in s.H['loss']:
            for t in l['t']:
                for i in range(0, len(l['c']), 3): s.lost.setdefault((t, l['c'][i]), []).append((l['c'][i + 1], l['c'][i + 2]))
        s.go = {}; a = s.Z['mv']
        for i in range(0, len(a), 10):
            k = (d2(a, i + 2), d2(a, i + 8)); v = (d2(a, i + 6), -d2(a, i + 4)); s.go[k] = max(s.go.get(k, v), v)

    # ---------- 那一縣、那一年 ----------
    def q(s, y):
        i = 0
        while i + 1 < len(s.Y) and s.Y[i + 1] <= y: i += 1
        return i
    def used(s, t, c, y): return y >= s.H['U'][t][c] and not any(a <= y < b for a, b in s.lost.get((t, c), ()))
    def look(s, c, y):
        """時代面貌，和地圖的 lookAt() 相同。−1 是採集營地。"""
        u = lambda t: s.used(t, c, y)
        return 7 if u(15) else 6 if u(12) and u(11) else 5 if u(9) else 4 if u(7) and u(8) else 3 if u(6) and u(5) else 2 if u(3) and (u(5) or u(4)) else 1 if u(1) else 0 if u(0) else -1
    def steps(s, k, c):
        """一樣技術在這一縣的經過：[(年, 狀態, 原因)]。"""
        z = s.st.get((k, c))
        if z is None:
            t = s.N['ev'][s.K[k]][c]; z = []; i = 0
            while i < len(t): b = d1(t, i + 3); z.append((d2(t, i) - 4000, d1(t, i + 2), b)); i += 6 if b in (5, 6) else 4
            s.st[k, c] = z
        return z
    def on(s, k, c, y): e = last(s.steps(k, c), y); return bool(e) and 3 <= e[1] <= 5
    def own(s, c, y):
        o = s.H['own'][c]; q = s.q(y); w = 0
        for j in range(0, len(o), 2):
            if o[j] > q: break
            w = o[j + 1]
        return w
    def rname(s, r, y): n = ''; return next((b for a, b in reversed(s.H['pol'][str(r)]['n']) if y >= a), n) if r else ''
    def era(s, c, y):
        """五個時代，只看當地用得起來的技術。這裡沒有一個地方讀公元幾年來當門檻。"""
        if s.on('antib', c, y) and s.used(13, c, y): return 'now'
        if s.on('germ', c, y): return 'clean'
        if s.used(6, c, y): return 'song'
        if s.used(3, c, y) or s.used(1, c, y) and s.own(c, y): return 'iron'
        return 'stone'
    def ways(s, c, y):
        """這裡的人怎麼過日子，各占多少分。五種社會在每個時代都可能有，狩獵採集不是比較早的階段（E150）。
        分數是設計值：照氣候地形的樣式（y）、高低、有沒有國家、面貌推的，沒有校準。"""
        p = s.D['P'][c]; k = s.look(c, y); e = s.era(c, y); g = s.own(c, y); hm = int(p['h'] * 1000 + .5)
        if k < 0: return {'forage': 1000}
        w = {}; w['herd'] = 0 if e == 'stone' else 620 if p['y'] == 3 else 90 if p['y'] in (4, 5) else 0
        w['town'] = 0 if e == 'stone' else (0, 15, 50, 110, 150, 330, 600, 640)[k]
        w['tribe'] = (520 if k <= 2 else 120) if not g else (90 if p['y'] in (2, 4, 6) or hm >= 600 else 15) // (3 if k >= 5 else 1)
        w['forage'] = 60 if k <= 1 else 20 if k <= 4 else 2
        if e in ('clean', 'now'): w['herd'] //= 2
        w['farm'] = max(80, 1000 - sum(w.values())); return {x: w[x] for x in SOC if w.get(x)}
    CLS = dict(lord=40, owner=520, tenant=360, bond=80, official=40, merchant=160, artisan=340, labor=380, chief=40, common=860, hand=180, head=40, low=100)
    def born(s, c, y, seed, cls):
        """生在哪一家由不得你：照這裡各種人家的多少抽。cls 是 base.json 的 cls 表。"""
        e = s.era(c, y); w = {k: v for k, v in s.ways(c, y).items() if e in cls[k]}; so = pickw(w, h32(seed, 'way')); return dict(so=so, era=e, cls=pickw({k: s.CLS[k] for k in cls[so][e]}, h32(seed, 'cls')))
    def coast(s, c, side): L = s.patch(c); return int(any(m < -3 for m in s.near(c, side)))
    def seat(s, c, y):
        """縣卡旁邊那一段：這裡、這時候。"""
        g = s.own(c, y); a = s.M['mb'][c]; q = s.q(y); tb = -1
        for j in range(0, len(a), 2):
            if a[j] > q: break
            tb = a[j + 1]
        return dict(c=c, y=y, q=q, look=s.look(c, y), era=s.era(c, y), ways=s.ways(c, y), own=g, realm=s.rname(g, y), tribe=tb, form=s.form(c, y), name=s.place(c, y), geo=int(s.R is not None))
    def place(s, c, y):
        """那一年這裡叫什麼。有文字以前是記號，有了以後會改名。縣的編號永遠不變。"""
        n = last(s.L['pn'][c], y, 1); m = last(s.M['pm'][c], y, 1); return n[2] if n else m[2] if m and m[2] else s.D['P'][c]['n']

    # ---------- 這一年發生了什麼 ----------
    def hits(s, c, y):
        o = []
        for i, j in s.by[c]:
            e = s.Z['ev'][i]
            if e['y'] != y: continue
            h = e['h']; k = s.kind[e['k']]; v = d2(h, j + 2); d = v if v < 4000 else 4000 + (v - 4000) * 10; f = d1(h, j + 4) * 4; b = 0 if k == 'plague' else d2(h, j + 7)
            if d < 3 and f < 4 and b < 3: continue
            se = SEAS.get(k, (0, 1, 2, 3)); t = s.go.get((c, i)); o.append(dict(i=i, k=k, d=min(d, 60000), f=f, b=min(b, 900), q=min(3, (d1(h, j + 8) * 12 // 10) // 3) if k == 'plague' else se[h32('q', i) % len(se)], to=-t[1] if t else -1))
        return sorted(o, key=lambda h: (h['q'], h['i']))
    def lift(s, c, y):
        """改過氣候以後，養得活的人是平常的千分之幾。沒改過就是 1000。"""
        if not s.Z.get('cl'): return 1000
        from src.climate_candidate import lift
        return lift(s.Z['cl'][c], y)
    def luck(s, c, y):
        """收成被大災壓到多低：0 荒年，1 歉收，−1 沒有大災，由當地自己的好壞年決定。"""
        r = -1
        for i, j in s.by[c]:
            e = s.Z['ev'][i]; k = s.kind[e['k']]
            if k not in CROP or not e['y'] <= y < e['y'] + (max(1, min(6, e['s'])) if CROP[k] else 1): continue
            h = e['h']; d = d2(h, j + 2); t = d1(h, j + 9) * 10; l = 0 if d >= 200 or t >= 400 else 1 if d >= 20 or t >= 100 else -1
            if l >= 0: r = l if r < 0 else min(r, l)
        return r
    def news(s, c, y):
        """這一年當地人都會知道的大事。最多三件。編號和地圖用的是同一個。"""
        o = []; q = s.q(y); g = s.own(c, y)
        if s.Y[q] == y and q:
            a = s.own(c, s.Y[q - 1])
            if a != g: o.append(dict(k='realm', i=f'R-{c}-{q}', a=s.rname(a, y - 1), b=s.rname(g, y)))
            l = s.C['L'][c]; now = was = -1
            for j in range(0, len(l), 2):
                if l[j] < q: was = l[j + 1]
                if l[j] <= q: now = l[j + 1]
            if was >= 0 and now != was: o.append(dict(k='lang', i=f'L-{c}-{q}', a=s.lname(was), b=s.lname(now)))
        for i, d in enumerate(s.Z['st']):
            if d[0] != g or not g: continue
            if d[3] == y and d[4] not in (8, 9): o.append(dict(k='fall', i=f'S-{i}', a=s.rname(g, y), b=('old', 'dis', 'poor')[d[4]] if d[4] < 3 else 'old'))
            elif d[2] == y and d[1] > 1: o.append(dict(k='rise', i=f'S-{i}n', a=s.rname(g, y), b=''))
        for v in s.U['log'][c]:
            if v[0] == y and s.U['kind'][v[1]] in ('begin', 'done'): o.append(dict(k='script', i=f'W-{c}-{y}', a='' if v[2] < 0 or v[2] == v[3] else str(v[2]), b=str(v[3])))
        for v in s.L['pn'][c]:
            if v[1] == y: o.append(dict(k='place', i=f'N-{c}-{y}', a=s.place(c, y - 1), b=v[2]))
        for v in s.E['mo'][c]:
            if v[0] == y and v[1]: o.append(dict(k='coin', i=f'M-{c}-{y}', a='', b=s.coin(v[1])))
        for v in s.C['mv'][c]:
            if v[1] == y and v[2] == 0 and v[7] >= 30: r = s.C['mr'][v[6]]; o.append(dict(k='come', i=f'V-{c}-{y}', a=s.D['P'][r['via']]['n'] if 'via' in r else '', b=str(v[7])))
        n = 0
        for k in FELT:
            if n == 2 or k not in s.K: continue
            z = s.steps(k, c)
            for j, e in enumerate(z):
                if e[0] > y: break
                if e[0] != y or y <= Y0: continue
                a = z[j - 1][1] if j else 0; up = 3 <= e[1] <= 5 and not 3 <= a <= 5; dn = 3 <= a <= 5 and e[1] >= 6 and e[2] != 13
                if up or dn: o.append(dict(k='tech' if up else 'lost', i=f'K-{k}-{c}-{y}', a=s.nm[k], b='')); n += 1; break
        return o[:3]
    def lname(s, i): l = s.C['lang'][i]; return s.D['P'][l['c']]['n'] + ('話' if l['f'] < 1 else '語')
    def coin(s, k):
        h = k.split('@')[0]; return {'紙': '紙鈔', '數': '數字錢'}.get(h) or (s.E['good'][h][0] if h in s.E['good'] and '@' not in k else h + ('錢' if '@' in k else ''))
    def facts(s, c, y): return dict(y=y, c=c, era=s.era(c, y), luck=s.luck(c, y), hits=s.hits(c, y), news=s.news(c, y))

    # ---------- 一國 ----------
    def lands(s, r, y): return [c for c in range(s.n) if s.own(c, y) == r]
    def form(s, c, y):
        """這裡是誰說了算：七種社會裡最像哪一種。看有沒有國家、會什麼、管幾縣，不看年份（E058、E122、E150）。"""
        g = s.own(c, y); k = s.look(c, y); herd = s.D['P'][c]['y'] == 3
        if not g: return 'band' if k < 0 else 'nomad' if herd and s.era(c, y) != 'stone' else 'tribe'
        cap = s.H['pol'][str(g)]['cap'] - 1
        if s.used(11, cap, y) and s.used(9, cap, y): return 'nation'
        if s.D['P'][cap]['y'] == 3: return 'nomad'
        n = len(s.lands(g, y)); return 'city' if n <= 3 else 'dynasty' if s.used(6, cap, y) and n >= 8 else 'kingdom'
    def realm_facts(s, c, y):
        """這一年整個國（沒有國家就是這一縣）受的災：倉裡少多少、死多少（千分比）、哪一場最重。"""
        g = s.own(c, y); l = s.lands(g, y) if g else [c]; w = sum(s.weight(x) for x in l); d = t = 0; big = (0, -1, '')
        for x in l:
            u = s.weight(x)
            for h in s.hits(x, y): d += h['d'] * u; big = max(big, (h['d'] * u, h['i'], h['k']))
            t += {0: 60, 1: 25}.get(s.luck(x, y), 0) * u
        return dict(y=y, food=min(60, t // w), ppl=min(300, d // w // 100), i=big[1], k=big[2], n=len(l))
    def weight(s, c): return max(1, s.D['P'][c]['p'] or 60)

    # ---------- 地勢 ----------
    def patch(s, c): return s.R['g'][c]
    def near(s, c, side):
        """以主聚落為中心，十八格乘十二格的範圍裡，地勢小圖上的高程（公尺）。"""
        g, k = s.R['g'][c], s.R['k'][c]; w = side * 9 // (18553249 * k // 65536) + 1; v = side * 6 // 18553249 + 1; return [d2(g, (i * 15 + j) * 2) - 2500 for i in range(max(0, 4 - v), min(8, 4 + v) + 1) for j in range(max(0, 7 - w), min(14, 7 + w) + 1)]
    def guard(s, c, y):
        """給地塊和城牆用的一串：面貌|這個面貌過了千分之幾|有沒有國家|是不是都城|十六樣城防和兵器會不會。"""
        q = s.q(y); k = s.look(c, s.Y[q]); g = s.own(c, y); a = b = q
        while a > 0 and s.look(c, s.Y[a - 1]) == k: a -= 1
        while b + 1 < len(s.Y) and s.look(c, s.Y[b + 1]) == k: b += 1
        return '|'.join(map(str, [k, 0 if k < 0 else (2 * (q - a) + 1) * 500 // (b - a + 1), int(bool(g)), int(bool(g) and s.H['pol'][str(g)]['cap'] == c + 1), ''.join(str(int(s.on(t, c, y))) for t in WALL)]))
    def geo(s, c, y):
        """給「天下」用的地勢字串，格式見 tile_candidate.geo()。"""
        n = s.place(c, y)[:4]; return f"{s.R['k'][c]:05d}{s.R['g'][c]}" + ','.join(OWN[i] if c == s.D['vp'] - 1 and i < 2 else n + w for i, w in enumerate(WARE))


def pickw(w, r):
    n = r % sum(w.values())
    for k, v in w.items():
        n -= v
        if n < 0: return k
def kin(c, role, g, elect, pool, path=None):
    """地圖上那個人的 DNA。同一條傳承線一代傳一代，往前最多追五代；選出來的人不是一家人，各自從族群裡抽。"""
    f = lambda t: G.founder('atlas', t, pool)
    if path:                                                       # 權力交接算出來的親戚：由遠到近的編號（heir_candidate.path()）
        x = f(f'{c}|{role}|{path[0]}')
        for i in path[1:]: x = G.child('atlas', f'{c}|{role}|{i}', x, f(f'{c}|{role}|{i}|m'))
        return G.encode(x)
    if elect: return G.encode(f(f'{c}|{role}|{g}|e'))
    a = max(0, g - 5); x = f(f'{c}|{role}|{a}')
    for i in range(a + 1, g + 1): x = G.child('atlas', f'{c}|{role}|{i}', x, f(f'{c}|{role}|{i}|m'))
    return G.encode(x)


# ---------- 收據：人物那邊過完的事，記在地圖旁邊，不改地圖 ----------
KIND = ('life', 'tile', 'polity', 'valley')
class Conflict(Exception): pass
def canon(x): return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
class Book:
    """一筆收據 {id, k, c, y0, y1, who, sx, rev, end, tx}。同一個編號：內容相同就當作沒發生；版本比較新才換；其他一律拒絕（E009、E290）。"""
    def __init__(s, rows=()): s.r = []; [s.add(x) for x in rows]
    def add(s, x):
        ok = type(x) is dict and set(x) == {'id', 'k', 'c', 'y0', 'y1', 'who', 'sx', 'rev', 'end', 'tx'} and x['k'] in KIND and all(type(x[k]) is int for k in ('c', 'y0', 'y1', 'rev', 'end')) and all(type(x[k]) is str for k in ('id', 'who', 'sx', 'tx')) and x['y0'] <= x['y1'] and 0 <= x['c'] < 573 and 0 < len(x['id']) <= 60 and len(x['who']) <= 12 and len(x['tx']) <= 200 and x['end'] in (0, 1) and x['rev'] >= 0
        if not ok: raise Conflict('BAD_ARGS')
        i = next((i for i, o in enumerate(s.r) if o['id'] == x['id']), -1)
        if i < 0: s.r.append(dict(x)); return 1
        o = s.r[i]
        if canon(o) == canon(x): return 0
        if o['end'] or x['rev'] <= o['rev'] or x['y0'] != o['y0'] or x['y1'] < o['y1'] or x['k'] != o['k']: raise Conflict('CONFLICT')
        s.r[i] = dict(x); return 1


def load(page):
    p = pathlib.Path(page); return World(lambda f: json.loads((p / f).read_text('utf-8')))

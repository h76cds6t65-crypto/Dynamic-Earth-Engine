"""軍隊：一支隊伍排起來多長、一天走幾里、一天吃多少、糧從哪裡來、斷了糧會怎樣。

只讀地圖的歷史、道路規則和氣候，不寫回去。一次出兵一天一步，算到打完或回家。全部整數，網頁的 march_core.js 逐函式相同。

想法只有四條：
1. 隊伍有長度。前鋒到了，殿後的還沒出門。路越窄、人越多，隊伍越長，一天能走的越少。
2. 人和牲口每天要吃。背得動的只有五天，車上再帶十天左右，剩下靠後面送，或在路上找。
3. 送糧的人也要吃。越遠，路上吃掉的越多；到了一個距離，送出去的剛好全部吃完，再多人也沒有用。
4. 天氣管很多事：下雪、爛泥、結冰、沒有草，都會讓上面三條一起變差。
"""
from . import climate_candidate as K
h32, clamp, tab, isqrt = K.h32, K.clamp, K.tab, K.isqrt
#            沒有國家  聚落  青銅  鐵器  印刷  火器  蒸汽  電力  生態
MOB = (40, 30, 25, 25, 20, 14, 30, 40, 6)                  # 全國最多拿得出千分之幾的人當兵。整串都從「採集」開始，用 look+1 去查
PACE = (17, 17, 17, 18, 18, 17, 20, 120, 160)              # 好路、好天氣，一天幾公里
QUAL = (70, 80, 100, 125, 150, 200, 420, 1500, 2600)       # 一個兵抵幾分
LOAD = (110, 110, 110, 115, 125, 220, 900, 4000, 5000)     # 一個兵一天要送來多少，十克一格。火器以後大半是彈藥，汽車以後大半是油
FOOD = (110, 110, 110, 110, 110, 115, 120, 150, 150)       # 其中吃的
CAV = (0, 0, 0, 120, 200, 150, 120, 0, 0)                  # 騎兵千分之幾（青銅時代是戰車，另外算）
GAR = (15, 12, 9, 9, 9, 8, 8, 4, 1)                         # 一縣守得住的人，千分之幾；都城加倍
GUNS = (0, 0, 0, 0, 1, 3, 5, 6, 6)                         # 一千人幾門重傢伙
#  名字   一趟載幾公斤 一天幾公里 自己一天吃幾百公克 幾個人 一輛占幾公尺
HAUL = (dict(k='porter', n='挑夫', cap=36, v=20, eat=12, men=1, len=2), dict(k='pack', n='馱馬', cap=110, v=26, eat=40, men=1, len=4), dict(k='ox', n='牛車', cap=540, v=16, eat=82, men=2, len=13), dict(k='wagon', n='馬車', cap=900, v=24, eat=170, men=2, len=16),
        dict(k='boat', n='木船', cap=20000, v=30, eat=80, men=7, len=0), dict(k='junk', n='海船', cap=120000, v=70, eat=600, men=50, len=0), dict(k='steamer', n='輪船', cap=600000, v=250, eat=4000, men=60, len=0), dict(k='train', n='火車', cap=250000, v=250, eat=25000, men=30, len=0), dict(k='truck', n='卡車', cap=3000, v=180, eat=600, men=2, len=50), dict(k='sled', n='雪橇', cap=450, v=24, eat=80, men=1, len=10))
HK = {h['k']: i for i, h in enumerate(HAUL)}
WALL = ((0, 6), (1, 14), (2, 45), (3, 90), (4, 130))       # 城牆是哪一種，平常要圍幾天
MODE = ('land', 'auto', 'water')                          # 只走陸路、怎麼快怎麼走、盡量坐船
FEED = ('line', 'live', 'both')                           # 靠後面送、靠當地找、兩樣都來
P = dict(STRIP=16, SHARE=80, GRAIN=250, OWN=350, CARRY=5, REST=6, TURN=2, MAXD=540, HURT=3, MINM=100, SELF=100)
EV = ('go', 'join', 'depot', 'short', 'starve', 'snow', 'mud', 'heat', 'cold', 'fever', 'raid', 'field', 'siege', 'relief', 'storm', 'win', 'lose', 'back', 'home', 'gone', 'river', 'forage', 'harvest')
SEAS = (300, 250, 200, 200, 350, 700, 900, 1000, 1000, 900, 650, 450)      # 北半球每個月田裡、倉裡找得到多少糧，千分之幾
def E(k): return clamp(k + 1, 0, 8)
isint = lambda v: isinstance(v, int) and not isinstance(v, bool)
def graft(own, Y, cap, war):
    """把打下來的縣寫進歸屬表。own：每縣 [第幾步, 國, …]；cap：國 → 都城（1 起算）；war：[{y, to, c:[縣…]}]。
    這一縣從下一個年份起歸 to，直到原本的歷史裡它下一次換人管，或打下它的國丟了自己的都城；之後照原本的走。回傳新的表"""
    N = len(Y); z = [list(v) for v in own]
    def row(v):
        o = []; j = 0; w = 0
        for q in range(N):
            while j < len(v) and v[j] <= q: w = v[j + 1]; j += 2
            o.append(w)
        return o
    X = {}; Z = {}
    def orig(c):
        if c not in X: X[c] = row(own[c]); Z[c] = list(X[c])
        return X[c]
    for e in sorted(war, key=lambda e: (e['y'], e['to'])):
        g = e['to']; k = cap[g] - 1; orig(k); q0 = next((q for q in range(N) if Y[q] > e['y']), N)
        for c in e['c']:
            x = orig(c)
            if c == k or q0 >= N: continue
            old = x[max(0, q0 - 1)]
            for q in range(q0, N):
                if x[q] != old or Z[k][q] != g: break
                Z[c][q] = g
    for c in Z:
        o = []; p = None
        for q, v in enumerate(Z[c]):
            if v != p: o += [q, v]; p = v
        if Z[c] != X[c]: z[c] = o
    return z
def warcheck(war, n, R):
    """檢查 war 這一段寫得對不對，不對就丟 ValueError"""
    if not isinstance(war, list) or len(war) > 40: raise ValueError('WAR')
    o = []
    for e in war:
        y, to, c = e.get('y'), e.get('to'), e.get('c')
        if not (isint(y) and K.Y0 <= y < K.Y1 and isint(to) and to in R and isinstance(c, list) and 1 <= len(c) <= 120 and len(set(c)) == len(c) and all(isint(v) and 0 <= v < n for v in c)): raise ValueError('WAR')
        o.append(dict(y=y, to=to, c=list(c)))
    return o
class March:
    """w 是 World、r 是 Roads、c 是 Climate。"""
    def __init__(s, w, r, c): s.w, s.r, s.c = w, r, c; s.lg = {}
    # ---------- 這一國、這一縣有什麼 ----------
    def on(s, k, c, y): return k in s.w.K and s.w.on(k, c, y)
    def folk(s, c, y): return s.r.folk[s.w.q(y)][c]
    def realm(s, g, y): q = s.w.q(y); return [c for c in range(s.r.n) if s.r.own[q][c] == g]
    def most(s, a, y):
        """從這一縣出兵，最多湊得到幾個人。沒有國家，只有自己這一縣。"""
        q = s.w.q(y); g = s.r.own[q][a]; k = E(s.r.look[q][a]); p = sum(s.r.folk[q][c] for c in s.realm(g, y)) if g else s.r.folk[q][a]; return max(50, p * (MOB[k] if g else MOB[k] // 2))
    def force(s, c, y):
        """這一縣守得住的人，還有全國趕得來的援軍。"""
        q = s.w.q(y); g = s.r.own[q][c]; k = E(s.r.look[q][c]); cap = bool(g) and s.w.H['pol'][str(g)]['cap'] == c + 1; m = clamp(s.r.folk[q][c] * GAR[k] * (2 if cap else 1), 80, 120000); return dict(g=g, k=k, cap=int(cap), home=m, help=clamp(s.most(c, y) // 5 - m, 0, 80000 if k >= 7 else 250000) if g else 0, wall=s.wall(c, y))
    def wall(s, c, y):
        f = s.w.guard(c, y).split('|'); k, own, cap, b = int(f[0]), f[2] == '1', f[3] == '1', f[4]; T = 'pali moatw rammed bast barb defend brickw hollow starf fortc wire shelt samx xbow treb gun'.split(); z = lambda t: b[T.index(t)] == '1'
        if k < 1: return int(k == 0 and z('pali'))
        if k > 5: return 0
        if z('starf') and own and 2 < k < 5: return 4
        if z('brickw') and own and (z('gun') or cap) and k > 2: return 3
        return 2 if z('rammed') or z('brickw') else int(z('pali'))
    def make(s, a, y, n):
        """一支 n 個人的隊伍裡有什麼：騎兵、戰車、重傢伙、車、馱馬、挑夫、馬。"""
        k = E(s.r.look[s.w.q(y)][a]); H = s.r.has; q = s.w.q(y)
        if s.herds(a, y) and k < 6: return dict(k=k, n=n, cav=n * 85 // 100, ch=0, gun=0, cart=n * 8 // 1000 + 1 if H['wheel'][q][a] else 0, t='ox', pack=n // 10 + 1, port=0, horse=n * 3, ox=n * 16 // 1000, fly=0, tank=0, herd=1)      # 放牧的人：幾乎人人騎馬，羊群跟著走
        cav = n * CAV[k] // 1000 if s.on('ride', a, y) else 0; ch = n * 15 // 1000 if k == 2 and s.on('horse', a, y) else 0; gun = n * GUNS[k] // 1000; car = bool(H['wheel'][q][a]); hs = bool(H['horse'][q][a]) or s.on('ride', a, y)
        if k >= 7 and H['engine'][q][a]: return dict(k=k, n=n, cav=0, ch=0, gun=gun, cart=n * 60 // 1000 + 1, t='truck', pack=0, port=0, horse=0, ox=0, fly=int(s.on('plane', a, y)), tank=n * 8 // 1000, herd=0)
        t = 'wagon' if car and hs and k >= 4 else 'ox' if car else 'pack' if hs else 'porter'; cart = n * 20 // 1000 + 1 if car else 0; pack = n // 7 + 1 if t == 'pack' else 0; port = n // 4 + 1 if t == 'porter' else 0
        return dict(k=k, n=n, cav=cav, ch=ch, gun=gun, cart=cart, t=t, pack=pack, port=port, horse=cav * 13 // 10 + ch * 2 + gun * 6 + (cart * 3 if t == 'wagon' else 0) + pack, ox=cart * 2 if t == 'ox' else 0, fly=0, tank=0, herd=0)
    def herds(s, a, y): w = s.w.ways(a, y); return w.get('herd', 0) >= 350 and s.on('ride', a, y)
    # ---------- 隊伍有多長 ----------
    def files(s, w): return clamp(max(3, w) * 10 // 11, 2, 8)      # 小徑兩邊的地也踩得過去，最窄兩個人並排
    def column(s, m, w):
        """照走的順序排：[什麼, 幾個, 幾個一排, 幾公尺]。w 是路寬幾公尺，沒有路算三公尺。"""
        f = s.files(w); c2 = clamp(w // 2, 1, 4); d = 2 if w >= 8 else 1; n, o = m['n'], []; cav = m['cav']; foot = max(0, n - cav - m['ch'] * 3 - m['gun'] * 8); L = lambda u, k, a, e: o.append([u, k, a, (k + a - 1) // a * e // 10]) if k > 0 else None
        if m['k'] >= 7:
            L('scout', n // 60 + 1, 1, 500); L('tank', m['tank'], 1, 500); L('truck', (n - n // 60) // 16 + 1, 1, 500); L('gun', m['gun'], 1, 500); L('supply', m['cart'], 1, 500); return o
        L('cav', cav // 2, c2, 38); L('foot', foot // 8, f, 16); L('chariot', m['ch'], d, 70); L('foot', foot - foot // 8 - foot // 10, f, 16); L('gun', m['gun'], 1, 160); L('cart', m['cart'], d, 130 if m['t'] == 'ox' else 160); L('pack', m['pack'], d, 40); L('porter', m['port'], max(1, f // 2), 20); L('foot', foot // 10, f, 16); L('cav', cav - cav // 2, c2, 38); return o
    def length(s, col): return sum(z[3] for z in col) * 5 // 4 + 40
    # ---------- 一天走多遠 ----------
    def road(s, l, y):
        """這一段路：(寬幾公尺, 路況 0 到 1000, 有沒有鋪面)"""
        if l[2] == 'road': r = s.r.at(l[6], y); return max(1, r['w']), (700 if r['k'] == 1 else 450 if not r['k'] else 550 + 450 * min(1000, r['t'] * 5 // 4) // 1000), int(r['k'] >= 4)
        return 3, 420, 0
    def pace(s, m, l, y, wx, L, cols=1):
        """一天幾公里。l 是那一段路，wx 是那天的天氣，L 是隊伍多長（公尺）。"""
        k = m['k']; t, rain, snow, mud = wx
        if l[2] in ('river', 'canal', 'sea', 'rail'):
            v = min(l[4], 300); return max(4, v * (600 if snow > 40 and l[2] != 'rail' else 1000) // 1000)
        w, q, pav = s.road(l, y); v = PACE[k] * 1000; v = v * q // 1000; f = s.r.E[l[6]]['f'] if l[6] >= 0 and l[2] == 'road' else 170; v = v * 100 // (100 + (f - 100) * (3 if k < 7 else 2) // 5)
        if m['t'] in ('ox',): v = v * 88 // 100
        if m['cav'] * 10 > m['n'] * 8: v = v * 3 // 2
        v = v * (1000 - mud * (12 if pav else 48) // 100) // 1000; v = v * (1000 - min(620, snow * 11)) // 1000
        if rain >= 25: v = v * 82 // 100
        if t > 310: v = v * 86 // 100
        if t < -150: v = v * 80 // 100
        if k < 7: v = max(v * 45 // 100, v - L // cols * 280 // 1000)
        return max(2, v // 1000)
    # ---------- 吃多少 ----------
    def grass(s, T, R, m): return T[m] >= 60 and R[m] >= 15 or T[m] >= 60 and R[(m + 11) % 12] >= 30
    def need(s, m, grass, deep=0):
        """一天要幾公斤：(全部, 其中人吃的)。有草的時候牲口自己吃一大半。"""
        k = m['k']; men = m['n'] + m['port'] + m['cart'] * 2 + m['pack'] // 3; f = men * FOOD[k] // 100; o = men * (LOAD[k] - FOOD[k]) // 100; h = m['horse'] * (2 if grass else 7) + m['ox'] * (1 if grass else 6)
        if m['herd']: f = f * (35 if grass else 55) // 100; h = 0 if grass or deep < 15 else m['horse'] * 3 // 2      # 喝馬奶、吃羊；馬自己刨雪找草，雪深過十五公分才要人餵
        return f + o + h, f
    # ---------- 補給線 ----------
    def haul(s, l, y, a):
        """這一段用什麼運：看是水路、鐵路還是陸路，看當地會什麼。"""
        q = s.w.q(y); H = s.r.has
        if l[2] == 'rail': return HK['train']
        if l[2] == 'sea': return HK['steamer'] if H['steams'][q][a] else HK['junk']
        if l[2] in ('river', 'canal'): return HK['steamer'] if H['steams'][q][a] and l[2] == 'river' and l[4] >= 150 else HK['boat']
        if H['engine'][q][a] and H['engine'][q][l[1]] and l[2] == 'road': return HK['truck']
        if l[2] == 'wild' or s.r.at(l[6], y)['k'] < 2: return HK['pack'] if H['horse'][q][a] or s.on('ride', a, y) else HK['porter']
        if not H['wheel'][q][a]: return HK['pack'] if H['horse'][q][a] else HK['porter']
        return HK['wagon'] if H['horse'][q][a] and s.r.look[q][a] >= 3 else HK['ox']
    def line(s, L, crew, y, a, slow=1000):
        """一條補給線送得到多少。L 是 [(那一段, 走了幾公里, 結冰了沒有)]，從後方排到前面；crew 是有幾個人在運；slow 是天氣讓車慢多少。
        從軍隊往回推：前面要一公斤，這一段路上要多送多少才夠自己吃，再乘上去。回傳 (一天送到幾公斤, 送一公斤要在後方裝幾公斤乘一千, [每一段 (用什麼, 幾公里, 幾個人, 幾輛)])。"""
        per = 1000; w = []; tot = 0
        for l, km, ice in reversed(L):
            if km <= 0: continue
            h = HAUL[(HK['sled'] if s.r.has['wheel'][s.w.q(y)][a] or s.on('ride', a, y) else HK['porter']) if ice else s.haul(l, y, a)]; v = h['v']
            if h['k'] in ('boat', 'junk', 'steamer', 'train'): v = min(v, max(8, l[4]))
            else: v = max(4, v * slow // 1000)
            d = 2 * km * 100 // v + P['TURN'] * 100; net = h['cap'] * 100 - h['eat'] * d // 10
            if net <= h['cap'] * 8: return 0, 0, []                       # 送到的不到一成：這條線等於沒有用
            u = per * d * 10 // h['cap']; tot += u * h['men'] // 100; w.append([HK[h['k']], km, u, h['men']]); per = per * h['cap'] * 100 // net
        if not tot: return 1 << 30, 1000, []
        F = crew * 10000 // max(1, tot); return F, per, [[k, km, F * u * n // 1000000, F * u // 1000000] for k, km, u, n in reversed(w)]
    # ---------- 找路 ----------
    def legs(s, y):
        q = s.w.q(y)
        if q not in s.lg:
            G = [[] for _ in range(s.r.n)]
            for l in s.r.legs(y): G[l[0]].append(l)
            s.lg = {q: G}
        return s.lg[q]
    def route(s, a, b, y, mode='auto', m=None):
        """行軍走哪裡：天數最少的那條。鐵路只有自己國內的能坐。沒有路的地方也走得過去，只是慢。"""
        G = s.legs(y); g = s.r.own[s.w.q(y)]; D, fr, V, todo = {a: 0}, {}, set(), {a}; k = m['k'] if m else 3
        def cost(l):
            t = l[2]
            if t == 'rail' and (not g[l[0]] or g[l[0]] != g[l[1]] or g[l[0]] != g[a]) or t in ('river', 'canal', 'sea') and mode == 'land': return None
            if t in ('river', 'canal', 'sea', 'rail'): v = min(l[4], 300) * (3 if mode == 'water' and t != 'rail' else 1); return l[3] * 1000 // v + (1500 if t != 'rail' else 1000)
            w, q, _ = s.road(l, y); f = s.r.E[l[6]]['f'] if t == 'road' else 170; v = PACE[k] * q // 1000 * 100 // (100 + (f - 100) * 3 // 5); return l[3] * 1000 // max(2, v) + 100
        while todo:
            c = min(todo, key=lambda x: (D[x], x)); todo.discard(c)
            if c == b: break
            V.add(c)
            for l in G[c]:
                if l[1] in V: continue
                z = cost(l)
                if z is not None and (l[1] not in D or D[c] + z < D[l[1]]): D[l[1]] = D[c] + z; fr[l[1]] = l; todo.add(l[1])
        if b not in D: return None
        o = []; c = b
        while c != a: o.append(fr[c]); c = fr[c][0]
        return o[::-1]
    # ---------- 出兵 ----------
    def plan(s, o):
        """o：a 從哪、b 打哪、y 年、d 第幾天出發（0 到 364）、n 幾人、mode 怎麼走、feed 吃什麼、crew 幾個人運糧（沒寫就是兵的一半）、guard 千分之幾的兵留在路上護糧、cut [(第幾天, 斷幾天)]、seed。"""
        a, b, y, d, n = (o[k] for k in 'abydn'); r = s.r.n
        if not all(type(v) is int for v in (a, b, y, d, n)) or not (0 <= a < r and 0 <= b < r and a != b and K.Y0 <= y <= K.Y1 - 10 and 0 <= d < 365): raise ValueError('BAD_ARGS')
        if not P['MINM'] <= n <= s.most(a, y): raise ValueError('MEN')
        mode, feed = o.get('mode', 'auto'), o.get('feed', 'both')
        if mode not in MODE or feed not in FEED: raise ValueError('BAD_ARGS')
        crew = o.get('crew', n // 2); cut = o.get('cut', [])
        gd = o.get('guard', 0)
        if type(gd) is not int or not 0 <= gd <= 400 or type(crew) is not int or not 0 <= crew <= n * 6 or type(cut) is not list or len(cut) > 8 or not all(type(x) is list and len(x) == 2 and all(type(v) is int and 0 <= v <= 400 for v in x) for x in cut): raise ValueError('BAD_ARGS')
        m = s.make(a, y, n); R = s.route(a, b, y, mode, m)
        if not R: raise ValueError('NO_WAY')
        return dict(a=a, b=b, y=y, d=d, n=n, mode=mode, feed=feed, crew=crew, guard=gd, cut=cut, seed=o.get('seed', 1)), m, R
    def run(s, o):
        """一天一步。回傳 plan、隊伍、路線、每一天的樣子、大事、結果。"""
        o, m, R = s.plan(o); a, b, y, d0, n, sd = (o[k] for k in ('a', 'b', 'y', 'd', 'n', 'seed')); q = s.w.q(y); own = s.r.own[q]; g = own[a]; T = s.force(b, y); men, foe = n, T['home']; help_ = T['help']; kf = T['k']; cum = [0]
        for l in R: cum.append(cum[-1] + l[3])
        end = cum[-1]; w0 = s.road(next((l for l in R if l[2] in ('road', 'wild')), R[0]), y)[0]; col = s.column(m, w0); L = s.length(col); hot = m['k'] >= 7; flat = sum(l[3] * (s.r.E[l[6]]['f'] if l[2] == 'road' else 170) for l in R) // max(1, end); cols = clamp(1 + n // 10000, 1, 6 if flat < 130 else 4 if flat < 170 else 2); food0 = s.need(m, True)[0]
        cap = n * P['CARRY'] * FOOD[m['k']] // 100 + m['cart'] * (3000 if m['t'] == 'truck' else 900 if m['t'] == 'wagon' else 540) + m['pack'] * 110 + m['port'] * 30; food = cap; pos = 0; mor = 700; phase = 0; F, evs, seen = [], [], {}; day = 0; sg = 0; need_sg = 0; cutn = 0; hun = 0; ate = 0; got_l = got_f = 0; dead = dict(hunger=0, ill=0, cold=0, fight=0); dep = [[0, 0]]; loss = 0; front = 0; ravage = {}; res = ''; rel = -1
        def leg(p):
            i = 0
            while i + 1 < len(R) and cum[i + 1] <= p: i += 1
            return i
        def say(k, *v):
            evs.append([day, k, *v])
        def kill(k, x):
            nonlocal men
            x = min(men, max(0, x)); men -= x; dead[k] += x; return x
        say(0, n)
        while day < P['MAXD']:
            i = leg(pos); l = R[i]; at = l[0] if pos - cum[i] < l[3] // 2 else l[1]; dd = d0 + day; yy = y + dd // 365; wx = s.c.day(at, yy, dd % 365, sd); Tm, Rm = s.c.year(at, yy); mo = s.c.month(dd)[0]; gr = s.grass(Tm, Rm, mo); mm = dict(m, n=men); want, eat = s.need(mm, gr, wx[2]); mv = 0; home = own[at] == g and g; fsh = 0
            # 走
            if phase in (0, 3):
                rest = day % P['REST'] == P['REST'] - 1 and not hot
                if not rest:
                    fz = l[2] in ('river', 'canal') and s.c.ice(at, yy, mo, int(l[2] == 'river'))      # 河凍住了，船走不了，人踩著冰走
                    if fz and day - seen.get('ice', -99) > 60: seen['ice'] = day; say(20, at)
                    mv = s.pace(mm, (l[0], l[1], 'wild', l[3], l[4], l[5], -1) if fz else l, y, wx, L * men // max(1, n), cols)
                    if hun > 1: mv = max(1, mv * 7 // 10)
                    pos = min(end, pos + mv) if phase == 0 else max(0, pos - mv)
            # 路上找糧：看人多不多、是不是收成以後、是不是走過了
            if o['feed'] != 'line':
                j = pos // 20; km2 = P['STRIP'] * max(8, mv if mv else 6); a_ = s.area(at); dens = min(400, s.r.folk[q][at] * 1000 // a_ * (3 if s.r.look[q][at] >= 1 else 2)); used = ravage.get(j, 0); k_ = SEAS[mo if s.c.lat[at] >= 0 else (mo + 6) % 12]; x = km2 * dens * P['GRAIN'] // 1000 * P['SHARE'] // 1000 * k_ * (P['OWN'] if home else 1000) // 1000 * max(0, 1000 - used) // 1000; x = min(x, eat * 14 // 10 + (0 if gr else want - eat)); fsh = x; ravage[j] = min(1000, used + (45 if mv else 60) + min(400, x * 120 // max(1, eat))); got_f += x
            # 後面送來的
            cutn = max(0, cutn - 1)
            for c0, cn in o['cut']:
                if day == c0: cutn = max(cutn, cn); say(10, cn, 1)
            lsh = 0; seg = []
            if o['feed'] != 'live':
                Q = [(R[j], min(R[j][3], pos - cum[j]), R[j][2] in ('river', 'canal') and s.c.ice(R[j][1], yy, mo, int(R[j][2] == 'river'))) for j in range(i + 1) if pos > cum[j]]; slow = clamp(1000 - wx[3] * 40 // 100 - min(500, wx[2] * 9), 250, 1000); cap_, per, seg = s.line(Q, o['crew'], y, a, slow); front += (18 * slow // 1000 + (160 if hot else 0) + (60 if l[2] in ('river', 'canal', 'sea', 'rail') else 0)) if front < pos else 0; lsh = 0 if cutn else min(cap_, want * 13 // 10) if front >= pos * 8 // 10 else min(cap_, want * 13 // 10) * front // max(1, pos); front = min(front, pos) if phase == 3 else front
                hos = sum(x for z, x, _ in Q if own[z[1]] != g or not g); raid = h32(day, b, sd + 5) % 1000
                if hos > 60 and not cutn and lsh and kf >= 1 and raid < min(60, hos // 12) * (13 if kf >= 3 else 8) // 10 * max(100, 1000 - o['guard'] * 5) // 1000 and phase in (0, 1, 2): cutn = 2 + h32(day, a, sd + 6) % 6; loss += lsh * 3; say(10, cutn, 0)
            got_l += lsh; ate += want; food = min(cap * 3 if phase in (1, 2) else cap, food + fsh + lsh) - want
            if food < 0:
                hun += 1; lack = min(1000, -food * 1000 // max(1, want)); food = 0; mor = max(0, mor - lack * 45 // 1000)
                if hun == 2: say(3)
                if hun >= 4: kill('hunger', men * min(45, (hun - 3) * 4) * lack // 1000000 + (men * (300 - mor) // 20000 if mor < 300 else 0))
                if hun == 6: say(4)
            else: hun = max(0, hun - 2); mor = min(800, mor + 4)
            # 病、冷、熱
            t = wx[0]; ill = 30 + (45 if phase in (1, 2) else 0) + (70 if t > 260 and Rm[mo] > 130 else 0) + hun * 10; ill = ill if m['k'] < 6 else ill // 3 if m['k'] < 7 else ill // 12; kill('ill', men * ill // 100000 + int(h32(day, 3, sd) % 100000 < men * ill % 100000))
            if t < -120: kill('cold', men * min(900, (-120 - t) * 5) * (1000 + hun * 300) // 1000 // 100000)
            for k_, c_, lim in (('snow', wx[2] > 25, 5), ('mud', wx[3] > 640 and l[2] in ('road', 'wild'), 6), ('heat', t > 320, 7), ('cold', t < -150, 8), ('fever', t > 260 and Rm[mo] > 130 and m['k'] < 6, 9)):
                if c_ and day - seen.get(k_, -99) > 30: seen[k_] = day; say(lim, at)
            # 糧倉：每走一百公里左右留一個
            if phase == 0 and pos - dep[-1][0] >= (110 if not hot else 300) and o['feed'] != 'live': dep.append([pos, day]); say(2, at, pos)
            # 到了：先打野戰，再圍城
            if phase == 0 and pos >= end:
                say(11 if foe * 10 > men * 3 and T['wall'] < 2 else 12, b); phase = 1; far = min(60, 12 + isqrt(help_) // 12); rel = day + far if help_ > 200 else -1; need_sg = max(1, WALL[T['wall']][1] * s.siege(a, y) // 1000)
                if T['wall'] < 2:
                    ok = s.fight(men * (1000 - o['guard']) // 1000, foe, m['k'], kf, mor, 90, day, b, sd); kill('fight', men * ok[1] // 1000); foe = foe * (1000 - ok[2]) // 1000
                    if not ok[0]: phase = 3; res = 'lose'; say(16)
                    else: need_sg = max(1, need_sg // 3)
            elif phase == 1:
                sg += 1000 * min(2, 1 + men // max(1, foe * 6)) // (1 + (hun > 2)); kill('fight', men * (2 if T['wall'] > 1 else 1) // 3000)
                if rel == day:
                    say(13, help_); ok = s.fight(men * (1000 - o['guard']) // 1000, help_ + foe // 3, m['k'], kf, mor, 105, day, b, sd + 1); kill('fight', men * ok[1] // 1000); rel = -1
                    if not ok[0]: phase = 3; res = 'lose'; say(16)
                    else: need_sg = need_sg * 7 // 10
                if phase == 1 and sg >= need_sg * 1000: kill('fight', men * (40 if T['wall'] > 1 else 15) // 1000); say(14); say(15); res = 'win'; phase = 2
                elif phase == 1 and (mor < 220 or men * 3 < n): phase = 3; res = res or 'quit'; say(17)
            elif phase == 0 and (mor < 160 or men * 5 < n * 2): phase = 3; res = 'quit'; say(17)
            elif phase == 3 and pos <= 0: say(18, men); res = res or 'quit'; F.append([phase, pos, men, food * 10 // max(1, want), lsh * 100 // max(1, want), fsh * 100 // max(1, want), *wx, mor, hun, int(cutn > 0)]); break
            F.append([phase, pos, men, food * 10 // max(1, want), min(999, lsh * 100 // max(1, want)), min(999, fsh * 100 // max(1, want)), *wx, mor, hun, int(cutn > 0)])
            if men < max(20, n // 50): say(19); res = 'gone'; break
            if phase == 2: break
            day += 1
        return dict(o=o, m=m, R=[list(l) for l in R], km=end, col=col, len=L, cols=cols, F=F, ev=evs, dep=dep, res=res or 'quit', men=men, dead=dead, foe=[T['home'], T['help'], T['wall'], T['g']], sum=dict(line=got_l, live=got_f, ate=ate, lost=loss), want=food0)
    def area(s, c): return max(100, s.w.D['P'][c]['km'])
    def siege(s, a, y):
        k = 1000
        for t, v in (('ladder', 850), ('treb', 800), ('cwt', 800), ('gun', 700), ('rifle', 500), ('plane', 400)):
            if s.on(t, a, y): k = k * v // 1000
        return k
    def fight(s, men, foe, k, kf, mor, edge, day, b, sd):
        """打一場：(贏了沒有, 自己傷亡千分之幾, 對方千分之幾)。"""
        x = men * QUAL[k] // 100 * (300 + mor) // 1000; z = max(1, foe * QUAL[kf] // 100 * edge // 100); r = clamp(x * 1000 // z * (800 + h32(day, b, sd + 9) % 401) // 1000, 50, 20000); return (1, clamp(90 * 1000 // r, 8, 300), clamp(r // 4 + 200, 250, 950)) if r >= 1000 else (0, clamp(150 + (1000 - r) // 3, 150, 480), clamp(r // 5, 10, 200))
    # ---------- 歷史上的仗 ----------
    def wars(s):
        """地圖的歷史裡，每一次一國的縣變成另一國的：[{y0, y, g 誰打的, f 打誰, cs 哪些縣}]。誰贏是歷史寫好的；怎麼走過去是這裡推的。"""
        r = s.r; o = []
        for q in range(1, len(s.w.Y)):
            G = {}
            for c in range(r.n):
                x, z = r.own[q - 1][c], r.own[q][c]
                if x and z and x != z: G.setdefault((x, z), []).append(c)
            for (x, z), cs in sorted(G.items()): o.append(dict(y0=s.w.Y[q - 1], y1=s.w.Y[q], g=z, f=x, cs=cs))
        return o
    def when(s, i, W): w = W[i]; return w['y1'] - 1 - h32(i, w['g'] * 64 + w['f'], 5) % max(1, min(9, w['y1'] - w['y0'] - 1))
    def past(s, i, W):
        """第 i 場仗怎麼打的：從最近、人最多的自己的縣出兵，打對方最要緊的那一縣，湊到剛好打得贏的人數。"""
        w = W[i]; r = s.r; q1 = s.w.q(w['y1']); u = h32(i, w['g'] * 64 + w['f'], 5); y = s.when(i, W); q = s.w.q(y); capf = s.w.H['pol'][str(w['f'])]['cap'] - 1; b = capf if capf in w['cs'] else max(w['cs'], key=lambda c: (r.folk[q][c], -c)); own = [c for c in range(r.n) if r.own[q][c] == w['g'] and c not in w['cs']] or [c for c in range(r.n) if r.own[q1][c] == w['g'] and c not in w['cs']]
        if not own: return None
        a = min(own, key=lambda c: (r.far(c, b) * 1000 // (80 + isqrt(r.folk[q][c]) // 2), c)); lat = s.c.lat[b]; mo = (7, 8, 7)[u // 16 % 3] if s.herds(a, y) else (2, 8, 3, 9, 7, 4)[u // 16 % 6] if lat < 420 else (4, 5, 6)[u // 16 % 3]; d = K.DAY0[mo] + u // 128 % 25; M = s.most(a, y); T = s.force(b, y); n0 = clamp((T['home'] + T['help']) * 12 // 10, P['MINM'] * 3, min(M, 100000 if s.r.look[q][a] >= 6 else 300000)); best = None
        for k in (10, 15, 22, 33, 50, 80):
            n = clamp(n0 * k // 10, P['MINM'], M)
            try: x = s.run(dict(a=a, b=b, y=y, d=d, n=n, crew=n, seed=i + 1))
            except ValueError: return None
            if best is None or x['res'] == 'win' or x['men'] * best['o']['n'] > best['men'] * n: best = x
            if x['res'] == 'win' or n >= M: break
        best['war'] = dict(i=i, g=w['g'], f=w['f'], n=len(w['cs']), cs=w['cs'], sure=int(best['res'] == 'win')); return best

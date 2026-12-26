"""長大：一天的時間怎麼分、長多高、認得多少字。照社會、時代、階級走不同的路，內容在 content/saga/grow.json。

孩子一天醒著、能分配的時間算 12 個小時：做活、讀書、照顧弟妹和家務、玩。底子由家裡決定，自己（或大人）只能挪一點。
身高每年照「吃得好不好、做得太多沒有」長；讀書的時間變成認得的字。JavaScript 版 web/grow_core.js 逐函式對應。
"""
import json
from src import genome_candidate as G, valley_candidate as V
from src import saga_candidate as S
X = json.loads((V.BASE.parent / 'saga' / 'grow.json').read_text('utf-8')); clamp = V.clamp


def band(y): return 0 if y < 7 else 1 if y < 10 else 2 if y < 13 else 3
EQ = dict(stone=98, iron=96, song=96, clean=97, now=100)  # 同樣吃得飽，病多的時代還是長得矮一點
def way(s): return X['way'][s['so']][s['era']][s['cls']]
def ref(sx, y): return X['ht'][sx][clamp(y, 0, 18)]
def gene(s, p):
    """基因給的高矮，千分比。"""
    a = s['p'][p]
    if not a['hg']: a['hg'] = 1000 + clamp(G.express(G.decode(a['dna']))['B01'] - 128, -70, 70) * 9 // 10
    return a['hg']
def tall(s, p):
    """大人的身高：基因，加上小時候那個家吃得好不好。"""
    a = s['p'][p]; q = clamp(1000 - max(0, 80 - S.cl(s)['gr']) * 15 // 10 - (100 - EQ[s['era']]) * 7 + S.roll(s, 21, 'ht', p) - 10, 860, 1020); a['ht'] = ref(a['sx'], 18) * gene(s, p) // 1000 * q // 1000
def past(s, p):
    """你出生以前就在家裡的孩子：補上他已經長的高度和認得的字。"""
    a = s['p'][p]; y = S.yr(s, p); q = clamp(60 + S.cl(s)['gr'] * 50 // 100, 86, 101); a['ht'] = ref(a['sx'], y) * gene(s, p) // 1000 * q // 100
    if y > 6: a['zi'] = min(3000, way(s)[a['sx']][band(y)][1] * X['read'].get(s['era'], 0) * (min(y, 18) - 6) * 7 // 10)
def hours(s, p):
    """[做活, 讀書, 照顧人和家務, 玩]，合起來 12 小時。"""
    a = s['p'][p]; y = S.yr(s, p)
    if y < 4: return [0, 0, 0, 12]
    h = list(way(s)[a['sx']][band(y)]); me = p == s['who']
    if me and s['flag'].get('school') and h[1] < 4: d = 4 - h[1]; h[1] = 4; h[0] = max(0, h[0] - d)
    if me and s['flag'].get('noschool'): h[0] = min(12, h[0] + h[1]); h[1] = 0
    if me and s['flag'].get('job'): h[0] = max(h[0], 8); h[1] = min(h[1], 1); h[2] = 0
    pl = 12 - sum(h)
    if pl < 0: h[0] = max(0, h[0] + pl); pl = 12 - sum(h)
    k = s['aim'] if me and S.stage(s, p) == 'child' else ''; t = {'food': 0, 'craft': 0, 'lore': 1, 'care': 2, 'play': 3}.get(k, -1); h.append(pl)
    if t == 1 and h[1] == 0: t = -1  # 沒有地方讀書，只能聽老人說
    for _ in range(2):  # 自己挪得動的，只有兩個小時
        if t < 0: break
        j = max((i for i in range(4) if i != t), key=lambda i: (h[i], i))
        if h[j] <= (2 if j == 0 and S.poorhome(s) else 0): break
        h[j] -= 1; h[t] += 1
    return h
def year(s):
    for p in S.home(s):
        a = s['p'][p]; y = S.yr(s, p)
        if y > 19 or y < 1: continue
        g = gene(s, p); h = hours(s, p); lim = (2, 4, 6, 8)[band(y)]; over = max(0, h[0] + h[2] // 2 - lim)
        q = max(74, clamp(86 + a['gr'] * 17 // 100, 88, 100) * EQ[s['era']] // 100 - over // 2)
        if not a['ht']: a['ht'] = ref(a['sx'], y) * g // 1000 * clamp(60 + a['gr'] * 55 // 100, 86, 102) // 100
        elif y <= 18:
            full = ref(a['sx'], y) * g // 1000 * EQ[s['era']] // 100; inc = max(0, ref(a['sx'], y) - ref(a['sx'], y - 1)) * g // 1000 * q // 100
            if a['gr'] >= 74 and a['ht'] < full * 97 // 100: inc += (full - a['ht']) // 14  # 吃得好，會追一點回來
            a['ht'] = min(a['ht'] + inc, full * 101 // 100)
        if y < 19: a['hh'].append(y * 10000 + a['ht'])  # 每年量一次
        if y < 4 or y > 17: continue
        if h[1]: a['zi'] = min(5200, a['zi'] + h[1] * X['read'].get(s['era'], 0) * (118 if 'curi' in a['tr'] else 100) // 100 * (100 - min(88, a['zi'] // 48)) // 100)
        elif a['zi'] and y > 9: a['zi'] = a['zi'] * 96 // 100
        if a['zi'] >= 900 and a['ed'] < 1: a['ed'] = 1
        if over >= 2: S.up(s, p, 'st', over); S.up(s, p, 'hp', -1)
        if p == s['who'] and 4 <= y < 18: S.learn(s, p, 'craft' if s['so'] == 'town' else 'food', h[0] // 4); S.learn(s, p, 'lore', h[1] // 3); S.learn(s, p, 'care', h[2] // 3)
def view(s, p):
    a = s['p'][p]; y = S.yr(s, p); return dict(h=hours(s, p), ht=a['ht'], ref=ref(a['sx'], y), zi=a['zi'], band=band(y))

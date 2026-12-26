"""科技規則：想出來要什麼、怎麼傳下去、什麼時候算忘了。樹上有哪些格寫在 tech_tree.py。

只用標準庫，全部是整數或四則運算，同樣的輸入一定得到同樣的結果；網頁的 haz_tech.js 逐步相同。
四條主線：
一、突破要材料、要底子、要一種想法。沒有那種想法，憑摸索也可能碰到，但機會只剩五十分之一。
二、想法自己也是樹上的一格。舊說法解釋不了的事累積夠多，才有人換一種想法；換了以後，別的東西才想得出來。
三、剛學會的東西還不熟，撐不起下一樣。做得越久越熟；靠手藝的東西熟得慢。斷過再學，要從頭熟起。
四、會的人和寫下來的書是分開記的。人死了看書，書沒了問人；兩樣都沒有，就是真的忘了，要重新想一次。
"""

import math
import re

try:
    from .tech_tree import BY, COAST, COURT, FUTURE, GIVEN, HURT, LANES, STUFF, TREE
except ImportError:
    from tech_tree import BY, COAST, COURT, FUTURE, GIVEN, HURT, LANES, STUFF, TREE

SK = list(STUFF)
F_ = ('name', 'year', 'need', 'stuff', 'mode', 'hard', 'hand', 'go', 'share', 'pop', 'life', 'aid', 'odd', 'gives', 'why')


def parse_(tree):
    """一行一格的文字變成資料。need 是一串「有一樣就行」的清單；live 是要一直有的那幾項。"""
    num = lambda s: float(s) if '.' in s else int(s or 0)
    pair = lambda s: {m[1]: int(m[2]) for m in (re.match(r'(.*?[a-z]|rockt2|print3d)(\d+)$', x) for x in s.split())}
    o = {}
    for l, b in enumerate(tree):
        for r in b.strip().split('\n'):
            k, *v = [x.strip() for x in r.split('|')]
            d = dict(zip(F_, v), lane=l)
            for f in ('year', 'hand', 'go', 'share', 'pop', 'life', 'hard'):
                d[f] = num(d[f])
            d['live'] = [p[:-1].split('/') for p in d['need'].split() if p.endswith('+')]
            d['need'] = [p.rstrip('+').split('/') for p in d['need'].split()]
            d['stuff'] = d['stuff'].split()
            d['aid'], d['odd'] = pair(d['aid']), pair(d['odd'])
            o[k] = d
    return o


NODES = parse_(TREE)


def order_():
    """排成先後：一格的底子、想法一定在它前面。"""
    o, left = [], list(NODES)
    while left:
        k = next(k for k in left if all(p in o for q in NODES[k]['need'] + [[NODES[k]['mode']]] for p in q if p))
        o.append(k)
        left.remove(k)
    return o


KEYS = order_()
KI = {k: i for i, k in enumerate(KEYS)}
OLD = ('farm', 'bronze', 'write', 'iron', 'canal', 'brick', 'print', 'powder', 'ship', 'steam', 'rail', 'electric', 'concrete', 'net', 'space', 'eco', 'star')      # 地圖上原本的十七格
# 可以改的數字
DIALS = {
    'spark': ('想出新東西多快', 1000, 0, 5000, '千分比', '同樣多的人，多久想出一樣'),
    'open': ('願不願意換想法', 1000, 0, 5000, '千分比', '越小，舊說法撐越久'),
    'teach': ('師傅肯不肯教', 1000, 0, 3000, '千分比', '一代帶出幾個徒弟'),
    'copy': ('抄書多勤', 1000, 0, 4000, '千分比', '會的人寫下多少'),
    'keep': ('書放得多久', 1000, 100, 5000, '千分比', '平常一百九十年壞掉一半'),
    'ore': ('材料好不好找', 1000, 0, 5000, '千分比', '越小，越容易斷料'),
    'talk': ('消息傳多遠', 1000, 0, 4000, '千分比', '鄰縣學得多快'),
    'ripe': ('多久才做得熟', 1000, 0, 4000, '千分比', '越大，剛學會的東西越久才撐得起下一樣'),
}
P = {
    'GEN': 25,                                  # 一代幾年
    'PUPIL': 2,                                 # 一個師傅一代多帶出幾個
    'LUCK': 1.8,                                # 人少時的運氣：三個師傅以下，一代之內可能全斷
    'SAFE': 5,                                  # 有書的時候，運氣的影響剩幾成
    'STUDY': 60,                                # 手邊有三本以上，一千年裡有幾次有人照書做出來（看書就會的那種）
    'HALF': 190,                                # 抄本放幾年剩一半：中世紀手抄本六七百年剩一成
    'BLIND': 20,                                # 沒有那種想法，機會剩千分之幾
    'HEARD': 4,                                 # 聽說別人做得出來，自己想出來快幾倍
    'BASE': 62500,                             # 最容易的一格要多少（人數開根號 × 年）
    'STEP': 2.4,                                # 每難一級乘幾倍
    'CRAFT': 2,                                 # 一千人裡，幾個是會自己動腦筋改做法的工匠
    'SLACK': 12,                                # 斷料以後，存貨撐幾年
    'IDLE': 120,                                # 用不上的手藝，還有千分之幾的人在學
    'ODD': 5500,                                # 換想法要累積多少解釋不了的事，乘上難度
    'RIPE': (12, 30, 60, 110),                  # 做幾年熟到一半：看書就會的、要一點手藝的、要學徒的、非師傅帶不可的
    'START': {0: 450, 1: 100, 2: 350, 3: 200, 4: 600, 11: 800, 12: 800},      # 一開始有多熟（千分比）：停過又做、自己想出來、跟鄰縣學、照書、逃難的人帶來、本來就會、從帳目長出來
    'ABLE': 600,                                # 底子熟到千分之幾，才全力撐得起下一樣
    'EYES': 100,                                # 看的人越多，怪事越多：讀書人開根號每多這麼多，快一倍
    'BURN': {'quake': 350, 'wave': 800, 'slide': 500, 'erupt': 700, 'cold': 0, 'storm': 350, 'flood': 750, 'drought': 0, 'locust': 0, 'plague': 0, 'fire': 850, 'solar': 0, 'war': 550},      # 受災最重的地方，書毀掉千分之幾
    'TOLL': {'quake': 1300, 'war': 1700, 'fire': 1300},      # 師傅多半住城裡，這幾種死得比一般人多
}
LIT = (('', 0), ('write', 4), ('school', 6), ('paper', 9), ('print', 30), ('movable', 50), ('news', 80), ('mill', 200), ('pubsch', 450), ('electric', 550), ('web', 850))      # 一千人裡幾個讀得懂書
COPY = (('', 0), ('write', 2), ('paper', 4), ('print', 14), ('movable', 22), ('journal', 30), ('mill', 40), ('web', 120))                                # 一千個識字的人，手上有幾本講這門的書
WROTE = (1000, 500, 180, 50)                    # 靠手藝的程度不同，寫得下來的只有千分之幾
READ = (1000, 420, 90, 12)                      # 光看書學得會的機會，千分之幾
GO = (1, 14, 30, 60, 110, 220)                   # 從鄰縣學會，一千年幾次（全部來往都通的時候）
WIRE = (('telegraph', 1), ('radio', 1), ('web', 3))      # 有這些，消息多傳幾倍


def pick(table, tech):
    """有哪幾樣就拿哪一級。"""
    v = table[0][1]
    for k, x in table:
        if k in tech:
            v = x
    return v


def hard(level):
    """這一級要累積多少（人數開根號 × 年）。"""
    v = P['BASE']
    for _ in range(int(level)):
        v = v * P['STEP']
    return v if level == int(level) else v * 1.549193338


def meet(v, k=60):
    """兩縣來往多密。v：一年幾馱的開根號。回傳千分比，有上限。"""
    return 1000 * v // (v + k)


def odds(rate, years):
    """一年 rate 的機會，過了 years 年碰到的機會。0..1"""
    v = rate * years
    return v / (1 + v)


def spark(craft, scholar, head, level, aid, mode, heard, odd):
    """一縣一年想出來的機會。craft、scholar：工匠和讀書人幾個（開過根號）；head：多靠讀書（千分比）；aid：幫得上忙的加幾成；mode：有沒有那種想法；odd：解釋不了的事攢了幾成（千分比）。"""
    v = craft * (1000 - head) + scholar * head
    v = v * (10 + aid) * odd * (P['HEARD'] if heard else 1) / 10000000
    return v / hard(level) if mode else v / hard(level) * P['BLIND'] / 1000


def pupils(men, want, years, hand, book, teach=1000, think=False):
    """過了 years 年，會的人有幾個（可以有小數，外面再抽籤取整）。want：這裡養得起幾個。"""
    if men <= 0:
        return 0
    if men > want:
        return want + (men - want) * P['GEN'] / (P['GEN'] + years)
    a = P['PUPIL'] * teach / 1000 * (10 - (0 if book else 5 if think else hand)) / 10
    return min(want, men * (1 + a * years / P['GEN']))


def grade(years, start, hand, ripe=1000):
    """做了 years 年，熟到千分之幾。start：一開始多熟。看書就會的熟得快，靠手藝的慢。"""
    t = P['RIPE'][hand] * ripe / 1000
    return 1000 - (1000 - start) * t / (t + years) if t + years > 0 else 1000


def shake(men, years, u, book=0):
    """人少的時候，差一兩個就差很多：有人沒收到徒弟，有人早死。有書的話，徒弟可以自己接下去，差得少。u：0..999。"""
    if men <= 0 or men >= 400:
        return men
    return men + (u - 500) / 500 * P['LUCK'] * (P['SAFE'] if book else 10) / 10 * math.sqrt(men * years / P['GEN'])


def rot(book, years, keep=1000):
    """沒有人再抄，過了 years 年還剩幾本。"""
    h = P['HALF'] * keep / 1000 * 1.443
    return book * h / (h + years)


def shelf(book, want, years):
    """有人抄，五十年補到該有的數目。"""
    return book + (want - book) * years / (years + 50) if want > book else book


def judge(men, book, readers, near, life):
    """倒退判定。沒有人會了，還剩什麼：
    'know' 還有人會 / 'run' 沒人會，舊東西還能動 / 'book' 只剩書，有人讀得懂 / 'near' 忘了，鄰縣還有人會 / 'lost' 真的忘了"""
    if men > 0:
        return 'know'
    if life > 0:
        return 'run'
    if book > 0 and readers > 0:
        return 'book'
    return 'near' if near else 'lost'


STATE = ('沒聽過', '聽說過', '會，做不出來', '會，口傳', '會，有書', '沒人會，舊的還能用', '只剩書', '忘了')
CAUSE = ('', '自己想出來', '跟鄰縣學的', '照書做出來', '逃難的人帶來', '天災', '國家垮了', '材料斷了', '底子沒了', '沒人接手', '書也沒了', '本來就會', '從帳目長出來', '被新的東西取代', '人太少，養不起')


GRADE = ((0, '粗做'), (450, '熟手'), (750, '精良'))      # 熟到千分之幾，叫什麼


def audit(nodes=NODES):
    """樹有沒有問題：底子要存在、不能繞圈、底子的年份不能比自己晚、每一格都想得到。回傳問題的清單。"""
    o = []
    for k, v in nodes.items():
        for p in [a for q in v['need'] for a in q] + ([v['mode']] if v['mode'] else []) + [a for a in v['aid'] if a not in ('plague', 'flood', 'quake')] + [a for a in v['odd'] if a not in ('chaos', 'trade')]:
            if p not in nodes:
                o.append(k + ' 用到不存在的 ' + p)
        for q in v['need']:
            if q and min((nodes[a]['year'] for a in q if a in nodes), default=-9999) > v['year']:
                o.append(k + ' 的底子比自己還晚')
        for s in v['stuff']:
            if s not in STUFF:
                o.append(k + ' 要不存在的材料 ' + s)
        if v['mode'] and nodes[v['mode']]['lane']:
            o.append(k + ' 要的想法不是想法')
        if not 0 <= v['hard'] <= 9 or v['hand'] not in range(4) or v['go'] not in range(6):
            o.append(k + ' 的數字超出範圍')
    for t in (BY, HURT):
        o += [k + ' 不在樹上' for k in t if k not in nodes]
    return o

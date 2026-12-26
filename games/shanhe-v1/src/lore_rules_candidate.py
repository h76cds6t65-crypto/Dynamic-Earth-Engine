"""傳說、信仰、文化的規則（候選模組，不寫入世界）。

事實只記一次，永遠不改。會變的是各地怎麼講它：一個講法是一串部件，每個部件從「照實」開始，
要走樣，必須說得出原因，而且親眼看過的人都不在了、理由又壓滿三代，或遇上夠大的事。
信仰是比例，一代一代慢慢移。文化不是設定出來的，是共同的信仰、傳說、口語、圖像、文字加起來有多像。

全部用整數，比例是千分比（信仰用十萬分比）。標「設計值」的常數沒有校準。
不讀時鐘、不用亂數，抽籤由呼叫的人做。
"""
P = dict(             # 設計值
    GEN=30,           # 一代幾年
    LIVE=3,           # 親眼看過的人和聽他們說過的人，幾代以內講法不會變
    HOLD=3,           # 慢的原因要壓滿幾代；同一個講法兩次改變之間也至少隔這麼久
    BIG=2,            # 夠大的事，一次最多改幾個部件
    REST=2,           # 兩件大事改同一個講法，至少隔幾代
    CLEAR=150,        # 口語變了不到千分之幾，當年的話還聽得懂，只會記不清，不會變成傳說
    READ=450,         # 寫下來的字和現在說的話差到千分之幾，一般識字的人就讀不懂
    WEAR=340,         # 名字和現在的詞差到千分之幾，就聽不出原意。和借音同一個數
    MOVE=9000,        # 信仰一代最多移動多少（十萬分比）
    FAITH=300,        # 新信仰到幾成，才收編得了老故事
    ALIKE=700,        # 和一個文化的核心有幾成像，才算同一個文化
    STAY=60,          # 已經是自己人，再多給一點餘地，免得在邊上跳來跳去
    BAND=5,           # 至少幾個縣一起不同，才算另一個文化
    TALES=2,          # 兩邊合起來不到幾則傳說時，傳說的分量照比例減
    TOWN=6,           # 地名：理由要壓滿幾代才改得動
    FIRM=10,          # 同一個地方兩次改名，至少隔幾代
    KIDS=500,         # 人名：信的人家，千分之幾會照信仰給孩子取名
    KEEP=600,         # 不信了以後，孫輩還照祖父母名字取的，千分之幾
    FUSE=830,         # 兩個文化的核心像到千分之幾，連續六代，就併成一個
)
PARTS = ('who', 'name', 'size', 'cause', 'place', 'when', 'deed')
OPTS = (              # 每個部件的樣子，0 一律是照實
    ('真有其人', '只剩名號', '祖先或英雄', '神', '新信仰的護法'),
    ('名字的意思還懂', '名字聽不懂了', '名字聽成別的詞'),
    ('記得數目', '數目變大', '數不清'),
    ('真正的原因', '說成天意', '說成怪物'),
    ('在原來的地方', '搬到身邊的山水'),
    ('記得哪一年', '很久以前', '天地剛開的時候'),
    ('照實的做法', '一個人就做成了', '併進別的故事'),
)
WHO, NAME, SIZE, CAUSE, PLACE, WHEN, DEED = range(7)
STAIR = {WHO, SIZE, CAUSE, WHEN}                      # 這幾樣一次只能走一階，不會一步登天

# 原因：名稱、是不是夠大的事、憑據一定要有的欄位
CAUSES = {
    'dim': ('看過的人都不在了，細節記不住', False, ('gone',)),
    'grow': ('一代一代越講越大', False, ('gone',)),
    'blur': ('當年的話聽不太懂了，照自己的意思補', False, ('drift',)),
    'worn': ('名字裡的詞變了，聽不懂原意', False, ('x', 'y')),
    'heard': ('名字聽起來像別的詞', False, ('a', 'b', 'x', 'y')),
    'fit': ('沒去過那裡，換成身邊的山水', False, ('far',)),
    'awe': ('說不出原因，用當地的信仰解釋', False, ('god', 'drift')),
    'root': ('當成自己的祖先', False, ('kin', 'drift')),
    'pray': ('立祠祭拜，拜久了成神', False, ('since',)),
    'time': ('年代越推越早', False, ('gone',)),
    'join': ('和另一個故事併在一起', False, ('with',)),
    'learn': ('跟鄰縣的講法', False, ('via',)),
    'text': ('印刷普及，照書改回來', False, ('book',)),
    'bring': ('商人和船家分來一座祠', False, ('via',)),
    'told': ('改說別的話，故事跟著翻過去', True, ('old', 'new')),
    'saint': ('朝廷追封', True, ('realm',)),
    'faith': ('新信仰把老故事收進去', True, ('god',)),
    'dig': ('挖到遺跡，年代和地點對上了', True, ('event',)),
}
MISTY = ('blur', 'awe', 'root')                       # 這三種要口語變得夠多才會發生
ORDER = ('told', 'saint', 'faith', 'dig')
LEVEL = ('還記得的事', '模糊的往事', '傳說', '神話')


def level(v):
    """這個講法離事實多遠。看內容，不看過了幾年：0 照實，1 只是記不清，2 傳說，3 神話。"""
    if v[WHO] >= 3 or v[WHEN] == 2 and v[CAUSE]:
        return 3
    if v[WHO] == 2 or v[NAME] == 2 or v[CAUSE] or v[DEED]:
        return 2
    return 1 if any(v) else 0


def fresh(v=None, year=0):
    return dict(v=list(v or [0] * len(PARTS)), last=None, big=None, since={}, year=year)


def proven(c):
    """有沒有憑據。沒有就不准改。"""
    r = c.get('ref') or {}
    return c['cause'] in CAUSES and all(r.get(k) is not None for k in CAUSES[c['cause']][2]) and (c['cause'] not in MISTY or r['drift'] >= P['CLEAR'])


def patience(mean, drift):
    """口語變得越多，傳說來得越快。mean 是口語變了三成時平均多等幾年。"""
    return mean * 300 // max(P['CLEAR'], drift)


def climbs(old, c):
    """人、數目、原因、年代一次只走一階。照書改、挖到遺跡和跟新信仰不受限；朝廷可以把真人追封成英雄，不能直接封神。"""
    return c['part'] not in STAIR or abs(c['to'] - old) <= 1 or c['cause'] in ('text', 'dig', 'faith') or c['cause'] == 'saint' and c['to'] == 2


def step(state, born, year, cands):
    """一個地方的一個講法，走到 year。born 是事情發生的那一年。
    cands 是 [{part, to, cause, ref, more}]，由引擎依當地情形提出；more 是三代以外再多等幾年。
    回傳 (新狀態, 改變清單)。"""
    s = dict(state, v=list(state['v']), since=dict(state['since']), year=year)
    log = []
    if year - born < P['LIVE'] * P['GEN']:            # 還有人親眼看過
        return s, log
    ok = [c for c in cands if proven(c) and s['v'][c['part']] != c['to'] and climbs(s['v'][c['part']], c)]

    def put(c, since):
        log.append(dict(year=year, part=c['part'], old=s['v'][c['part']], to=c['to'], cause=c['cause'], ref=c['ref'], since=since))
        s['v'][c['part']] = c['to']
        s['last'] = year
        s['since'] = {k: t for k, t in s['since'].items() if k[0] != c['part']}

    big = sorted((c for c in ok if CAUSES[c['cause']][1]), key=lambda c: ORDER.index(c['cause']))
    if big and (s['big'] is None or year - s['big'] >= P['REST'] * P['GEN']):
        kind, seen = big[0]['cause'], set()
        for c in big:
            if c['cause'] == kind and c['part'] not in seen and len(seen) < P['BIG']:
                seen.add(c['part'])
                put(c, year)
        s['big'] = year
    now = {}
    for c in ok:
        if not CAUSES[c['cause']][1] and s['v'][c['part']] != c['to']:
            k = (c['part'], c['to'], c['cause'])
            now.setdefault(k, (s['since'].get(k, year), c))
    s['since'] = {k: t for k, (t, _) in now.items()}
    if log or s['last'] is not None and year - s['last'] < P['HOLD'] * P['GEN']:
        return s, log
    due = []
    for i, (t, c) in enumerate(now.values()):
        w = P['HOLD'] * P['GEN'] + max(0, c.get('more', 0))
        if year - t >= w:
            due.append((-(year - t - w), i, t, c))
    if due:
        _, _, t, c = min(due, key=lambda d: d[:2])
        put(c, t)
    return s, log


def audit(born, first, log):
    """重播一個講法的整份紀錄，回傳 (問題清單, 最後的樣子)。"""
    e, v, last, big = [], list(first), None, None
    for y in sorted({x['year'] for x in log}):
        L = [x for x in log if x['year'] == y]
        kinds = {CAUSES.get(x['cause'], (0, None))[1] for x in L}
        if y - born < P['LIVE'] * P['GEN']:
            e.append((y, '還有人親眼看過就走樣'))
        for x in L:
            if not proven(x):
                e.append((y, '沒有憑據'))
            if v[x['part']] != x['old']:
                e.append((y, '接不上前一個樣子'))
            if not climbs(x['old'], x):
                e.append((y, '一步登天'))
            v[x['part']] = x['to']
            if not CAUSES[x['cause']][1]:
                if y - x['since'] < P['HOLD'] * P['GEN']:
                    e.append((y, '壓力沒滿三代'))
                if last is not None and y - last < P['HOLD'] * P['GEN']:
                    e.append((y, '離上次改變太近'))
        if kinds == {True}:
            if len(L) > P['BIG']:
                e.append((y, '一次改太多'))
            if big is not None and y - big < P['REST'] * P['GEN']:
                e.append((y, '兩件大事太近'))
            big = y
        elif len(L) > 1:
            e.append((y, '慢的原因一次只能改一個'))
        last = y
    return e, v


# ---------- 信仰 ----------
WHOLE = 100000


def turn(share, pull, years):
    """信仰的比例走過 years 年。share 加起來是十萬，pull 是每種信仰在這裡多有吸引力（千分比）。
    比平均更有吸引力的變多，其他的變少；一代最多移動 MOVE，所以換一個主要信仰至少要好幾代。"""
    s = list(share)
    while years > 0:
        d = min(P['GEN'], years)
        years -= d
        mean = sum(a * b for a, b in zip(s, pull)) // WHOLE
        g = [a * (b - mean) // 1000 * d // P['GEN'] for a, b in zip(s, pull)]
        up, cap = sum(x for x in g if x > 0), P['MOVE'] * d // P['GEN']
        if up > cap:
            g = [x * cap // up for x in g]
        s = [max(0, a + b) for a, b in zip(s, g)]
        s[s.index(max(s))] += WHOLE - sum(s)
    return s


# ---------- 地名：傳說和祠留在地圖上 ----------
BIGNESS = (1000, 1500, 2500, 4000)      # 地方越大，名字越不容易換（千分比）
TOPO = {                                # 為什麼改名：說明、是不是夠大的事、憑據
    'home': ('故事就在這裡發生，拿來叫地名', False, ('tale',)),
    'shrine': ('祠邊長出聚落，拿祠裡的神叫地名', False, ('tale', 'since')),
    'tower': ('寺塔成了地標', False, ('god',)),
    'court': ('朝廷賜名', True, ('tale', 'realm')),
    'respell': ('兩個字同音，寫著寫著換了字', False, ('a', 'b')),
}


def rename(state, year, cands, size=0):
    """一個地方的名字。state 是 dict(name, last, since)，cands 是 [{name, cause, ref, more}]。
    慢的理由要壓滿六代，地方越大越久；兩次改名至少隔十代。沒有理由就一直用下去，祠沒了、話換了都不影響。
    回傳 (新狀態, 改名紀錄或 None)。"""
    s = dict(state, since=dict(state['since']))
    ok = [c for c in cands if c['name'] != s['name'] and c['cause'] in TOPO and all((c.get('ref') or {}).get(k) is not None for k in TOPO[c['cause']][2])]
    now = {}
    for c in ok:
        k = (c['name'], c['cause'])
        now.setdefault(k, (s['since'].get(k, year), c))
    s['since'] = {k: t for k, (t, _) in now.items()}
    if s['last'] is not None and year - s['last'] < P['FIRM'] * P['GEN']:
        return s, None
    due = []
    for i, (t, c) in enumerate(now.values()):
        w = 0 if TOPO[c['cause']][1] else P['TOWN'] * P['GEN'] * BIGNESS[size] // 1000 + max(0, c.get('more', 0))
        if year - t >= w:
            due.append((-(year - t - w), i, t, c))
    if not due:
        return s, None
    _, _, t, c = min(due, key=lambda d: d[:2])
    log = dict(year=year, old=s['name'], new=c['name'], cause=c['cause'], ref=c['ref'], since=t)
    return dict(name=c['name'], last=year, since={}), log


# ---------- 人名：看出生那年信什麼，不看現在 ----------
def born_named(shares):
    """每一代新生兒裡，名字帶著這個信仰的有多少（千分比）。shares 是一代一代的信仰比例（千分比），舊的在前。
    信的人家有一半這樣取名；不信了，孫輩還有人照祖父母的名字取，所以名字比信仰消失得慢。"""
    o = []
    for i, x in enumerate(shares):
        o.append(max(x * P['KIDS'] // 1000, o[i - 2] * P['KEEP'] // 1000 if i > 1 else 0))
    return o


def living_named(shares):
    """現在活著的人裡，名字帶著這個信仰的有多少（千分比）。活著的人約是最近三代生的，年輕的多一點。"""
    n = born_named(shares)[-3:]
    w = (2, 3, 4)[-len(n):]
    return sum(a * b for a, b in zip(n, w)) // sum(w) if n else 0


# ---------- 文化 ----------
WEIGHT = dict(faith=30, tale=25, lang=20, pic=15, script=10)      # 設計值，加起來 100


def same(a, b):
    return sum(min(x, y) for x, y in zip(a, b))


def bond(a, b):
    """兩個地方五樣東西各有多像，千分比。兩邊都沒有的那一樣是 None，不算分。
    每一邊是 dict(faith=信仰千分比, tale=[講法或 None], lang=(語言, 語系), pic=[圖的部件或 None], script=文字或 None)。"""
    o = dict(faith=same(a['faith'], b['faith']))
    n = t = 0
    for x, y in zip(a['tale'], b['tale']):
        if x or y:
            n += 1
            if x and y:
                t += 400 + 600 * sum(i == j for i, j in zip(x, y)) // len(x)
    o['tale'] = t // n if n else None
    few = min(n, P['TALES'])
    o['lang'] = 1000 if a['lang'][0] == b['lang'][0] else 450 if a['lang'][1] == b['lang'][1] else 0
    n = t = 0
    for x, y in zip(a['pic'], b['pic']):
        if x or y:
            n += 1
            if x and y:
                t += 1000 * sum(i == j for i, j in zip(x, y)) // len(x)
    o['pic'] = t // n if n else None
    o['script'] = None if a['script'] is None and b['script'] is None else 1000 if a['script'] == b['script'] else 0
    o['few'] = few
    return o


def kin(o):
    """五樣加起來有多像，千分比。沒得比的那一樣，分量讓給其他的。"""
    g = {k: w * (o['few'] if k == 'tale' else P['TALES']) for k, w in WEIGHT.items() if o[k] is not None}
    return sum(w * o[k] for k, w in g.items()) // max(1, sum(g.values()))


def settle(state, year, alike):
    """一個地方算哪個文化。alike 是 {文化: 有多像}。換文化要連續三代都比較像別人，不會一夕之間改變。
    state 是 dict(cur=文化, to=正在靠過去的文化, since=從哪一年開始)。都不像的時候 to 是 'new'。"""
    s = dict(state)
    best = max(sorted(alike), key=lambda k: alike[k]) if alike else None
    home = alike.get(s['cur'], -1) + P['STAY'] if s['cur'] is not None else -1
    if best is None or max(alike[best], home) < P['ALIKE']:
        to = 'new'
    else:
        to = s['cur'] if home >= alike[best] else best
    if to == s['cur']:
        return dict(cur=s['cur'], to=None, since=None), False
    if s['to'] != to:
        return dict(cur=s['cur'], to=to, since=year), False
    if to != 'new' and year - s['since'] >= P['HOLD'] * P['GEN']:
        return dict(cur=to, to=None, since=None), True
    return s, False

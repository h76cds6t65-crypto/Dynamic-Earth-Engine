"""圖像傳承的規則（候選模組，不寫入世界）。

一張圖是一串部件，每個部件有幾種樣子。圖平時不動；要動，必須說得出原因，而且滿足兩個條件之一：
慢的原因壓了滿三代（90 年）以上，或遇上夠大的事。每次改變都留下紀錄，可以一路追到源頭。

全部用整數，比例是千分比。標「設計值」的常數沒有校準。不讀時鐘、不用亂數，抽籤由呼叫的人做。
"""
P = dict(             # 設計值
    GEN=30,           # 一代幾年
    HOLD=3,           # 慢的原因要壓滿幾代；兩次改變之間也至少隔這麼久
    TEXT=2,           # 書上寫明的部件，再多撐幾代
    PRESS=2,          # 書還印刷流通，再多撐幾代
    BIG=2,            # 夠大的事，一次最多改幾個部件
    REST=1,           # 兩件大事改同一張圖，至少隔幾代；舊樣子在民間也留這麼久
    LOAN=340,         # 讀音差在千分之幾以內算諧音，和文字規則的借音同一個數
)

# 原因：名稱、是不是夠大的事、憑據一定要有的欄位
CAUSES = {
    'tool': ('工具做得出來了', False, ('stage',)),
    'copy': ('說不出意思，抄著抄著省掉了', False, ('far',)),
    'local': ('沒見過實物，畫成身邊有的', False, ('seen',)),
    'text': ('照書上寫的改', False, ('book',)),
    'misread': ('把書讀錯了', False, ('a', 'b')),
    'pun': ('兩個詞唸起來像', False, ('a', 'b')),
    'sign': ('把字畫進圖裡', False, ('ch',)),
    'revive': ('照古物復原', False, ('old',)),
    'learn': ('跟鄰縣學', False, ('via',)),
    'tale': ('照傳說畫', False, ('tale',)),
    'lost': ('手藝失傳，做不出來了', True, ('event',)),
    'decree': ('官府規定', True, ('realm',)),
    'unify': ('統一字形，圖也照官樣', True, ('event',)),
    'realm': ('換了國家，改用新國的樣子', True, ('realm',)),
    'faith': ('新信仰帶來', True, ('via',)),
    'seen': ('見到實物', True, ('event',)),
}
ORDER = ('lost', 'decree', 'unify', 'realm', 'faith', 'seen')     # 同一年好幾件大事時，誰先


def wait(cause, named=False, press=False):
    """這個原因要壓幾年才改得動。0 是夠大的事。書上寫明的部件，沒有道理就不會跟著別人改。"""
    if CAUSES[cause][1]:
        return 0
    n = P['HOLD']
    if named and cause in ('copy', 'local', 'learn', 'tool'):
        n += P['TEXT'] + (P['PRESS'] if press else 0)
    return n * P['GEN']


def proven(c):
    """有沒有憑據。沒有就不准改。"""
    r = c.get('ref') or {}
    return c['cause'] in CAUSES and all(r.get(k) is not None for k in CAUSES[c['cause']][2])


def fresh(v, year):
    return dict(v=list(v), last=None, big=None, since={}, year=year)


def step(state, year, cands, named=(), press=False):
    """一個地方的一張圖，走到 year。cands 是 [{part, to, cause, ref}]，由引擎依當地情形提出。
    回傳 (新狀態, 改變清單)。沒有理由就原封不動。"""
    s = dict(state, v=list(state['v']), since=dict(state['since']), year=year)
    ok = [c for c in cands if proven(c) and s['v'][c['part']] != c['to']]
    log = []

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
    # 慢的原因：壓力從第一次出現算起，中間斷了就重來
    now = {}
    for c in ok:
        if not CAUSES[c['cause']][1] and s['v'][c['part']] != c['to']:
            k = (c['part'], c['to'], c['cause'])
            now.setdefault(k, (s['since'].get(k, year), c))
    s['since'] = {k: t for k, (t, _) in now.items()}
    if log or s['last'] is not None and year - s['last'] < P['HOLD'] * P['GEN']:
        return s, log
    due = []
    for i, (k, (t, c)) in enumerate(now.items()):
        w = wait(c['cause'], c['part'] in named, press)
        if year - t >= w:
            due.append((-(year - t - w), i, t, c))
    if due:
        _, _, t, c = min(due, key=lambda d: d[:2])
        put(c, t)
    return s, log


def alike(a, b):
    """兩張圖有多像，千分比。沒有圖就是 0。"""
    if not a or not b:
        return 0
    return sum(x == y for x, y in zip(a, b)) * 1000 // len(a)


def shares(src, n):
    """部件各從哪個源頭來，千分比。src 是每個部件的源頭編號。"""
    out = [0] * n
    for x in src:
        out[x] += 1
    return [x * 1000 // max(1, len(src)) for x in out]


def belongs(pictures, scripts):
    """一個地方屬於哪個文明。pictures 是各圖案的源頭比例，scripts 是正在用的文字各從哪個源頭來。
    圖佔六成、字佔四成，同時用兩套字就平分；沒有文字就只看圖。回傳各源頭的千分比，不強迫只選一個（E111）。"""
    n = len(pictures[0])
    p = [sum(x[i] for x in pictures) // len(pictures) for i in range(n)]
    return p if not scripts else [(p[i] * 6 + 4000 * scripts.count(i) // len(scripts)) // 10 for i in range(n)]


def audit(first, log):
    """核對一張圖的整份紀錄。回傳問題清單，空的才算數。"""
    e, v, last, big = [], list(first), None, None
    years = sorted({x['year'] for x in log})
    for y in years:
        L = [x for x in log if x['year'] == y]
        kinds = {CAUSES.get(x['cause'], (0, None))[1] for x in L}
        for x in L:
            if not proven(x):
                e.append((y, '沒有憑據'))
            if v[x['part']] != x['old']:
                e.append((y, '接不上前一個樣子'))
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

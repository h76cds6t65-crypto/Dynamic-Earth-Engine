"""帳怎麼變成文字的規則：什麼時候開始記數、記貨、記人，什麼時候需要寫出名字；數字怎麼拼。

只用標準庫和整數，不讀時鐘、不用亂數，不寫入世界。常數都是設計值，沒有校準。
主軸：往來越多，記性越不夠用；帳上先有數目，再有貨物，再有是誰的，最後才有畫不出來的名字。
"""
P = dict(
    GEN=30,        # 一代幾年
    HOLD=3,        # 每一步的理由都要連續成立幾代
    BREW=8,        # 自己想出文字，要先用徽記記帳滿幾代
    LOADS=(300, 900, 2000, 4000),   # 一年經手幾馱貨，才需要：刻痕、數字加貨物、加上徽記、寫出名字
    GOODS=3,       # 經手幾種貨，光有數目才不夠
    GROUPS=3,      # 和幾群人來往，才要分清是誰的
    TONGUE=150,    # 往來的貨有多少（千分比）來自說別種話的人，名字才會畫不出來
    CROWD=8,       # 或者和這麼多群人來往，徽記一多也分不清是哪一個人
    TITHE=4,       # 國家的倉庫：每千人一年繳幾馱糧和布
    SHARE=60,      # 往來的貨有多少（千分比）和會寫字的地方有關，才學得到
    FADE=400,      # 往來掉到門檻的幾成（千分比）以下，記法就會慢慢沒人用
)
STAGES = ('記在心裡', '刻痕計數', '數字加貨物', '再加徽記', '有了文字')
# 代號: (說明, 走到第幾步, 一定要有的憑據)。0 是往下掉，None 是比原來多一步
CAUSES = {
    'many': ('東西多到記不住', 1, ('loads',)),
    'kinds': ('貨不只一種，光有數目不夠', 2, ('goods',)),
    'strangers': ('和好幾群人來往，要分清是誰的', 3, ('groups',)),
    'copy': ('跟做買賣的對方學記法', None, ('via',)),
    'names': ('徽記分不清是哪個人，外地的名字也畫不出來，只好照聲音寫', 4, ('tongue', 'groups', 'since')),
    'learn': ('做買賣的對方會寫，跟著學', 4, ('via',)),
    'idea': ('看過別人寫字，照自己的話另造一套', 4, ('via',)),
    'rule': ('管這裡的國家要寫簿冊', 4, ('realm',)),
    'faith': ('經書跟著信仰來', 4, ('via',)),
    'school': ('有了機器和學校才學寫字', 4, ('year',)),
    'fade': ('往來少了，沒人再這樣記', 0, ('loads',)),
}
ORDER = ('names', 'learn', 'idea', 'rule', 'faith', 'school', 'strangers', 'kinds', 'many', 'copy', 'fade')


def fresh(year):
    return dict(stage=0, at=year, wait={})


def wants(stage, loads, goods, groups):
    """這個地方自己的往來，夠不夠走到下一步。回傳代號或 None。"""
    L = P['LOADS']
    if stage == 0 and loads >= L[0]:
        return 'many'
    if stage == 1 and loads >= L[1] and goods >= P['GOODS']:
        return 'kinds'
    if stage == 2 and loads >= L[2] and groups >= P['GROUPS']:
        return 'strangers'
    return None


def coins(stage, since, year, loads, tongue, groups, store):
    """能不能自己想出文字：有國家的倉庫要管、徽記帳用得夠久、往來夠多，而且徽記已經不夠用。"""
    return bool(store) and stage == 3 and year - since >= P['BREW'] * P['GEN'] and loads >= P['LOADS'][3] and (tongue >= P['TONGUE'] or groups >= P['CROWD'])


def step(s, year, cands):
    """推進到某一年。cands 是現在還成立的理由：dict(cause, ref, more)。一次只走一步，每步都要壓滿三代。"""
    if s['stage'] == 4:
        return s, None
    hold = P['GEN'] * P['HOLD']
    ok = []
    for c in cands:
        k = CAUSES.get(c['cause'])
        if not k or any(c['ref'].get(n) is None for n in k[2]):
            continue
        to = s['stage'] - 1 if k[1] == 0 else s['stage'] + 1 if k[1] is None else k[1]
        if to < 0 or to == s['stage'] or k[1] is None and to > 3 or k[1] in (1, 2, 3) and to != s['stage'] + 1:
            continue
        ok.append((c, to))
    wait = {c['cause']: s['wait'].get(c['cause'], year) for c, _ in ok}
    for c, to in sorted(ok, key=lambda x: ORDER.index(x[0]['cause'])):
        t = wait[c['cause']]
        if year - t >= hold + c.get('more', 0) and year - s['at'] >= hold:
            return dict(stage=to, at=year, wait={}), dict(year=year, old=s['stage'], to=to, cause=c['cause'], ref=dict(c['ref']), since=t)
    return dict(s, wait=wait), None


def audit(log):
    """重看一次紀錄，回報沒憑據、沒壓滿三代、跳步、寫了字以後又變的地方。"""
    bad, stage, at = [], 0, None
    for i, e in enumerate(log):
        k = CAUSES.get(e['cause'])
        if not k:
            bad.append((i, '不認得的原因'))
            continue
        if any(e['ref'].get(n) is None for n in k[2]):
            bad.append((i, '沒有憑據'))
        if e['year'] - e['since'] < P['GEN'] * P['HOLD']:
            bad.append((i, '不滿三代'))
        if at is not None and e['year'] - at < P['GEN'] * P['HOLD']:
            bad.append((i, '改得太密'))
        if e['old'] != stage:
            bad.append((i, '接不上'))
        if e['to'] != 4 and abs(e['to'] - e['old']) != 1:
            bad.append((i, '跳步'))
        if stage == 4:
            bad.append((i, '有了文字以後又變'))
        stage, at = e['to'], e['year']
    return bad


# ---------- 數字。每一套記法只是資料，拼法只有這一份 ----------
# kind：add 大的符號先寫，同一個重複；mult 先寫幾個、再寫單位；place 看位置，零要有記號或留空
def numeral(n, sys):
    """把一個數寫成 [(符號, 重複幾次), …]。"""
    if n < 1:
        return [('0', 1)] if sys['kind'] == 'place' and sys.get('zero') else []
    out = []
    if sys['kind'] == 'add':
        for v, g in sorted(sys['signs'], reverse=True):
            if n >= v:
                out.append((g, n // v))
                n %= v
        return out
    b = sys['base']
    ds = []
    while n:
        ds.append(n % b)
        n //= b
    if sys['kind'] == 'place':
        return [(str(d), 1) if sys.get('digits') else ('k', d) for d in reversed(ds)]
    for i in range(len(ds) - 1, -1, -1):
        if ds[i]:
            if not (i and ds[i] == 1 and not out and sys.get('bare')):
                out.append(('d%d' % ds[i], 1))
            if i:
                out.append(('u%d' % i, 1))
    return out


def value(t, sys):
    """把上面的結果讀回來。"""
    if sys['kind'] == 'add':
        v = {g: x for x, g in sys['signs']}
        return sum(v[g] * k for g, k in t)
    b = sys['base']
    if sys['kind'] == 'place':
        n = 0
        for g, k in t:
            n = n * b + (int(g) if sys.get('digits') or g == '0' else k)
        return n
    n = d = 0
    for g, _ in t:
        if g[0] == 'd':
            d = int(g[1:])
        else:
            n += (d or 1) * b ** int(g[1:])
            d = 0
    return n + d


def ink(t):
    """要畫幾個符號。用來比較哪一種寫法省事。"""
    return sum(max(1, k) for _, k in t)

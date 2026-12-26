"""徽記變成文字的規則：部落的記號、最早的地名、每一套字從哪裡來。

只用標準庫和整數，不讀時鐘、不用亂數，不寫入世界。常數都是設計值，沒有校準。
口語一直分得清誰是誰；畫出來的記號一開始分不清，所以才要加筆畫。這是整份規則的主軸。
"""
P = dict(
    GEN=30,        # 一代幾年
    HOLD=3,        # 慢的理由要連續成立幾代
    MOST=3,        # 一個記號最多幾張圖。再多就畫不下
    REACH=(2, 3, 5),   # 互相撞圖的範圍，隔幾個縣：沒有金屬、有青銅、有鐵器
    BAND=8,        # 一個部落超過幾縣，管不動，容易分家
    EVEN=600,      # 合併時小的那邊有大的幾成（千分比）以上，兩個記號才並排
    WEAR=(900, 1900),   # 用了幾年後：省掉細節、只剩線條
)
# 代號: (說明, 是不是當下就改的大事, 一定要有的憑據)
CAUSES = {
    'own': ('拿身邊最要緊的東西當記號', True, ('what',)),
    'clash': ('附近有別人畫一樣的，分不清', False, ('with',)),
    'same': ('附近有同名的地方，加上地形', False, ('with', 'land')),
    'split': ('分家，在老記號上加自己的', True, ('from',)),
    'ally': ('兩群人合成一群，記號並排', True, ('with',)),
    'sign': ('有了文字，記號變成字', True, ('unit',)),
    'record': ('寫進簿冊要分得清，單名變雙名', False, ('unit',)),
    'town': ('有了城、埠、關這些東西，名字跟著加', False, ('realm',)),
}
# 一套字記什麼，決定從記號那裡留下什麼。這是表意和表音在這裡唯一的差別
KEEPS = {
    'word': ('shape', 'sense'),
    'syllable': ('shape', 'sound'),
    'abugida': ('shape', 'first'),
    'consonant': ('shape', 'first'),
    'phone': ('shape', 'first'),
    'feature': (),          # 照發音設計的，不從記號來
}
WHY_END = {'found': '建了國', 'absorb': '併進別國', 'ally': '併進別的部落', 'gone': '沒有人了', 'settle': '有了印刷和機器，改論地方，不再論部落'}


def fresh(pics, year, what):
    """一個新記號。回傳狀態和第一筆紀錄。"""
    if not pics or len(pics) > P['MOST']:
        raise ValueError('記號要有一到三張圖')
    e = dict(year=year, pics=list(pics), cause='own', ref=dict(what=what), since=year)
    return dict(pics=list(pics), at=year, wait={}, done=False), e


def step(s, year, cands):
    """推進到某一年。cands 是現在還成立的理由：dict(pics, cause, ref, more)。

    慢的理由要連續成立三代，而且離上次改變也滿三代；中斷就重新起算。一次只成立一個。
    變成字以後（sign）記號就定住，之後歸 script_rules_candidate 管。
    """
    if s['done']:
        return s, None
    hold = P['GEN'] * P['HOLD']
    ok = []
    for c in cands:
        k = CAUSES.get(c['cause'])
        if not k or c['cause'] == 'own' or any(c['ref'].get(n) is None for n in k[2]):
            continue
        if c['cause'] != 'sign' and (len(c['pics']) > P['MOST'] or c['pics'] == s['pics'] and c['cause'] not in ('record', 'town')):
            continue
        ok.append(c)
    big = next((c for c in ok if CAUSES[c['cause']][1]), None)
    if big:
        s = dict(pics=list(big['pics']), at=year, wait={}, done=big['cause'] == 'sign')
        return s, dict(year=year, pics=list(big['pics']), cause=big['cause'], ref=dict(big['ref']), since=year)
    wait = {}
    for c in ok:
        k = (c['cause'], tuple(c['pics']))
        wait[k] = s['wait'].get(k, year)
    for c in ok:
        k = (c['cause'], tuple(c['pics']))
        if year - wait[k] >= hold + c.get('more', 0) and year - s['at'] >= hold:
            return (dict(pics=list(c['pics']), at=year, wait={}, done=False),
                    dict(year=year, pics=list(c['pics']), cause=c['cause'], ref=dict(c['ref']), since=wait[k]))
    return dict(s, wait=wait), None


def reach(bronze, iron):
    return P['REACH'][2 if iron else 1 if bronze else 0]


def add(pics, more):
    """在記號上加圖，不重複，滿了就不加。"""
    o = list(pics)
    for x in more:
        if x not in o and len(o) < P['MOST']:
            o.append(x)
    return o


def merge(big, small, share):
    """兩群人合併後的記號。一邊太小就只留大的。"""
    return add(big, small[:1]) if share >= P['EVEN'] else list(big)


def worn(years):
    """用久了簡化到第幾級：0 畫得仔細、1 省掉細節、2 只剩線條。"""
    return sum(years >= w for w in P['WEAR'])


def heir(unit, first, word):
    """一個記號能不能當某個字母的來源。word 是那群人自己的叫法，切成音段。"""
    k = KEEPS[unit]
    if not k:
        return False
    if 'first' in k:
        return bool(word) and word[0] == first
    return True


def audit(log):
    """重看一次全部紀錄，回報沒憑據、沒壓滿三代、畫太多張、變成字以後又改的地方。"""
    bad = []
    hold = P['GEN'] * P['HOLD']
    for i, e in enumerate(log):
        k = CAUSES.get(e['cause'])
        if not k:
            bad.append((i, '不認得的原因'))
            continue
        if any(e['ref'].get(n) is None for n in k[2]):
            bad.append((i, '沒有憑據'))
        if not k[1] and e['year'] - e['since'] < hold:
            bad.append((i, '不滿三代'))
        if len(e['pics']) > P['MOST']:
            bad.append((i, '圖太多'))
        if i and log[i - 1]['year'] > e['year']:
            bad.append((i, '時間倒退'))
        if i and not k[1] and e['cause'] not in ('record', 'town') and e['year'] - log[i - 1]['year'] < hold:
            bad.append((i, '改得太密'))
        if any(p['cause'] == 'sign' for p in log[:i]) and e['cause'] not in ('record', 'town'):
            bad.append((i, '變成字以後又改記號'))
    return bad

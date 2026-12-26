"""征服和移民怎麼讓人改口（候選模組，不寫入世界）。

只用標準庫和整數，不讀時鐘、不用亂數。比例一律是千分比，常數都是設計值，沒有校準。
主軸：來的人占多少，加上那種話有多好用。人少又不好用，來的人自己改說當地話；人多或夠好用，當地人改口。
兩種話互相搶人的公式照 Abrams 和 Strogatz（2003）：人越多越吸引人，越好用越吸引人，次方取 1.31。
"""
from math import isqrt

P = dict(
    GEN=30,         # 一代幾年
    RATE=1100,      # 一代裡最多有幾成人會重新選話（千分比）；學校普及後加倍
    SCHOOLED=1500,  # 學校全普及時再加多少
    EVEN=300,       # 兩種話一開始各有這麼多好用
    COURT=260,      # 官府說這種話，滿四代才算滿
    REACH=240,      # 出了家門還有多少人說：占國內（或往來範圍）的比例乘上這個
    TRADE=260,      # 做買賣的對方說這種話的比例乘上這個
    BOOK=120,       # 只有一邊有文字，那一邊多這麼多
    CLASS=400,      # 學校只教這種話：就學的比例乘上這個
    AKIN=450,       # 同一家的話，互相聽得懂一些，不急著換：速度剩幾成
    RAMP=120,       # 官府的分量要幾年才滿
    HALF=500,       # 過半才算這個地方改了口
    FOUND=50,       # 占到多少才算「有這樣一群人」
    GONE=15,        # 少於多少就算融進去了
    MARK=100,       # 曾經占過多少，消失後會留下幾個詞
    CROWD=350,      # 一代裡搬來的人最多占多少
)
# 代號: (說明, 一定要有的憑據)
CAUSES = {
    'war': ('打下這裡的人帶著家眷和駐軍搬來', ('realm', 'via')),
    'land': ('隔壁人多地少，搬過來開墾', ('via',)),
    'work': ('這裡好做買賣，外地人搬來討生活', ('via',)),
    'flee': ('老家毀了，逃過來', ('via',)),
    'learn': ('沒有人搬來，是官府、學校或買賣讓人學的', ('via',)),
    'revive': ('照著舊書把不說的話學回來', ('via',)),
}
KINDS = ('come', 'shift', 'melt')   # 來了一群人、這裡改口、那群人融進去


def root16(x, k):
    """x（千分比）的 k/16 次方，千分比。只用整數開根號。"""
    v = max(0, min(1000, x)) * 10 ** 15          # 放大到 10^18
    out = 10 ** 9
    for i in range(4):                           # 1/2、1/4、1/8、1/16
        v = isqrt(v) * 10 ** 9
        if k >> (3 - i) & 1:
            out = out * (v // 10 ** 9) // 10 ** 9
    return out // 10 ** 6


def lure(x, s):
    """一種話有多吸引人：說的人占 x、好用的程度 s（都是千分比）。x 的 21/16 次方乘 s。"""
    return x * root16(x, 5) // 1000 * s // 1000


def use(court=0, reach=0, trade=0, book=False, school=0):
    """這種話在這裡有多好用。court 是官府說這種話多少年了。"""
    p = P
    return (p['EVEN'] + p['COURT'] * min(p['RAMP'], max(0, court)) // p['RAMP'] + p['REACH'] * reach // 1000
            + p['TRADE'] * trade // 1000 + (p['BOOK'] if book else 0) + p['CLASS'] * school // 1000)


def status(a, b):
    """兩種話相比，a 占幾成好用。"""
    return 1000 * a // max(1, a + b)


def tide(x, s, school=0, akin=False):
    """過一代以後，說這種話的人占多少。x 是現在占多少，s 是它的好用程度（和對方相比），akin 是兩種話同一家。"""
    x = max(0, min(1000, x))
    if x in (0, 1000):
        return x
    r = P['RATE'] + P['SCHOOLED'] * school // 1000
    r = r * P['AKIN'] // 1000 if akin else r
    gain = (1000 - x) * lure(x, s) // 1000
    lose = x * lure(1000 - x, 1000 - s) // 1000
    return max(0, min(1000, x + (gain - lose) * r // 1000))


def tip(s):
    """搬來的人至少要占多少，那種話才會贏。用同一條公式找出分水嶺。"""
    a, b = 0, 1000
    while b - a > 1:
        x = (a + b) // 2
        if (1000 - x) * lure(x, s) > x * lure(1000 - x, 1000 - s):
            b = x
        else:
            a = x
    return b


def arrive(mix, lang, came):
    """搬來一群人。came 是搬來的人占原有人口的千分比。每個人只算一次，加起來永遠是 1000。"""
    came = max(0, min(P['CROWD'], came))
    out = {k: v * 1000 // (1000 + came) for k, v in mix.items()}
    out[lang] = out.get(lang, 0) + 1000 - sum(out.values())
    return out


def settle(mix, main, use_of, school=0, akin=()):
    """過一代，各種話互相搶人。use_of 是每種話的好用程度。回傳新的比例。"""
    out = dict(mix)
    for k in sorted(mix):
        if k == main:
            continue
        t = out.get(main, 0) + out[k]
        if not t or not out[k]:
            continue
        x = tide(1000 * out[k] // t, status(use_of.get(k, P['EVEN']), use_of.get(main, P['EVEN'])), school, k in akin)
        n = t * x // 1000
        out[main], out[k] = t - n, n
    for k in [k for k, v in out.items() if k != main and v < P['GONE']]:
        out[main] = out.get(main, 0) + out.pop(k)
    return out


def chief(mix, main):
    """這裡主要說哪種話。要過半才換。"""
    k = max(sorted(mix), key=lambda k: mix[k])
    return k if k != main and mix[k] > P['HALF'] else main


def audit(log):
    """重看一次紀錄：沒憑據、沒有來過就改口、融進去的比例不對、時間倒退。"""
    bad, seen, last = [], {}, None
    for i, e in enumerate(log):
        k = CAUSES.get(e['cause'])
        if not k:
            bad.append((i, '不認得的原因'))
            continue
        if any(e['ref'].get(n) is None for n in k[1]):
            bad.append((i, '沒有憑據'))
        if last is not None and e['year'] < last:
            bad.append((i, '時間倒退'))
        last = e['year']
        if e['kind'] == 'come':
            seen[e['lang']] = e['year']
        elif e['lang'] not in seen:
            bad.append((i, '沒來過'))
        if e['kind'] == 'shift' and e['share'] <= P['HALF']:
            bad.append((i, '沒有過半就改口'))
        if e['kind'] == 'shift':
            if e['since'] > e['year']:
                bad.append((i, '改口早於來到'))
            seen[e.get('old')] = e['year']          # 原來的話從此變成少數人說的
        if e['kind'] == 'melt':
            seen.pop(e['lang'], None)
    return bad

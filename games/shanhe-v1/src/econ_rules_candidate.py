"""從互換到聯盟、從貝殼到金屬的規則（候選模組，不寫入世界）。

只用標準庫和整數，不讀時鐘、不用亂數。比例一律是千分比，常數都是設計值，沒有校準。
主軸：不熟的人之間才需要錢。每群人各自挑最多人肯收的東西當錢；金屬只能從地裡挖，到哪都有人收，所以能把各地的錢換算起來。
沒有誰一定要有錢、有國家：往來少的地方一直以物易物，也照樣過日子。
"""

P = dict(
    GEN=30,          # 一代幾年
    HOLD=3,          # 慢的改變要連續成立幾代
    PARTNER=20,      # 一年往來幾馱貨，才算一個對象
    # 聯盟
    BIND=260,        # 往來占到多少，才值得綁在一起
    GUARD=140,       # 外面有強敵時，往來占到這樣就肯結盟
    LOOSE=130,        # 掉到多少以下，連續三代就散
    BEAT=3000,       # 兵力是對方的幾倍才打得下來
    KEEP=1500,       # 少於幾倍，被打下來的人就走
    ROOM=(4, 6, 9, 14),   # 一個聯盟最多幾個部落：走路、有銅器和車船、有鐵器、有文字
    STANDARD=60,     # 結盟滿幾年，才定同樣的錢和秤
    RIVAL=850,       # 第二大的部落追到盟主的幾成，就有兩個老大
    CROWDED=5,       # 幾個部落以上的聯盟才會因此拆成兩個
    FEUD=(20, 8, 40),     # 每一代談不攏散夥的機會：底數、每多一個部落加多少、話不是同一家再加多少（千分比）
    # 錢
    TAKEN=800,       # 對方肯不肯收，最重要
    EDICT=500,       # 聯盟或國家規定用這種
    HOLDING=400,     # 自己手上這種金屬越多越想用
    HABIT=600,       # 每群人各有偏愛的東西，最多差這麼多
    SMALL=500000,    # 一兩值不到半天工，買東西要扛一大包（百萬分之一天）
    BIG=200000000,   # 一兩值超過兩百天工，買小東西找不開
    COIN=10,         # 錢幣每天要用，太貴的門檻降成幾分之一
    CLUMSY=100,      # 每差一倍扣這麼多
    MARGIN=150,      # 新的要好這麼多才換
    BUDGET=350,      # 一代最多拿出幾成家底去買東西
    FAR=1000,        # 每隔一千公里，價錢加幾成（走路的年代）
    # 長大
    PULL=70,         # 一代往應有的大小走幾成
    LEAST=650,       # 人再少也剩幾成
    MOST=3200,       # 有鐵路以前，最多長到幾倍
    RAIL=6000,       # 有鐵路以後
)

# ---------- 金屬 ----------
# 每種金屬在不同技術下，一兩要花幾天工（百萬分之一天）。取「用得起來的技術」裡最後一條。
# made：有了這種技術，工廠要多少做多少，從此不能當錢
METALS = {
    '金': dict(n='金', cost=(('', 2000000000), ('bronze', 1450000000), ('iron', 1300000000), ('steam', 800000000), ('electric', 250000000), ('net', 50000000)), made='star', keep=250, carry=250, split=230, rare=250),
    '銀': dict(n='銀', cost=(('bronze', 145000000), ('iron', 125000000), ('ship', 90000000), ('steam', 40000000), ('electric', 5000000), ('net', 640000)), made='star', keep=250, carry=240, split=250, rare=230),
    '銅': dict(n='銅', cost=(('', 8000000), ('bronze', 1200000), ('iron', 1000000), ('paper', 800000), ('steam', 200000), ('electric', 40000), ('net', 4000)), made='electric', keep=240, carry=150, split=230, rare=150),
    '錫': dict(n='錫', cost=(('bronze', 12000000), ('iron', 8000000), ('steam', 1000000), ('electric', 200000), ('net', 12000)), made='electric', keep=200, carry=200, split=220, rare=200),
    '鐵': dict(n='鐵', cost=(('', 5800000000), ('iron', 600000), ('paper', 250000), ('steam', 15000), ('electric', 3000), ('net', 240)), made='steam', keep=150, carry=120, split=200, rare=110),
    '鋁': dict(n='鋁', cost=(('steam', 1500000000), ('electric', 50000), ('net', 1000)), made='electric', keep=230, carry=240, split=200, rare=240),
}
# ---------- 各地自己的錢 ----------
# keep 放不放得住、carry 好不好帶、split 好不好分、rare 難不難弄到（自己這裡就出產的話打對折）；day 一單位要幾天工（百萬分之一天）
GOODS = {
    '貝': dict(n='貝', unit='串', keep=210, carry=190, split=230, rare=150, day=2000000),
    '鹽': dict(n='鹽', unit='塊', keep=160, carry=150, split=250, rare=200, day=1500000),
    '帛': dict(n='布', unit='匹', keep=170, carry=180, split=170, rare=140, day=12000000),
    '玉': dict(n='玉', unit='枚', keep=250, carry=230, split=40, rare=230, day=40000000),
    '羊': dict(n='羊', unit='隻', keep=150, carry=190, split=40, rare=150, day=20000000),
    '穗': dict(n='糧', unit='斗', keep=130, carry=60, split=250, rare=60, day=1000000),
    '石': dict(n='石斧', unit='把', keep=240, carry=80, split=30, rare=90, day=5000000),
    '陶': dict(n='陶罐', unit='個', keep=110, carry=30, split=20, rare=50, day=1000000),
    '魚': dict(n='魚乾', unit='條', keep=60, carry=90, split=150, rare=60, day=300000),
    '木': dict(n='木料', unit='根', keep=120, carry=20, split=60, rare=30, day=1500000),
}

STAGES = ('各過各的', '以物易物', '串成一圈', '秤金屬', '鑄錢', '寫票據', '紙鈔和銀行', '數字錢')
LOADS = (0, 60, 600, 2500, 12000, 80000, 1500000, 20000000)   # 一年經手幾馱貨，才走得到那一步

# 代號: (說明, 一定要有的憑據, 是不是大事)
CAUSES = {
    # 買賣的細緻程度
    'swap': ('有了一直換東西的對象', ('via', 'loads'), 0),
    'ring': ('幾群人串在一起，換來的東西可以再拿去換', ('groups', 'loads'), 0),
    'weigh': ('和不熟的人做買賣，用金屬秤重', ('metal', 'loads'), 0),
    'mint': ('有人作保，金屬不用每次秤', ('by', 'loads'), 0),
    'bill': ('字和紙都有了，帳寫下來就能轉給別人', ('loads',), 0),
    'bank': ('官府和銀行發的紙也有人收', ('by', 'loads'), 0),
    'net': ('錢變成一筆數字', ('loads',), 0),
    'fade': ('往來少了，退回簡單的做法', ('loads',), 0),
    'lost': ('撐著它的東西沒了，退回一步', ('need',), 0),
    # 用什麼當錢
    'first': ('身邊最多人肯收的東西', ('share',), 0),
    'taken': ('對方都收這種', ('share',), 0),
    'edict': ('官府或聯盟規定的', ('by',), 0),
    'mass': ('工廠做得出來，不值錢了', ('metal',), 0),
    # 聯盟
    'trade': ('往來綁在一起', ('share', 'with'), 0),
    'guard': ('一起擋外面的人', ('share', 'foe'), 0),
    'war': ('打下來的', ('by', 'power'), 1),
    'merge': ('兩個聯盟合起來', ('share', 'with'), 0),
    'drift': ('往來淡了，自己走了', ('share',), 0),
    'revolt': ('管不住了，脫離', ('power',), 1),
    'split': ('有兩個老大，拆成兩個', ('from',), 0),
    'state': ('歸了國家', ('realm',), 1),
    'found': ('聯盟變成國家', ('realm',), 1),
    'feud': ('談不攏，散了', ('members',), 1),
    'empty': ('只剩一個部落，散了', (), 1),
}
ARMS = {'': 1000, 'bronze': 1600, 'iron': 2300, 'powder': 4200, 'steam': 9000}


# ---------- 金屬能不能當錢、值多少 ----------
def tradable(metal, tech):
    """這種金屬在這裡能不能拿來做買賣。tech 是用得起來的技術（集合）。
    'ok' 只能從地裡挖，可以；'made' 工廠要多少做多少，不行；None 這裡還拿不出來（不過別人拿來可以收）。"""
    m = METALS[metal]
    if m['made'] in tech:
        return 'made'
    return 'ok' if any(not t or t in tech for t, _ in m['cost']) else None


def cost(metal, tech):
    """一兩要幾天工（百萬分之一天）。拿不出來是 None。"""
    v = None
    for t, c in METALS[metal]['cost']:
        if not t or t in tech:
            v = c
    return v


def worth(metal, tech, km, far=None):
    """拿到這裡一兩值多少工：礦上的價錢，每遠一千公里加 far。"""
    c = cost(metal, tech)
    return None if c is None else c + c * km // 1000 * (P['FAR'] if far is None else far) // 1000


def swap_rate(n, a, b):
    """n 個 a（各值 a）換幾個 b（各值 b），千分之一個。金屬就是這樣把各地的錢換算起來。"""
    return n * a * 1000 // max(1, b)


# ---------- 挑什麼當錢 ----------
def fit(item, local=False):
    """東西本身適不適合當錢，0 到 1000。自己這裡就出產的，難得的程度打對折。"""
    g = GOODS.get(item) or METALS[item]
    return g['keep'] + g['carry'] + g['split'] + (g['rare'] // 2 if local else g['rare'])


def clumsy(value, coin=False):
    """太便宜要扛一大包，太貴找不開。value 是一兩值幾天工（百萬分之一天）。coin 是拿來鑄每天用的錢。"""
    k, big = 0, P['BIG'] // (P['COIN'] if coin else 1)
    while value < P['SMALL']:
        value, k = max(1, value) * 2, k + 1
    while value > big:
        value, k = value // 2, k + 1
    return k * P['CLUMSY']


def appeal(item, share, local=False, edict=False, value=None, holding=0, habit=0, coin=False):
    """在這裡有多少人想收。share 是往來對象裡收這種的占多少，holding 是手上的金屬裡這種占多少，habit 是這群人多偏愛它（都是千分比）。"""
    return (fit(item, local) + P['TAKEN'] * share // 1000 + (P['EDICT'] if edict else 0) + P['HOLDING'] * holding // 1000
            + P['HABIT'] * habit // 1000 - (clumsy(value, coin) if value is not None else 0))


def pick(cands, now=None):
    """cands：{東西: 分數}。現在用的除非差很多，不換。"""
    if not cands:
        return now
    b = max(sorted(cands), key=lambda k: cands[k])
    return now if now in cands and cands[b] < cands[now] + P['MARGIN'] else b


# ---------- 買賣走到第幾步 ----------
def reach(loads, groups, metal=None, by=None, bronze=False, iron=False, script=False, paper=False, ship=False, net=False):
    """現在的條件最多撐得起哪一步，和下一步缺什麼。by 是作保的國家或聯盟。
    有了官府發的紙鈔，或者有了網路，就不再靠金屬。"""
    trust = net or by is not None and script and paper and ship
    need = (
        (groups >= 1, '對象'), (groups >= 3, '三群以上的對象'), (trust or bronze and metal is not None, '大家都收的金屬和會打銅的人'),
        (net or by is not None and iron, '作保的國家或聯盟，和打錢用的鐵模'),
        (script and paper, '文字和紙'), (net or by is not None and paper and ship, '國家、印刷和遠洋的買賣'), (net, '網路'))
    for i, (ok, lack) in enumerate(need):
        if not ok:
            return i, lack
        if loads < LOADS[i + 1]:
            return i, '貨不夠多'
    return len(need), None


STEP = ('', 'swap', 'ring', 'weigh', 'mint', 'bill', 'bank', 'net')


def fresh(year):
    return dict(stage=0, at=year, up=None, down=None)


def step(s, year, can, loads, ref, lack=None):
    """推進到某一年。can 是現在撐得起的那一步。一次走一步，條件都要連續成立三代。"""
    hold = P['GEN'] * P['HOLD']
    n = dict(s)
    if can > s['stage']:
        n['down'] = None
        n['up'] = s['up'] if s['up'] is not None else year
        if year - n['up'] >= hold and year - s['at'] >= hold:
            c = STEP[s['stage'] + 1]
            if all(ref.get(k) is not None for k in CAUSES[c][1]):
                return dict(stage=s['stage'] + 1, at=year, up=year, down=None), dict(year=year, old=s['stage'], to=s['stage'] + 1, cause=c, ref={k: ref[k] for k in CAUSES[c][1]}, since=n['up'])
    elif can < s['stage'] and (loads < LOADS[s['stage']] * 4 // 10 or lack not in (None, '貨不夠多')):
        n['up'] = None
        n['down'] = s['down'] if s['down'] is not None else year
        if year - n['down'] >= hold and year - s['at'] >= hold:
            c = 'fade' if lack == '貨不夠多' else 'lost'
            return dict(stage=s['stage'] - 1, at=year, up=None, down=year), dict(year=year, old=s['stage'], to=s['stage'] - 1, cause=c, ref=dict(loads=loads) if c == 'fade' else dict(need=lack), since=n['down'])
    else:
        n['up'] = n['down'] = None
    return n, None


# ---------- 結帳：金屬不會憑空多出來 ----------
def pay(stock, owes, worths):
    """欠了好幾個人，用手上的金屬還。stock {金屬: 幾兩}，owes {債主: 值幾天工}，worths {金屬: 一兩值多少}。
    一代最多拿出 BUDGET 那麼多家底，不夠就照比例少還。回傳 {債主: {金屬: 幾兩}}。加起來不會超過手上有的。"""
    have = {m: q * P['BUDGET'] // 1000 for m, q in stock.items() if q > 0 and worths.get(m)}
    v = sum(q * worths[m] for m, q in have.items())
    o = sum(x for x in owes.values() if x > 0)
    if not v or not o:
        return {}
    a, b = (o, v) if o < v else (1, 1)          # 要拿出家底的幾分之幾
    out = {}
    for k in sorted(owes):
        if owes[k] <= 0:
            continue
        d = {m: q * owes[k] * a // (o * b) for m, q in have.items()}
        d = {m: q for m, q in d.items() if q}
        if d:
            out[k] = d
    return out


# ---------- 聯盟 ----------
def room(bronze=False, iron=False, script=False):
    """一個聯盟管得動幾個部落。"""
    return P['ROOM'][3 if script else 2 if iron else 1 if bronze else 0]


def binds(share, threat=False):
    """往來夠不夠結盟。回傳代號或 None。"""
    if share >= P['BIND']:
        return 'trade'
    if threat and share >= P['GUARD']:
        return 'guard'
    return None


def rivals(members, second, first):
    """盟裡有兩個差不多大的老大，會不會拆成兩個。"""
    return members >= P['CROWDED'] and second * 1000 >= first * P['RIVAL']


def feud(years, members, families, draw):
    """聯盟沒有常設的官府，隔幾代總會為了盟主、分帳吵翻。draw 是引擎抽的籤，0 到 999。"""
    a, b, c = P['FEUD']
    return years >= P['GEN'] * P['HOLD'] and draw < a + b * members + (c if families > 1 else 0)


def strength(people, tech):
    """打得動多少人：人數乘上兵器。"""
    return people * max(v for k, v in ARMS.items() if not k or k in tech) // 1000


def beats(a, b):
    return a * 1000 >= max(1, b) * P['BEAT']


def stays(how, share, power):
    """盟裡的部落留不留。how 是當初怎麼進來的，power 是盟主兵力除以他的（千分比）。"""
    if how == 'war' and share < P['BIND']:
        return power >= P['KEEP']
    return share >= P['LOOSE']


# ---------- 交通方便的地方長大 ----------
def aim(handy, stage, rail=False):
    """應該有多大（千分比）。handy 是做買賣的方便程度，和同地區的中位數相比；買賣越細緻，方便越有用。"""
    w = (0, 80, 200, 350, 500, 650, 800, 900)[stage]
    root = 1000                                  # handy 的 0.5 次方，整數開根號
    x = max(1, handy) * 1000
    while abs(root - x // root) > 1:
        root = (root + x // root) // 2
    return max(P['LEAST'], min(P['RAIL'] if rail else P['MOST'], 1000 + (root - 1000) * w // 1000 * (3 if root > 1000 else 1)))


def grow(g, goal):
    """一代往應有的大小走一步。"""
    d = (goal - g) * P['PULL']
    return g + (d // 1000 if d >= 0 else -(-d // 1000))


# ---------- 稽核 ----------
def audit(log, slow=True):
    """重看一次買賣的紀錄：沒憑據、不滿三代、跳步、接不上。"""
    bad, stage, at = [], 0, None
    hold = P['GEN'] * P['HOLD']
    for i, e in enumerate(log):
        k = CAUSES.get(e['cause'])
        if not k:
            bad.append((i, '不認得的原因'))
            continue
        if any(e['ref'].get(n) is None for n in k[1]):
            bad.append((i, '沒有憑據'))
        if slow and not k[2] and e['year'] - e['since'] < hold:
            bad.append((i, '不滿三代'))
        if slow and at is not None and e['year'] - at < hold:
            bad.append((i, '改得太密'))
        if slow and (e['old'] != stage or abs(e['to'] - e['old']) != 1):
            bad.append((i, '接不上'))
        stage, at = e['to'], e['year']
    return bad


def closed(start, mined, worn, now):
    """金屬的總帳：原有加挖出來，等於現在有加磨掉。"""
    ks = set(start) | set(mined) | set(worn) | set(now)
    return all(start.get(m, 0) + mined.get(m, 0) == now.get(m, 0) + worn.get(m, 0) for m in ks)

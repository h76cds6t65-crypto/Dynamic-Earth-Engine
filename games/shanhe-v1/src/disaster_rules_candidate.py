"""自然災害的規則：多大、死多少、擋掉多少、接著引發什麼、逃去哪裡、多久補回來，以及拖累貿易和國家多少。

只用標準庫和整數，不讀時鐘、不用亂數、不寫入世界。什麼時候發生、發生在哪裡由 disaster_engine_candidate.py 決定，這裡只算後果。
千分比用 0 到 1000；死傷用「十萬分之幾」（1000 = 1%）。
死傷的常數拿真實災害的一半校準、另一半檢查（history_cases.py）；貿易和國家的常數照朝代壽命的統計調整，其餘是設計值。
"""

P = dict(
    GEN=30,               # 一代幾年
    HEAL=90,              # 沒什麼往來的地方，少掉的人幾年補回六成
    HEAL_HUB=45,          # 四通八達的地方，外地人會搬來，補得快
    MOUTH=5,              # 兩個人一年吃幾馱糧
    RUSH=350,             # 平常運貨的力氣，救急時有幾成拿得出來運糧（千分比）
    STARVE=60,            # 缺了一整年的糧，死千分之幾；缺越多死得越快（平方）
    LEAN=130,             # 缺糧超過 EDGE 以後，每多缺一年再多死千分之幾
    EDGE=200,             # 缺到千分之幾年以內，還撐得過去
    WORST=220,            # 一場災害一個縣最多餓死千分之幾
    FLEE=90,              # 缺一整年的糧，走掉千分之幾
    BACK=600,             # 逃走的人，事後回來的千分比
    ROOM=30,              # 收容的地方，最多接下自己人口的千分之幾
    IMMUNE=700,           # 剛得過的地方，擋掉千分之幾
    FADE=60,              # 免疫每幾年少一半
    WARM=70,              # 每暖一度，最大的雨多千分之幾
    COLD=1400,            # 冷的年代，乾旱、蝗災、瘟疫多幾成（千分比）
    PLOUGH=4000,          # 上游開墾滿了，大河決堤多幾倍（千分比，加在一倍上面）
    REBUILD=50,           # 有了電以後，過幾年大部分的房子才換成鋼骨水泥
    KEEP=1000,            # 十萬分之幾以上才算這縣的大災
    MEND=20,              # 沒什麼往來的地方，斷掉的買賣幾年恢復六成
    MEND_HUB=8,           # 四通八達的地方，幾年恢復六成
    NEED=930,             # 國家一年要花掉平常稅收的千分之幾
    POT=2500,             # 國庫最多存千分之幾年的稅收
    DEBT=1500,            # 最多欠千分之幾年
    GRAIN=5,              # 一個人一年的糧，等於他繳幾年的稅
    REACH=120,            # 官府一年最多替一縣補上千分之幾年的糧，受限於運糧
    NEGLECT=1500,         # 民心散了，堤沒人修，決堤多千分之幾
    TRUST=860,            # 剛立國、日子平順的民心
    AGE=800,              # 立國每過一千年掉多少民心（一百年掉 80），最多掉 250
    SPARK=4000,           # 沒事也可能改朝換代：五年裡百萬分之幾
    RUST=60,              # 立國每多一年，再多百萬分之幾，算到 400 年
    ANGER=250,            # 民心缺口（平方）換成改朝換代的機會
)

# 代號: (名稱, 一句話, 紀錄裡一定要有的憑據, 可以由哪些災害引發)
KINDS = {
    'quake': ('地震', '地底的岩層忽然錯開', ('mag',), ()),
    'wave': ('海嘯', '海底一震，海水整片推上岸', ('mag',), ('quake', 'erupt')),
    'slide': ('山崩堵河', '山坡垮下來堵住河，水積滿以後一次衝開', ('days',), ('quake',)),
    'erupt': ('火山', '地底的岩漿衝了出來', ('vei',), ()),
    'cold': ('寒年', '火山灰遮住太陽，夏天不暖，雨也少', ('years',), ('erupt',)),
    'storm': ('颱風', '海上的大風雨撲上岸，海水跟著漲', ('wind',), ()),
    'flood': ('洪水', '河水漫過堤防', ('size',), ('slide', 'storm')),
    'drought': ('乾旱', '該下的雨沒有下', ('years',), ()),
    'locust': ('蝗災', '乾掉的河灘孵出蝗蟲', ('years',), ('drought', 'flood')),
    'plague': ('瘟疫', '病跟著人和貨走', ('fresh',), ('drought', 'flood', 'cold')),
    'fire': ('大火', '房子連著燒', ('share',), ('quake',)),
    'solar': ('太陽風暴', '太陽噴出的氣流打亂了地球的磁場', ('force',), ()),
}

# 擋災的辦法。代號: (說明, 要會什麼, {災害: 剩下千分之幾})。會了更好的，就用更好的，不相乘
GUARDS = {
    'hut': ('茅屋和帳篷，倒了也壓不死多少人', None, {'quake': 200, 'fire': 500}),
    'brick': ('磚瓦房，倒下來很要命', 'brick', {'quake': 1000, 'fire': 1000}),
    'earth': ('夯土牆和窯洞，屋頂又厚又重，一塌就整個埋住', 'earth', {'quake': 4000, 'fire': 500}),
    'wood': ('木頭和竹子的房子，搖了會晃，不容易整片壓下來', 'wood', {'quake': 200, 'fire': 1000}),
    'concrete': ('鋼骨水泥，可是沒照耐震的規矩蓋', 'frame', {'quake': 60, 'fire': 350}),
    'code': ('房子照耐震的規矩蓋', 'net', {'quake': 30, 'fire': 60}),
    'dyke': ('修堤、挖水道', 'water', {'flood': 700, 'storm': 850}),
    'dam': ('水庫和水文站', 'electric', {'flood': 100}),
    'radio': ('廣播叫大家先走', 'electric', {'storm': 800, 'wave': 600, 'erupt': 100}),
    'alarm': ('衛星看著，警報傳到每個人手上', 'net', {'storm': 40, 'wave': 150, 'erupt': 20, 'flood': 20, 'fire': 40}),
    'isolate': ('外來的船和人先隔離四十天', 'ship', {'plague': 800}),
    'sewer': ('自來水和下水道', 'steam', {'plague': 250}),
    'vaccine': ('疫苗和抗生素', 'electric', {'plague': 25}),
    'gene': ('幾週就做得出新疫苗', 'net', {'plague': 6}),
}

QUAKE_DEAD = (0, 0, 0, 0, 0, 0, 0, 5, 150, 2200, 10000, 22000, 32000)          # 各級震度，磚瓦房死十萬分之幾
DROWN = (0, 0, 0, 60, 160, 400, 1000, 2500, 6200, 15600, 30000, 35000)         # 風暴潮幾公尺，住在低地的人淹死十萬分之幾
LAST = (0, 1000, 1800, 2400, 2800, 3100, 3300, 3400)                          # 連著幾年歉收，等於缺了千分之幾年：人會改吃別的、會走，後面幾年沒那麼要命
WORTH = ((None, 60), ('brick', 300), ('ship', 450), ('steam', 900), ('electric', 2600), ('net', 5200))   # 一個人的房子和家當值幾天工


def lg(n):
    """以二為底的對數乘一千，只用整數。"""
    if n <= 0:
        raise ValueError('要大於零')
    b = n.bit_length() - 1
    x = (n << 20) >> b
    r, s = b * 1000 * 1024, 512 * 1000
    for _ in range(10):
        x = x * x >> 20
        if x >= 2 << 20:
            x >>= 1
            r += s
        s //= 2
    return r // 1024


def ramp(t, x, unit=100):
    """查表，兩格之間拉直線。x 是格數乘 unit。"""
    if x <= 0:
        return t[0]
    i, f = divmod(x, unit)
    return t[-1] if i >= len(t) - 1 else t[i] + (t[i + 1] - t[i]) * f // unit


# ---------- 有多大 ----------
def shake(mag10, km):
    """離斷層 km 公里的地方搖得多厲害。回傳震度乘一百（十二級）。"""
    return max(0, min(1200, 13 * mag10 + 536 - 6931 * lg(km * km + 225) // 100000))


def rupture(mag10):
    """斷層裂多長，公里。六級十幾公里，八級將近兩百，九級七百多。"""
    t = {60: 12, 65: 25, 70: 49, 75: 97, 80: 190, 85: 375, 90: 740}
    a = max(60, min(90, mag10 // 5 * 5))
    b = min(90, a + 5)
    return t[a] + (t[b] - t[a]) * max(0, min(5, mag10 - a)) // 5


def runup(mag10, km):
    """海嘯在 km 公里外的岸邊有多高，公分。不到七點五級、離得太遠都不算。"""
    if mag10 < 75:
        return 0
    top = 300 + (mag10 - 75) * 110
    return top * 250 // (250 + max(0, km)) if km <= 3000 else 0


def surge(wind, shelf, tide=0):
    """颱風推上岸的水有多高，公分。shelf：外海有幾成是淺灘（千分比），越淺堆得越高；tide：剛好漲潮或退潮，加減幾公分。"""
    a = max(0, wind - 30) * (1000 + 2 * shelf) // 470
    return max(0, a + tide) if a else 0


def ash(vei, km):
    """火山灰和火山碎屑有多要命，千分比。"""
    r = {5: 12, 6: 30, 7: 80}.get(vei, 0)
    return 0 if not r or km >= r * 4 else 1000 if km <= r // 2 else 1000 * (r * 4 - km) ** 2 // (r * 4 - r // 2) ** 2


def chill(vei, north):
    """火山把夏天變冷，一年少收千分之幾。north：離赤道多遠、多高，千分比；越靠近種得活的邊緣，少得越多。"""
    return {6: 100, 7: 280}.get(vei, 0) * (300 + north) // 1000


def dry(size, core, rain):
    """乾旱一年少收千分之幾。core：離旱區中心多近（千分比）；rain：平常的雨夠不夠（千分比）。
    終年多雨的地方少一點還撐得住；半乾的農地最怕；本來就沒什麼雨的地方，靠河和放牧，也少掉一些。"""
    weak = 1000 - rain if rain >= 400 else 500 + rain // 4
    return min(950, {1: 640, 2: 800, 3: 930}[size] * core // 1000 * (520 + weak) // 1000)


# ---------- 擋掉多少 ----------
def guard(kind, tech):
    """回傳 (剩下千分之幾, 靠什麼擋)。tech 是這裡會的東西。沒有辦法就是一千、None。
    地震看的是房子：wood 是多雨的地方蓋木屋，earth 是乾的地方蓋土屋（會超過一千，比磚房還要命），
    frame 是大部分房子換成了鋼骨水泥（有電以後 REBUILD 年）。"""
    best, how = 1000, None
    for k, (_, need, eff) in GUARDS.items():
        if kind in eff and (need is None or need in tech):
            if kind in ('quake', 'fire') or eff[kind] <= best:
                best, how = eff[kind], k
    return best, how


def crush(level, tech):
    """地震壓死多少人，十萬分之幾。"""
    return ramp(QUAKE_DEAD, level) * guard('quake', tech)[0] // 1000


def drown(cm, low, tech, kind='storm'):
    """海水上岸淹死多少人，十萬分之幾。low：住在低地海邊的人，千分比。兩公尺以下多半沒事。
    風暴潮淹得遠，水每高一公尺，死的人多一倍半；海嘯只掃過岸邊幾公里，住在低地的人裡大約十四個有一個碰上。"""
    a = max(0, min(40000, (cm - 200) * 60)) // 14 if kind == 'wave' else ramp(DROWN, cm)
    return a * low // 1000 * guard(kind, tech)[0] // 1000


def gale(wind, tech):
    """大風吹倒房子壓死的人，十萬分之幾。wind：海里每小時。"""
    return max(0, wind - 50) * 3 // 10 * guard('storm', tech)[0] // 1000


def blaze(level, town, tech):
    """大震以後燒死多少人，十萬分之幾。town：住在房子擠在一起的地方的人，千分比。"""
    return max(0, level - 700) * 30 * town // 1000 * guard('fire', tech)[0] // 1000


def breach(size, plain, tech):
    """決堤死多少人，十萬分之幾，當下淹死和後來餓死、病死的都算。plain：住在河邊低地的人，千分比。"""
    return {1: 570, 2: 2140, 3: 12900}[size] * plain // 1000 * guard('flood', tech)[0] // 1000


def sick(fresh, luck, immune, tech):
    """瘟疫死多少人，十萬分之幾。fresh：這裡的人從沒碰過；luck：各地碰運氣，600 到 1400。"""
    base = 40000 if fresh else 4000
    return base * luck // 1000 * (1000 - immune) // 1000 * guard('plague', tech)[0] // 1000


def fade(immune, years):
    """免疫隔幾年剩多少。每 FADE 年少一半。"""
    return immune * 1000 // max(1000, 1000 + 1000 * years // P['FADE']) if years < P['FADE'] else fade(immune // 2, years - P['FADE'])


# ---------- 餓肚子 ----------
def store(tech, state, league):
    """倉裡有多少糧，千分之幾年。"""
    s = 50 + (30 if 'water' in tech else 0) + (30 if league else 0)
    if state and 'write' in tech:
        s = max(s, 120 + (40 if 'paper' in tech else 0))
    for t, v in (('steam', 180), ('electric', 500), ('net', 1000)):
        if t in tech:
            s = v
    return s


def haul(loads, people, tech, safe, aid=0):
    """一年運得進多少糧，千分之幾年。loads：平常一年經手幾馱；safe：往來的對象有幾成沒受災（千分比）；aid：遠方送來的救濟，千分之幾年。"""
    rush = P['RUSH'] * (2 if 'rail' in tech else 1) * (8 if 'electric' in tech else 1) * (5 if 'net' in tech else 1)
    return min(1000, loads * rush * 2 // P['MOUTH'] // max(1, people) * safe // 1000 + aid)


def hunger(lost, years, kept, brought):
    """缺糧。lost：一年少收千分之幾；years：連著幾年；kept：倉裡的；brought：一年運得進多少。
    回傳 (缺了千分之幾年, 死十萬分之幾, 走千分之幾)。"""
    short = max(0, max(0, lost - brought) * LAST[min(7, years)] // 1000 - kept)
    dead = min(P['WORST'], P['STARVE'] * short * short // 1000000 + P['LEAN'] * max(0, short - P['EDGE']) // 1000)
    return short, dead * 100, min(300, P['FLEE'] * short // 1000)


# ---------- 接著引發什麼 ----------
def leads(kind, cause):
    """這種災害能不能由那種災害引發。沒有原因的，只能是自己會發生的那幾種。"""
    return cause in KINDS[kind][3] if cause else not KINDS[kind][3] or kind in ('flood', 'plague')


def follow(kind, **a):
    """一場災害接著引發什麼。a 是條件，缺的不算。回傳代號清單。"""
    o = []
    if kind == 'quake':
        if a.get('sea') and a.get('mag', 0) >= 78 and a.get('depth', 99) <= 50:
            o.append('wave')
        if a.get('mag', 0) >= 72 and a.get('steep', 0) >= 10 and a.get('river'):
            o.append('slide')
        if a.get('level', 0) >= 850 and 'brick' in a.get('tech', ()):
            o.append('fire')
    elif kind == 'erupt':
        if a.get('sea') and a.get('vei', 0) >= 6:
            o.append('wave')
        if a.get('vei', 0) >= 6:
            o.append('cold')
    elif kind in ('drought', 'flood') and a.get('marsh') and a.get('years', 1) >= (2 if kind == 'drought' else 1):
        o.append('locust')
    return o


def swarm(years):
    """蝗蟲吃掉的收成，千分比。"""
    return min(500, 180 + 110 * years)


# ---------- 有人的地方才有的事 ----------
def outage(level, tech):
    """停水停電幾天。level：受災的輕重，千分比。沒有電的時代，沒有這回事。"""
    if 'electric' not in tech:
        return 0
    return level * (20 if 'net' in tech else 45) // 1000


def damage(level, tech):
    """一個人平均賠掉幾天工。level：毀掉幾成（千分比）。"""
    w = 60
    for t, v in WORTH:
        if t is None or t in tech:
            w = v
    return w * level // 1000


def levee(size, silt, plough, order=1000):
    """大河決堤一萬年幾次（一段河）。silt：泥沙一到三級；plough：上游開墾了幾成（千分比）；order：民心，官府管不管得動修堤。
    泥沙多、開墾多，河床墊高，越容易決；沒有人修堤，更容易決。"""
    a = {1: (40, 80, 220), 2: (2, 4, 9), 3: (0, 2, 5)}[size][silt - 1] * (1000 + P['PLOUGH'] * plough // 1000 * silt // 3) // 1000
    return a * (1000 + P['NEGLECT'] * (1000 - order) // 1000) // 1000


# ---------- 人數 ----------
def toll(people, parts):
    """同一場災害裡的好幾種死法。parts：[(代號, 十萬分之幾), …]，照順序。前面死掉的人不會再死一次。
    回傳 (還活著的, {代號: 死了多少})。"""
    left, o = people, {}
    for k, v in parts:
        d = min(left, left * v // 100000)
        o[k] = o.get(k, 0) + d
        left -= d
    return left, o


def shelter(people, rooms):
    """people 個人逃出來，rooms 是 [(地方, 收得下幾個), …]。先到先收。回傳 (各地收了多少, 還沒有地方去的)。"""
    o, left = {}, people
    for k, r in rooms:
        t = min(left, max(0, r))
        if t:
            o[k] = o.get(k, 0) + t
            left -= t
    return o, left


def heal(size, years, links, slow=None, fast=None):
    """補回來。size：剩下平常的千分之幾；links：往來多方便（千分比）。補的是「少掉的那一塊」，不會超過平常。
    沒寫 slow、fast 就是人口；買賣用 mend()。"""
    if size == 1000 or years <= 0:
        return size
    slow, fast = slow or P['HEAL'], fast or P['HEAL_HUB']
    tau = slow - (slow - fast) * min(1000, links) // 1000
    gap = 1000 - size
    for _ in range(years // 5):
        gap = gap * tau // (tau + 5) if gap > 0 else -(-gap * tau // (tau + 5))
    return 1000 - gap


# ---------- 買賣 ----------
# 各種災害把買賣打斷多少：這縣受災多重（千分比）乘上這個千分比，最多斷九成
CUT = {'quake': 800, 'wave': 900, 'slide': 1000, 'erupt': 900, 'cold': 350, 'storm': 800, 'flood': 900, 'drought': 450, 'locust': 300, 'plague': 1000, 'fire': 700, 'solar': 800}


def cut(kind, hard):
    """這縣的買賣少掉千分之幾。hard：受災多重，千分比。路斷了、市集關了、沒人出門、沒東西好賣。"""
    return min(900, max(0, hard) * CUT[kind] // 1000)


def mend(size, years, links):
    """買賣恢復，比人口快得多。"""
    return heal(size, years, links, P['MEND'], P['MEND_HUB'])


# ---------- 國家 ----------
def income(people, usual, trade):
    """一年收得到平常幾成的稅，千分比。people、usual：現在和平常的人數；trade：買賣剩幾成。農戶的稅佔六成，買賣的稅佔四成。"""
    return 1000 * people // max(1, usual) * (600 + 400 * trade // 1000) // 1000


def purse(pot, got, years):
    """國庫。got：一年收到平常的千分之幾。存得多有上限，欠也有上限。"""
    return max(-P['DEBT'], min(P['POT'], pot + (got - P['NEED']) * years))


def relief(pot, order, want):
    """賑災。want：全國平均每人缺千分之幾年的糧。回傳 (補得上千分之幾, 花掉多少)。國庫空了、官府叫不動人，就補不了。"""
    if want <= 0 or pot <= 0 or order < 300:
        return 0, 0
    cost = want * P['GRAIN']
    share = min(1000, pot * 1000 // cost)
    return share, cost * share // 1000


def anger(dead, unfed):
    """一場災掉多少民心。dead：全國死了千分之幾；unfed：沒人管的缺糧，全國平均千分之幾年。"""
    return min(450, dead * 3 + unfed // 2)


def calm(order, age, pot, tax=1000):
    """過五年，民心往平常的樣子靠回去八分之一。立國越久積弊越多，國庫欠債、稅重，平常的樣子就低。"""
    aim = P['TRUST'] - min(250, age * P['AGE'] // 1000) - (min(200, -pot // 5) if pot < 0 else 0) - (tax - 1000) // 4
    d = max(50, min(1000, aim)) - order
    return order + (d // 8 if d >= 0 else -(-d // 8))


def topple(order, age, modern=False):
    """五年裡改朝換代的機會，百萬分之幾。"""
    a = P['SPARK'] + P['RUST'] * min(400, age) + (1000 - order) ** 2 * P['ANGER'] // 1000
    return a // 2 if modern else a


def ruin(order, luck):
    """倒了以後亂幾年、死千分之幾、買賣剩幾成。民心還在，就是換一批人當家；民心散了才會大亂。luck：0 到 999。"""
    if order >= 550:
        return luck % 4, luck % 20, 850
    gap = 550 - order
    return 5 + gap * (200 + luck) // 30000 * 5, 30 + gap * (300 + luck) // 2000, 700 - gap * 6 // 10


class Book:
    """一本死亡簿。同一場災害重送幾次，只記一次。"""

    def __init__(self):
        self.seen = {}

    def post(self, event, place, dead):
        k = (event, place)
        if k in self.seen:
            if self.seen[k] != dead:
                raise ValueError('同一場災害、同一個地方，人數對不上')
            return 0
        self.seen[k] = dead
        return dead


def audit(log):
    """log：依年份排好的事件。回傳有問題的 [(第幾筆, 說明)]。"""
    bad = []
    for i, e in enumerate(log):
        if e['kind'] not in KINDS:
            bad.append((i, '不認得的災害'))
            continue
        if any(e.get('ref', {}).get(k) is None for k in KINDS[e['kind']][2]):
            bad.append((i, '沒有憑據'))
        p = e.get('from')
        if p is not None:
            if not (0 <= p < i) or log[p]['year'] > e['year']:
                bad.append((i, '原因在後面'))
            elif not leads(e['kind'], log[p]['kind']):
                bad.append((i, '這種災害不會引發它'))
        elif not leads(e['kind'], None):
            bad.append((i, '沒有原因'))
        for c, before, dead, gone, stay in e.get('hit', ()):
            if before != dead + gone + stay or min(dead, gone, stay) < 0:
                bad.append((i, '人數沒有對上'))
    return bad

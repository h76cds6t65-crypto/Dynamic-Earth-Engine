"""拿真實的災害檢查規則：把當時的條件餵給 disaster_rules_candidate.py，看算出來的死亡人數和紀錄差幾倍。

死亡人數、規模、風速、水高有出處（SRC）。以下是照一般資料估的，可能差一兩倍：震區的人口密度、住在低地的人數、被淹的人數、收成少了幾成、倉裡和運進來的糧。
所以洪水和饑荒對得準，有一部分是因為災區的大小本來就照紀錄填；地震和颱風比較像真的考試。
同一種災照年份排好，單數筆拿來校準，雙數筆只拿來檢查。「夯土房和窯洞」這一條是看過全部地震以後才加的，檢查組不算完全沒看過。
直接執行會印出對照表。"""
import json
import math
import statistics

try:
    from . import disaster_rules_candidate as R
except ImportError:
    import disaster_rules_candidate as R

W = 'https://en.wikipedia.org/wiki/'
SRC = dict(
    q=W + 'List_of_deadly_earthquakes_since_1900', q0=W + '1556_Shaanxi_earthquake', b='https://pmc.ncbi.nlm.nih.gov/articles/PMC3302549', bs='https://en.banglapedia.org/index.php/Cyclone', bt='https://www.adrc.asia/countryreport/BGD/2013/BGD_CR2013B.pdf',
    t=W + 'List_of_the_deadliest_tropical_cyclones', sh=W + '1922_Shantou_typhoon', f=W + 'List_of_deadliest_floods', fc=W + 'List_of_famines_in_China', fi=W + 'Timeline_of_major_famines_in_India_during_British_rule', v=W + 'List_of_volcanic_eruptions_by_death_toll',
    bd='https://cepr.org/article/how-black-death-changed-europes-cities', fl=W + '1918_flu_pandemic_in_India',
    dy='https://yuhuawang.scholars.harvard.edu/resource/wangyuhuawhatcanthechinesecommunistpartylearnpdf', em='https://www.discovermagazine.com/health/the-fall-of-empires-as-an-exponential-distribution', ag='https://pmc.ncbi.nlm.nih.gov/articles/PMC10691336/')
EARTH, BRICK, WOOD = ('brick', 'earth'), ('brick',), ('brick', 'wood')
LOOSE, CODE = ('brick', 'frame'), ('brick', 'frame', 'net')            # 沒照耐震蓋的水泥房；照耐震蓋的
E1, E2 = ('water', 'electric'), ('water', 'electric', 'net')                  # 有廣播；有人通知、先撤離

# 年, 名字, 規模乘十, 每平方公里幾人, 離人住的地方最近幾公里, 房子, 大城 [(幾人, 離斷層幾公里)], 死亡最少, 最多, 出處
QUAKE = [
    (1556, '陝西', 80, 45, 0, EARTH, [], 830000, 830000, 'q0'), (1905, '坎格拉', 78, 75, 0, BRICK, [], 20000, 20000, 'q'), (1920, '海原', 85, 17, 0, EARTH, [], 180000, 273407, 'q'), (1923, '關東', 79, 320, 15, WOOD, [(2500000, 50), (450000, 15)], 105000, 142807, 'q'),
    (1927, '古浪', 79, 14, 0, EARTH, [], 40912, 200000, 'q'), (1931, '富蘊', 79, 1, 0, EARTH, [], 10000, 10000, 'q'), (1932, '昌馬', 76, 1, 0, EARTH, [], 275, 275, 'q'), (1933, '疊溪', 73, 20, 0, BRICK, [], 6865, 6865, 'q'), (1934, '尼泊爾和比哈爾', 81, 130, 30, BRICK, [], 6000, 10700, 'q'),
    (1935, '奎達', 77, 8, 0, EARTH, [(65000, 8)], 30000, 60000, 'q'), (1935, '新竹台中', 71, 190, 0, BRICK, [], 3276, 3410, 'q'), (1944, '東南海', 81, 300, 45, WOOD, [], 998, 1251, 'q'), (1946, '南海', 81, 200, 40, WOOD, [], 1330, 2000, 'q'), (1948, '阿什哈巴德', 72, 6, 0, EARTH, [(130000, 12)], 19800, 110000, 'q'),
    (1950, '阿薩姆', 86, 14, 0, WOOD, [], 1500, 3300, 'q'), (1970, '通海', 72, 110, 0, BRICK, [], 10000, 15621, 'q'), (1974, '昭通', 68, 100, 0, BRICK, [], 1541, 1541, 'q'), (1975, '海城', 70, 220, 0, BRICK, [], 1328, 10000, 'q'), (1976, '唐山', 76, 420, 0, BRICK, [(1000000, 0)], 242000, 655237, 'q'),
    (1988, '瀾滄耿馬', 70, 45, 0, WOOD, [], 730, 748, 'q'), (1990, '呂宋', 77, 180, 0, LOOSE, [(180000, 40)], 1621, 2430, 'q'), (1993, '拉圖爾', 62, 150, 0, BRICK, [], 9748, 9748, 'q'), (1995, '神戶', 69, 900, 0, LOOSE, [(1500000, 3)], 5502, 6434, 'q'), (1999, '集集', 77, 250, 0, LOOSE, [], 2297, 2489, 'q'),
    (2001, '古吉拉特', 76, 45, 0, BRICK, [(140000, 25)], 20023, 20023, 'q'), (2005, '喀什米爾', 76, 240, 0, BRICK, [], 87351, 87351, 'q'), (2006, '日惹', 64, 950, 0, BRICK, [], 5749, 5749, 'q'), (2008, '汶川', 79, 160, 0, LOOSE, [], 69195, 87600, 'q'), (2009, '巴東', 76, 160, 60, LOOSE, [(850000, 70)], 1115, 1115, 'q'),
    (2010, '玉樹', 69, 2, 0, EARTH, [(90000, 8)], 2698, 2698, 'q'), (2015, '尼泊爾', 78, 230, 12, BRICK, [(2500000, 30)], 8964, 8964, 'q'), (2024, '能登', 75, 70, 0, CODE, [], 557, 557, 'q'), (2025, '緬甸', 77, 110, 0, LOOSE, [(1500000, 12)], 2610, 5400, 'q')]
# 年, 名字, 最大風速（公里每小時）, 水高（公分，沒量到就空著，用風速算）, 住在低地海邊的人（萬）, 淺灘千分比, 會什麼, 死亡最少, 最多, 出處
_B = [(1960, 8119, 210, 530, 350), (1961, 11466, 146, None, 360), (1963, 11520, 203, 475, 380), (1965, 20152, 210, 565, 400), (1966, 850, 146, 635, 410), (1970, 500300, 223, 800, 450), (1973, 183, 122, None, 470), (1974, 50, 162, None, 480), (1985, 11069, 154, 380, 640), (1986, 12, 100, None, 650),
      (1988, 9590, 162, None, 680), (1990, 132, 102, None, 700), (1991, 138958, 225, 680, 720), (1994, 170, 200, None, 760), (1995, 172, 100, None, 780), (1997, 410, 225, 385, 800), (1998, 233, 112, None, 820), (2007, 4234, 250, 440, 900), (2008, 15, 80, None, 900), (2009, 197, 95, None, 910)]
STORM = [(y, '孟加拉', w, h, p, 900, () if y < 1972 else E1 if y < 1992 else E2, d, d, 'b') for y, d, w, h, p in _B] + [
    (1922, '汕頭', 160, 370, 120, 500, (), 50000, 100000, 'sh'), (1959, '伊勢灣', 215, 390, 120, 500, E1, 5000, 5098, 't'), (2008, '納吉斯', 200, 430, 350, 900, (), 138366, 138374, 't'), (2013, '海燕', 305, 550, 100, 200, E2, 6352, 6352, 't')]
# 年, 名字, 級, 被淹的人（萬）, 會什麼, 死亡最少, 最多, 出處。餓死、病死的算在裡面
FLOOD = [
    (1887, '黃河', 3, 1500, ('water',), 1000000, 2000000, 'f'), (1931, '長江淮河', 2, 2800, ('water',), 422000, 2000000, 'f'), (1935, '長江', 2, 1000, ('water',), 145000, 145000, 'f'), (1938, '黃河花園口，人挖開的', 3, 900, ('water',), 470000, 500000, 'f'), (1939, '天津', 1, 600, ('water',), 20000, 20000, 'f'),
    (1954, '長江', 2, 1800, E1, 33000, 33000, 'f'), (1963, '海河', 1, 1000, E1, 5154, 5154, 'f'), (1991, '江淮', 2, 1500, E2, 1723, 1723, 'f'), (1998, '長江', 2, 1400, E2, 3656, 3656, 'f'), (2010, '巴基斯坦', 2, 1400, E2, 1985, 1985, 'f')]
# 年, 名字, 受災的人（萬）, 少收千分之幾, 幾年, 倉糧（千分之幾年）, 運得進（千分之幾年）, 死亡最少, 最多, 出處
FAMINE = [
    (1743, '直隸，官府放糧', 1600, 650, 1, 500, 60, 0, 40000, 'fc'), (1769, '孟加拉', 3000, 700, 2, 80, 40, 2000000, 10000000, 'fi'), (1837, '阿格拉', 800, 800, 1, 60, 20, 800000, 800000, 'fi'), (1860, '上多阿布', 1300, 800, 1, 60, 40, 2000000, 2000000, 'fi'), (1865, '奧里薩', 370, 800, 2, 60, 20, 1000000, 1000000, 'fi'),
    (1868, '拉傑普塔納', 1600, 700, 2, 80, 60, 1500000, 1500000, 'fi'), (1873, '比哈爾，全力救災', 1700, 700, 1, 80, 560, 0, 30000, 'fi'), (1876, '華北', 10800, 750, 3, 150, 60, 9500000, 13000000, 'fc'), (1876, '印度南部', 5850, 750, 2, 80, 90, 6100000, 10300000, 'fi'), (1896, '印度', 7000, 720, 1, 80, 150, 1000000, 5000000, 'fi'),
    (1899, '印度', 6000, 780, 1, 80, 120, 3000000, 10000000, 'fi'), (1920, '華北，鐵路和外國救災', 3000, 750, 1, 120, 350, 500000, 500000, 'fc'), (1928, '華北西北', 5700, 700, 3, 100, 130, 6000000, 10000000, 'fc'), (1942, '河南', 3000, 700, 1, 60, 60, 700000, 3000000, 'fc')]
# 年, 名字, 級, 三十公里內幾萬人, 會什麼, 死亡最少, 最多, 出處。只收直接燒死、埋死為主的，海嘯和饑荒另外算
ERUPT = [
    (1257, '林賈尼', 7, 6, (), 15000, 20000, 'v'), (1586, '克盧德', 5, 30, (), 10000, 10000, 'v'), (1640, '駒岳', 5, 1.2, (), 700, 700, 'v'), (1815, '坦博拉，直接', 7, 2.5, (), 11000, 12000, 'v'), (1822, '加隆貢', 5, 20, (), 4011, 4011, 'v'), (1963, '阿貢', 5, 30, (), 1584, 1584, 'v'), (1991, '皮納圖博，先撤離', 6, 50, E2, 847, 847, 'v')]
# 年, 名字, 多少人碰上（萬）, 是不是新病, 會什麼, 死亡最少, 最多, 出處
PLAGUE = [(1348, '黑死病，歐洲', 7500, True, (), 30000000, 30000000, 'bd'), (1918, '流感，印度', 30500, False, (), 12000000, 18000000, 'fl')]


def quake(mag, dens, near, house, city):
    t = frozenset(house)
    g, L, n = R.guard('quake', t)[0], R.rupture(mag), 0
    f = lambda km: R.ramp(R.QUAKE_DEAD, R.shake(mag, km)) * g / 1e8
    for r in range(near, 300, 4):
        n += dens * 4 * ((2 * L + 2 * math.pi * (r + 2)) if not near else (L + math.pi * (r + 2))) * f(r + 2)       # 斷層在岸外，只有一邊有人
    for p, km in city:
        n += p * f(km) + (p * R.blaze(R.shake(mag, km), 1000, t) / 1e5 if 'wood' in house else 0)
    return n


def storm(kmh, cm, low, shelf, tech):
    w, t = round(kmh / 1.852), frozenset(tech)
    return low * 1e4 * (R.drown(R.surge(w, shelf) if cm is None else cm, 1000, t) + R.gale(w, t)) / 1e5


def flood(size, n, tech):
    return n * 1e4 * R.breach(size, 1000, frozenset(tech)) / 1e5


def famine(n, lost, years, kept, brought):
    return n * 1e4 * R.hunger(lost, years, kept, brought)[1] / 1e5


def erupt(vei, n, tech):
    r = range(1, 31, 2)
    return n * 1e4 * sum(R.ash(vei, k) * k for k in r) / sum(r) * 12 / 1e5 * R.guard('erupt', frozenset(tech))[0] / 1000


def plague(n, new, tech):
    return n * 1e4 * R.sick(new, 1000, 0, frozenset(tech)) / 1e5


TABLE = [('quake', '地震', QUAKE, quake), ('storm', '颱風', STORM, storm), ('flood', '洪水', FLOOD, flood), ('hunger', '饑荒', FAMINE, famine), ('erupt', '火山', ERUPT, erupt), ('plague', '瘟疫', PLAGUE, plague)]


def miss(p, a, b):
    """差幾倍，取十為底的對數。落在紀錄的範圍裡算零；三十人以下當三十人。"""
    p, a, b = max(p, 30), max(a, 30), max(b, 30)
    return 0. if a <= p <= b else math.log10(p / b) if p > b else math.log10(p / a)


def rows():
    """[(種類, 年, 名字, 算出來的, 紀錄最少, 紀錄最多, 'fit' 或 'test', 出處)]"""
    o = []
    for k, _, L, f in TABLE:
        for i, r in enumerate(sorted(L, key=lambda r: (r[0], r[1]))):
            o.append((k, r[0], r[1], round(f(*r[2:-3])), *r[-3:-1], 'test' if i % 2 else 'fit', SRC[r[-1]]))
    return o


def score(L):
    """只看紀錄上死一千人以上的，小災的人數受運氣影響太大。"""
    e = [miss(*r[3:6]) for r in L if r[5] >= 1000]
    return dict(n=len(e), times=round(10 ** statistics.median(map(abs, e)), 1), within3=sum(abs(v) <= .478 for v in e), bias=round(10 ** statistics.mean(e), 1))


if __name__ == '__main__':
    A = rows()
    for k, n, *_ in TABLE:
        L = [r for r in A if r[0] == k]
        print(n, '校準', score([r for r in L if r[6] == 'fit']), '檢查', score([r for r in L if r[6] == 'test']) if any(r[6] == 'test' for r in L) else '')
        for r in L:
            print('  ', r[1], r[2], f'算 {r[3]:,}', f'紀錄 {r[4]:,}' + (f' 到 {r[5]:,}' if r[5] != r[4] else ''), '' if r[6] == 'fit' else '（檢查）')
    print('檢查組全部', score([r for r in A if r[6] == 'test']), '全部', score(A))

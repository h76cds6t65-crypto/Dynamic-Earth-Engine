"""拿真實的科技史檢查規則。分三種：算得出來的（書剩幾本、孤島忘掉多少）、整套機制跑很多次才看得到的（tech_compare.mjs），和只能對照說明的失傳例子。

現實的年份大多是一般百科的說法，有些東西什麼時候算「第一次」本來就有爭論，差一兩百年很正常。
CAL 那一半用來調整體的快慢和它們自己的難度；HELD 那一半用來檢查：難度只跟著 CAL 算出來的整體偏差一起平移（看原本填的難度、手藝、是不是想法、疊了幾層），沒有一格是看著自己的年份改的。PRIOR 是第一次跑以前填的難度。
直接執行會印出對照。"""
import math

try:
    from . import tech_rules_candidate as T
except ImportError:
    import tech_rules_candidate as T

W = 'https://en.wikipedia.org/wiki/'
SRC = dict(tl=W + 'Timeline_of_historic_inventions', ke='https://www.eurekalert.org/news-releases/943175', kb='https://pmc.ncbi.nlm.nih.gov/articles/PMC2894932', dk='https://www.wikiwand.com/en/Greek_Dark_Age', su=W + 'Su_Song',
           lo='https://www.hnn.us/article/130968', he='https://henrich.fas.harvard.edu/resource/pdf-69', og='https://fastcompany.com/1835611/why-great-ideas-come-in-pairs', ne='https://go.aps.org/3hzeoNG', da='https://satyori.com/alternative-history/lost-ancient-technology/')
FUTURE = T.FUTURE
GIVEN = T.GIVEN
# 第十八版加的城防和軍事兩條線。難度全部看著自己的年份調過（十顆種子取中位數），所以不放進成績，只在這裡列出來
ADDED = tuple(k for k in T.KEYS if T.NODES[k]['lane'] >= 13 and k not in GIVEN)
LATER = ('chariot', 'oilfire', 'quakem', 'analy')                 # 專門看「只有少數人會」的東西怎麼失傳，不算進成績
CAL = 'copper iron wheelw steel coke ash measure proof element cal zero algebra chance field compute movable sail ship pump bessemer rail plane herb gun chem scope antib telegraph fert radio gene net solar space ac turb nylon stock bike softw llm tile coord pc glass lift steamt dynam longit heredity ev photo ic laser atom genome champa dye chart journal windt cellp sew vtube ironb fiber fry selfd phono film web pubsch relat vitam abac plough stars chain rockt2 ditch ct cotton gmo led deep fridge trans static trig fallow wheelp tract anes jenny jet class alum green spring insul bellows map wmill curvep assem inertia openh distil grammar match moon emag graft polio lathe sun drill news stir metro smartp collar pagoda gold newco plate acid heli plastic quar hsr ironpl gaslt sky spst mirror carbur dynamo leyden tv alchem arch spinw reuse armil robot city blow quakeb saltb yingz weath seedd drip rammed wsat'.split()
HELD = 'bronze canal castiron porcelain brick tally reason test evolve paper print laws energy quantum system wheel compass clock steam concrete engine mill powder inoc lens germ battery electric nuclear computer semi ai batt libr pest wspin lacq pill titan crypto blood bulkh vfarm lever market logar zinc puddle hydro gear can newcrop school punch micro cemen calc sphere ride seism breed road oilwl phone jacq xray compos outr lostw cobalt sewer vacc radar interch soda cloud kiln silk rubber cofus needle gps windm ency steams cell warn aniline cont period mrna wbar cupel dbook exam print3d surg calcm refine info rudder lock horse archb radium bulb optic rocket anat crispr balloon stain type'.split()

PRIOR = 'copper:3 iron:4 wheelw:3 steel:3 coke:5 ash:3 measure:2 proof:2 element:4 cal:1 zero:4 algebra:4 chance:3 field:4 compute:4 movable:4 sail:2 ship:4 pump:3 bessemer:4 rail:2 plane:2 herb:3 gun:4 chem:2 scope:5 antib:3 telegraph:2 fert:4 radio:2 gene:3 net:2 solar:2 space:3 ac:2 turb:3 nylon:2 stock:4 bike:2 softw:2 llm:3 tile:2 coord:4 pc:2 glass:4 lift:2 steamt:2 dynam:2 longit:3 heredity:4 ev:2 photo:4 ic:2 laser:3 atom:3 genome:3 champa:3 dye:2 chart:3 journal:2 windt:3 cellp:2 sew:2 vtube:2 ironb:3 fiber:3 fry:3 selfd:3 phono:2 film:2 web:2 pubsch:3 relat:4 vitam:3 abac:2 plough:3 stars:2 chain:3 rockt2:4 ditch:2 ct:2 cotton:3 gmo:2 led:4 deep:3 fridge:2 trans:3 static:2 trig:3 fallow:4 wheelp:2 tract:2 anes:3 jenny:4 jet:2 class:2 alum:2 green:3 spring:5 insul:3 bellows:2 map:3 wmill:2 curvep:4 assem:2 inertia:3 openh:2 distil:4 grammar:3 match:3 moon:4 emag:2 graft:4 polio:4 lathe:2 sun:4 drill:4 news:3 stir:4 metro:2 smartp:3 collar:4 pagoda:4 gold:2 newco:2 plate:4 acid:4 heli:3 plastic:3 quar:4 hsr:3 ironpl:2 gaslt:2 sky:2 spst:3 mirror:2 carbur:3 dynamo:3 leyden:4 tv:2 alchem:3 arch:3 spinw:4 reuse:4 armil:3 robot:3 city:3 blow:4 quakeb:3 saltb:2 yingz:2 weath:3 seedd:3 drip:3 rammed:2 wsat:2 bronze:3 canal:3 castiron:3 porcelain:4 brick:3 tally:2 reason:2 test:3 evolve:4 paper:4 print:4 laws:3 energy:3 quantum:4 system:3 wheel:3 compass:5 clock:4 steam:2 concrete:2 engine:3 mill:2 powder:4 inoc:5 lens:3 germ:3 battery:3 electric:2 nuclear:3 computer:2 semi:2 ai:4 batt:3 libr:3 pest:3 wspin:4 lacq:4 pill:3 titan:3 crypto:3 blood:3 bulkh:4 vfarm:3 lever:2 market:3 logar:3 zinc:3 puddle:2 hydro:1 gear:3 can:3 newcrop:3 school:3 punch:2 micro:2 cemen:3 calc:3 sphere:3 ride:3 seism:3 breed:3 road:3 oilwl:2 phone:2 jacq:4 xray:2 compos:3 outr:4 lostw:3 cobalt:3 sewer:3 vacc:2 radar:2 interch:3 soda:3 cloud:3 kiln:4 silk:3 rubber:3 cofus:4 needle:2 gps:4 windm:5 ency:2 steams:2 cell:4 warn:3 aniline:2 cont:3 period:4 mrna:3 wbar:4 cupel:4 dbook:4 exam:3 print3d:2 surg:3 calcm:3 refine:2 info:3 rudder:4 lock:4 horse:3 archb:3 radium:2 bulb:2 optic:5 rocket:4 anat:4 crispr:3 balloon:3 stain:2 type:2'      # 第一次跑以前填的難度

def depth(k, memo={}):
    """這一格底下最少疊了幾層。"""
    if k not in memo:
        memo[k] = 1 + max([0] + [min(depth(a) for a in q) for q in T.NODES[k]['need']])
    return memo[k]


# 太平洋的島：名字, 人口, 和別的島常不常來往, 捕魚工具幾種（Kline 和 Boyd 2010 的十個島）
ISLE = [('馬勒庫拉', 1100, 0, 13), ('蒂科皮亞', 1500, 0, 22), ('聖克魯斯', 3600, 0, 24), ('雅浦', 4791, 1, 43), ('勞群島', 7400, 1, 33), ('特羅布里恩', 8000, 1, 19), ('楚克', 9200, 1, 40), ('馬努斯', 13000, 0, 28), ('東加', 17500, 1, 55), ('夏威夷', 275000, 0, 71)]

# 真的失傳過的：名字, 忘掉的年份, 幾年以後又有人會（None 是一直沒有）, 為什麼, 照規則是哪一種, 出處
GONE = [
    ('希臘的線形文字', -1200, 400, '王宮垮了，只有宮裡的書吏會寫', '只有朝廷養得起，國家垮了', 'dk'),
    ('羅馬的火山灰水泥', 450, 1300, '帝國垮了，沒有人再蓋港口', '沒有人要，也就沒有人學', 'lo'),
    ('會算日蝕的齒輪機', -60, 1350, '只有幾個人會做，書沒有留下來', '會的人太少，又沒有書', 'lo'),
    ('水運儀象臺', 1127, None, '打仗時拆走，書還在，照著書裝不回去', '只剩書；太靠手藝，看書學不會', 'su'),
    ('坩堝花紋鋼', 1750, 230, '礦裡剛好有的東西挖完了，作坊也散了', '材料斷了', 'da'),
    ('塔斯馬尼亞的骨針和漁具', -5000, None, '海水漲起來，四千個人和大陸斷了來往', '人太少，沒有鄰居可以學', 'he'),
]


def works(mean, left):
    """一部書平均抄 mean 本（多的很多、少的很少，照幾何分布），每一本留到今天的機會是 left，書名還在的有幾成。"""
    p = 1 / mean
    return 1 - p * (1 - left) / (1 - (1 - p) * (1 - left))


def copies(years, keep=1000):
    """抄本放了 years 年還剩幾成。規則每一步二十年"""
    b = 1.0
    for _ in range(years // 20):
        b = T.rot(b, 20, keep)
    return b


def isle(people, years=3000, seed=1, share=(.1, 60), kinds=75, visit=0):
    """一座島，本來會 kinds 種東西，每一萬人裡有 share 之間幾個人專門做（這個範圍是假設的，所以只看趨勢，不看準不準）。過了 years 年還會幾種。visit：每一代有千分之幾的機會從別的島學回來。"""
    n = 0
    h = seed * 7919 + people
    r = 0
    for k in range(kinds):
        w = people * share[0] / 10000 * (share[1] / share[0]) ** (k / (kinds - 1))
        m = max(1, round(w))
        for _ in range(years // 25):
            h = (h * 1103515245 + 12345) % 2147483648
            u = h // 2147484
            h = (h * 1103515245 + 12345) % 2147483648
            if m:
                x = T.shake(T.pupils(m, max(1, w), 25, 2, 0), 25, min(999, u))
                a = math.floor(x) if x > 0 else 0
                m = a + (1 if x > 0 and (x - a) * 1000 > h // 2147484 else 0)
            elif visit and h // 2147484 < visit:
                m = 2
        n += m > 0
    return n


def rank(a, b):
    """斯皮爾曼等級相關"""
    r = lambda v: [sorted(v).index(x) + sorted(v)[::-1].index(x) * -1 + len(v) for x in v]
    x, y = r(a), r(b)
    mx, my = sum(x) / len(x), sum(y) / len(y)
    return sum((p - mx) * (q - my) for p, q in zip(x, y)) / (sum((p - mx) ** 2 for p in x) * sum((q - my) ** 2 for q in y)) ** .5


def off(sim, real):
    """差幾倍：離 2076 年多遠，兩邊相除"""
    a, b = 2076 - min(sim, 2070), 2076 - min(real, 2070)
    return max(a / b, b / a)


if __name__ == '__main__':
    print('抄本放 650 年剩', round(100 * copies(650)), '%（估計 9%）')
    print('一部書平均 35 本，書名還在', round(100 * works(40614 / 1170, 3648 / 40614)), '%（估計 68%）')
    S = [sum(isle(p, seed=s, visit=60 if c else 0) for s in range(1, 21)) / 20 for _, p, c, _ in ISLE]
    for (n, p, c, t), s in zip(ISLE, S):
        print(n, p, '常來往' if c else '少來往', '真的', t, '算出來', round(s, 1))
    print('等級相關', round(rank(S, [v[3] for v in ISLE]), 2), '只看人口', round(rank([v[1] for v in ISLE], [v[3] for v in ISLE]), 2))

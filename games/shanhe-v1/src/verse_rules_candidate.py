"""詩歌和詞語：每一種靠口音的什麼地方撐著，過了多久會聽不懂、讀不懂、不押韻。
只用標準庫，不讀時鐘、不用亂數、不寫入世界。比例一律用千分比。
一句話：耳朵靠聲音，眼睛靠寫法；記意思的字扛得住口音變，記聲音的字扛不住。"""
import math
try:
    from src import script_rules_candidate as SR
except ImportError:
    import script_rules_candidate as SR

P = dict(                 # 設計值，沒有校準
    CLEAR=200,            # 音差在千分之幾以內，一聽（一看）就懂
    BLUR=340,             # 到這裡還猜得出來。和借音、黏詞同一個數
    HALF=500,             # 猜得出來算懂幾成；記意思的字，嘴上不說了但字還認得，也算這麼多
    BRUSH=500,            # 說別種話、用同一套記意思的字：一個字一個字認，算懂幾成
    PACE=1700,            # 變化速度是這個數的地方，半衰期才照下面的年數
    WHOLE=900,            # 講究留下幾成以上算完整
    TORN=400,             # 幾成以上算殘缺
    KEPT=dict(base=4000, daily=3000, plain=1500, echo=800, book=800),   # 嘴上不說以後，字還有幾年認得。常用的字多半留在別的詞裡
    LEARN=30,             # 換了文字以後，會讀舊字的人每過幾年剩一半
    ALLOW=100,            # 平仄可以錯幾成
)
# 詞的種類：代號: (名稱, 換掉一半要幾年, 例子)
WORDS = dict(
    base=('代詞和數目', 10000, '我、有、不、一'),
    daily=('天天說的', 3500, '日、水、手、火'),
    plain=('不常說的', 1800, '林、鹿、絲、橋'),
    echo=('學聲音的', 1000, '風聲、水聲、鈴聲'),
    book=('書上的雅詞', 750, '于、舟、寒、故'),
)
# 詩的種類：代號: (名稱, 靠什麼撐著)
VERSE = dict(
    rhyme=('押韻', '每行最後一個音像不像'),
    tone=('平仄', '每個字是平還是仄'),
    pun=('諧音', '兩個詞同音，一個字面、一個心事'),
    head=('頭韻', '開頭的音一樣'),
    beat=('數音節', '每行有幾個音節'),
    pair=('對句', '兩句的意思對著走，不靠聲音'),
    echo=('像聲音的詞', '念起來像那個聲音'),
)
LEVELS = ((800, '懂'), (500, '懂大意'), (200, '只認得幾個詞'), (0, '不懂'))
GLIDE = set('iuyɪʊʏɨɯ')


def level(v):
    return next(i for i, (a, _) in enumerate(LEVELS) if v >= a)


# ---------- 聲音的零件 ----------
def tail(gs):
    """韻：最後一個音節的主要元音和後面的音。介音不算。"""
    b = len(gs)
    while b and not SR.is_v(gs[b - 1]):
        b -= 1
    a = b
    while a and SR.is_v(gs[a - 1]):
        a -= 1
    while b - a > 1 and gs[a][0] in GLIDE:
        a += 1
    return tuple(g.replace('ː', '').replace('ʷ', '') for g in gs[a:]) if b else ()


def onset(gs):
    """開頭的輔音。開頭就是元音的，沒有頭韻可押。"""
    return gs[0][0] if gs and not SR.is_v(gs[0]) else ''


def beats(gs):
    """幾個音節：連在一起的元音算一個。"""
    return sum(1 for i, g in enumerate(gs) if SR.is_v(g) and not (i and SR.is_v(gs[i - 1])))


# ---------- 詞換不換 ----------
def odds(kind, years, pace):
    """這段時間裡，這種詞在一個地方被換掉的機會（千分比）。人多的地方換得快，有上限，用同一把尺 pace()。"""
    return round(1000 * (1 - math.exp(-math.log(2) * years / WORDS[kind][1] * pace / P['PACE'])))


# ---------- 聽和讀 ----------
def near(a, b):
    d = SR.dist(a, b)
    return 1000 if d <= P['CLEAR'] else P['HALF'] if d <= P['BLUR'] else 0


def hear(old, new, said):
    """耳朵：當年那樣念，今天的人聽不聽得出是哪個詞。said：這個詞今天還說不說。"""
    return near(old, new) if said else 0


def read(unit, old, new, said, drift=False, lost=0, kind='daily'):
    """眼睛：當年寫下的那幾筆，今天會讀的人看不看得懂。old、new 是 (詞, 音段)，new 照今天的拼法。
    記意思的字不看聲音。嘴上不說的詞，字還認得一陣子（lost 年，看種類）；意思變了的（drift）會看錯，算不懂。
    記聲音的字，拼得出音，但那個詞不說了就不知道是什麼。"""
    if unit == 'word':
        return 1000 if said else 0 if drift or lost > P['KEPT'][kind] else P['HALF']
    return near(SR.project(unit, *old), SR.project(unit, *new)) if said else 0


def across(unit):
    """不會說那種話，但用同一套字的人，看得懂幾成。"""
    return P['BRUSH'] if unit == 'word' else 0


def old_readers(years):
    """換了文字以後過了幾年，還有幾成讀書人看得懂舊字。"""
    return 0 if years >= P['LEARN'] * 10 else round(1000 * .5 ** (years / P['LEARN']))


def mean(v):
    return sum(v) // len(v) if v else 0


# ---------- 詩的講究還在不在。用今天的口音念 ----------
def craft(kind, now, plan):
    """回傳講究還剩幾成（千分比）。now：{詞的位置: 音段}；plan 是寫詩的時候定下的：
    rhyme、pun、head：[[位置, …], …] 每組要一樣；beat：[([位置, …], 幾個音節), …]；
    tone：[(位置, 平不平)]，now 改放今天是不是平聲；pair、echo：now 放 0 到 1000 的分數。"""
    if kind in ('rhyme', 'head', 'pun'):
        f = dict(rhyme=tail, head=onset, pun=tuple)[kind]
        ok = al = 0
        for g in plan:
            k = [f(now[i]) if now.get(i) else () for i in g]
            for i in range(len(k)):
                for j in range(i):
                    al += 1
                    ok += bool(k[i]) and k[i] == k[j]
        return ok * 1000 // al if al else 0
    if kind == 'beat':
        return sum(sum(beats(now[i]) for i in g) == n for g, n in plan) * 1000 // len(plan)
    if kind == 'tone':
        bad = sum(now[i] != flat for i, flat in plan) * 1000 // len(plan)
        return max(0, 1000 - bad * 1000 // (P['ALLOW'] * 4))
    return mean([min(now[i], now[j]) for i, j in plan]) if kind == 'pair' else mean([now[i] for i in plan])


def state(v):
    """0 完整、1 殘缺、2 沒了"""
    return 0 if v >= P['WHOLE'] else 1 if v >= P['TORN'] else 2


def verdict(ear, eye):
    """0 聽讀都懂、1 聽不懂但讀得懂、2 聽得懂但讀不懂、3 都不懂。懂大意以上就算懂。"""
    a, b = ear >= LEVELS[1][0], eye >= LEVELS[1][0]
    return 0 if a and b else 1 if b else 2 if a else 3

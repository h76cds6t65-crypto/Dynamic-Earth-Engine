"""規則台：把每一套規則裡的數字收在同一個地方，可以改、可以檢查、可以存成一份檔案帶走。

只用標準庫，不讀時鐘、不用亂數、不寫入世界。這裡只管「哪些數字能改、改成多少」，算式還在各自的 *_rules_candidate.py 和產生器裡。
一個數字的代號是「哪一套.名字」，像 script.GROW；表格裡的再加一層，像 lor.MEAN.dim、econ.LOADS.3。
兩種來源：規則模組自己的 P 和幾張表（預設值就寫在那裡），和原本散在產生器裡、現在搬到 GEN 的數字。
檔案格式 rules-dials-v1：{"format":"rules-dials-v1","name":"…","set":{"script.GROW":1300,…}}。只寫改過的；全部是整數。
天災和科技本來就有自己的一組千分比（haz.*、tech.*），代號一樣收在這裡，跑的時候交給各自的機制。
"""
import json
import os

FORMAT = 'rules-dials-v1'
GROUPS = (
    ('tongue', '口語', '說法怎麼冒出來、傳多遠、多久變成另一種話'),
    ('shift', '改口', '征服、搬家、學校讓一個地方改說別的話'),
    ('script', '文字', '拼寫落後口語多少、什麼時候造新字、幾個人會讀'),
    ('swap', '換文字', '戰爭、買賣、信仰和學校讓一個地方換一套字'),
    ('ledger', '帳與數字', '往來多到什麼程度，才要刻痕、記貨、寫名字'),
    ('trade', '往來', '路好不好走、貨走多遠'),
    ('econ', '經濟與錢', '什麼當錢、挖多少、好路口長多大'),
    ('league', '聯盟', '什麼時候結盟、打仗、散夥、定同一種錢和字'),
    ('lore', '傳說', '一件事多久講成傳說，講法怎麼變'),
    ('faith', '信仰與名字', '誰信什麼、廟開多遠、地名和人名怎麼換'),
    ('culture', '文化', '幾成像才算同一個文化'),
    ('image', '圖像', '圖案為什麼變、多久變一次'),
    ('mark', '部落與徽記', '部落多大、兩群人何時分家合併、圖案撞在一起怎麼辦'),
    ('verse', '詩與詞', '哪種詞換得快、聽不聽得懂古詩'),
    ('haz', '天災', '多常、多大、死多少、國家撐不撐得住'),
    ('tech', '科技', '多久想得出來、傳不傳得下去、會不會忘'),
)
# 原本寫死在產生器裡的數字。代號: (整數, 除以多少)
GEN = {
    'cul.MU': (1300, 1000), 'cul.SND': (7, 1), 'cul.LX': (11, 1), 'cul.LOST': (9, 1), 'cul.CONTACT': (1000, 1000), 'cul.BORDER': (720, 1000), 'cul.KIN': (300, 1000), 'cul.TH': (420, 1000), 'cul.THH': (600, 1000),
    'cul.HAN': (1000, 1000), 'cul.POPX': (1000, 1000), 'cul.RCH.0': (630, 1000), 'cul.RCH.1': (690, 1000), 'cul.RCH.2': (740, 1000), 'cul.RCH.3': (850, 1000), 'cul.RCH.4': (930, 1000), 'cul.RCH.5': (970, 1000),
    'cul.WAR': (12, 1), 'cul.WARYEARS': (120, 1), 'cul.LAND': (7, 1), 'cul.DENSE': (3, 1), 'cul.FLEE': (90, 1), 'cul.LEAGUE': (12, 1), 'cul.SCHOOL': (30, 1), 'cul.REVIVE': (120, 1),
    'flow.SCALE': (300, 1000), 'flow.GAP': (1500, 1000), 'flow.ROAD': (720, 1000), 'flow.CART': (700, 1000), 'flow.RAIL': (120, 1000), 'flow.SEA': (320, 1000),
    'flow.FAR.0': (190, 1), 'flow.FAR.1': (300, 1), 'flow.FAR.2': (420, 1), 'flow.FAR.3': (620, 1), 'flow.FAR.4': (1400, 1),
    'led.STEP': (140, 1), 'led.COPY': (200, 1), 'led.FADE': (150, 1), 'led.NAMES': (120, 1), 'led.LEARN': (260, 1), 'led.IDEA': (420, 1), 'led.RULE': (160, 1), 'led.FAITH': (420, 1),
    'eco.YIELD.金': (16000, 1), 'eco.YIELD.銀': (170000, 1), 'eco.YIELD.銅': (3200000, 1), 'eco.YIELD.錫': (420000, 1), 'eco.YIELD.鐵': (9000000, 1), 'eco.YIELD.鋁': (300000, 1),
    'eco.WEAR.金': (50, 1), 'eco.WEAR.銀': (110, 1), 'eco.WEAR.銅': (240, 1), 'eco.WEAR.錫': (300, 1), 'eco.WEAR.鐵': (430, 1), 'eco.WEAR.鋁': (300, 1),
    'eco.PACT': (240, 1), 'eco.TWO': (420, 1), 'eco.TOLL': (250, 1000), 'eco.SAME': (100, 1000),
    'lor.SLOW': (1000, 1000), 'lor.MEAN.dim': (70, 1), 'lor.MEAN.who': (300, 1), 'lor.MEAN.grow': (300, 1), 'lor.MEAN.most': (900, 1), 'lor.MEAN.alone': (500, 1), 'lor.MEAN.worn': (60, 1), 'lor.MEAN.heard': (250, 1), 'lor.MEAN.fit': (320, 1),
    'lor.MEAN.awe': (350, 1), 'lor.MEAN.beast': (1500, 1), 'lor.MEAN.root': (500, 1), 'lor.MEAN.pray': (1100, 1), 'lor.MEAN.time': (3000, 1), 'lor.MEAN.join': (2600, 1), 'lor.MEAN.learn': (260, 1), 'lor.MEAN.text': (450, 1), 'lor.MEAN.bring': (150, 1),
    'lor.WRITE': (1000, 1000), 'lor.DIG': (70, 1), 'lor.FORGET': (900, 1), 'lor.OPEN': (0, 1), 'lor.LAMP': (270, 1), 'lor.OATH': (600, 1), 'lor.NONE': (900, 1), 'lor.OATHGO': (1000, 1000), 'lor.SHROAD': (22, 1), 'lor.SHSEA': (18, 1), 'lor.SHNEAR': (3, 1), 'lor.NAME': (1000, 1000),
    'img.TOOL': (40, 1), 'img.EDGE': (480, 1), 'img.PUN': (300, 1), 'img.TALE': (330, 1), 'img.MYTH': (560, 1), 'img.COPY': (26, 1), 'img.LOCAL': (620, 1), 'img.BOOK': (420, 1), 'img.FAITH': (430, 1), 'img.NEW': (70, 1),
    'mrk.SIZE': (4100, 1000), 'mrk.CLASH': (900, 1), 'mrk.RECORD': (140, 1), 'mrk.ODD': (220, 1), 'mrk.FAT': (200, 1), 'mrk.JOIN': (2600, 1), 'mrk.JOINB': (900, 1),
    'ver.SPREAD': (1250, 1000),
}
# 規則模組裡可以改的表。P 一定可以；其他只開放列在這裡的
TABLES = {'econ': ('LOADS', 'ARMS', 'GOODS', 'METALS'), 'lore': ('WEIGHT', 'BIGNESS'), 'verse': ('WORDS',), 'tech_': ('LIT', 'COPY', 'WROTE', 'READ', 'GO')}
CFG = {}


def check(cfg, spec=None):
    """檢查一份檔案。回傳 (可以用的 set, 問題的清單)。spec 是 {代號: (預設, 低, 高)}，沒有給就只檢查格式。"""
    bad = []
    if not isinstance(cfg, dict) or cfg.get('format') != FORMAT:
        return {}, ['不是這一種檔案']
    o = {}
    s = cfg.get('set')
    if not isinstance(s, dict):
        return {}, ['沒有 set']
    for k in s:
        x = s[k]
        if isinstance(x, bool) or not isinstance(x, int):
            bad.append(k + ' 不是整數')
        elif spec is not None and k not in spec:
            bad.append('沒有這個數字：' + k)
        elif spec is not None and not spec[k][1] <= x <= spec[k][2]:
            bad.append(k + ' 要在 ' + str(spec[k][1]) + ' 到 ' + str(spec[k][2]) + ' 之間')
        else:
            o[k] = x
    return o, bad


def load(path=None):
    """讀一份檔案當作這一次的設定。沒有就是全部照預設。"""
    global CFG
    path = path or os.environ.get('RULES', '')
    CFG = {}
    if path:
        s, bad = check(json.load(open(path)))
        if bad:
            raise ValueError('；'.join(bad))
        CFG = s
    return CFG


def v(key):
    """產生器裡的一個數字。"""
    a, d = GEN[key]
    a = CFG.get(key, a)
    return a if d == 1 else a / d


def table(key):
    """產生器裡的一張表：{最後一層: 數字}。"""
    return {k[len(key) + 1:]: v(k) for k in GEN if k.startswith(key + '.')}


def put(t, path, x):
    """把表裡的一格換掉；元組不能改，換一個新的。"""
    k = path[0]
    if isinstance(t, (tuple, list)):
        i = int(k)
        return tuple([(put(a, path[1:], x) if len(path) > 1 else x) if j == i else a for j, a in enumerate(t)])
    if k not in t:
        k = int(k)
    t[k] = put(t[k], path[1:], x) if len(path) > 1 else x
    return t


def get(t, path):
    for k in path:
        t = t[int(k)] if isinstance(t, (tuple, list)) else t[k] if k in t else t[int(k)]
    return t


def use(name, mod):
    """把改過的數字放進一個規則模組。沒有改就什麼都不動。"""
    for k in sorted(CFG):
        p = k.split('.')
        if p[0] != name:
            continue
        if p[1] in TABLES.get(name, ()):
            setattr(mod, p[1], put(getattr(mod, p[1]), p[2:], CFG[k]))
        else:
            put(mod.P, p[1:], CFG[k])
    return mod


def part(name):
    """天災和科技自己的那一組千分比：{名字: 數字}"""
    return {k[len(name) + 1:]: CFG[k] for k in CFG if k.startswith(name + '.')}


load()

"""文字與口音的共用規則（候選模組，不寫入世界）。

三層各自變：口音、記錄、字形。表意和表音走同一套函式，差別只有文字包的 unit：
一個符號記什麼。自創文字也是一個文字包，只放資料，不能放規則。

全部用整數運算，比例一律是千分比。page/rules.js 是同一套規則，兩邊輸出必須逐字相同。
標「設計值」的常數沒有經過校準。
"""
import hashlib
import json
import re

FORMAT = 'script-pack-v1'
UNITS = ('word', 'syllable', 'abugida', 'consonant', 'phone', 'feature')
DIRS = ('ltr', 'rtl', 'ttb')
P = dict(                 # 設計值
    LAG=150,              # 沒有印刷時，拼寫平均比口語慢幾年
    REFORM=350,           # 落差到千分之幾，學校普及的地方會改拼寫
    SCHOOL=300,           # 學校普及到千分之幾才推得動
    LOAN=340,             # 讀音差在千分之幾以內，才會拿別的字來借音
    COMPOUND=3,           # 第幾種工具以後，借字改成加意符造新字
    REBUS=250,            # 記詞的字被不同語系用滿幾年後，改拿來記音
    AMBIG=100,            # 只寫輔音會讓千分之幾的詞同形，借去的人就會補元音
    PRESS=170,            # 新造的字在頭幾年內磨掉多餘的筆畫
    KEEP=4,               # 任兩個符號至少要差幾格（16 × 16）
    LOSS=30,              # 會讀的人低於千分之幾，遇到大亂就失傳
    WORDS=2000,           # 記詞的文字，日常要會幾個字
    CROWD=10000,          # 幾個人講、又互相往來的話，變化速度算一倍
    GROW=1223,            # 人數每多一倍，新說法出現得快多少（千分比）。2 的 0.29 次方，取自玻里尼西亞語言的研究
    TOP=2830,             # 速度的上限（千分比）。約 36 萬人就到頂，研究也只量到這麼多人
    LOW=320,              # 速度的下限（千分比）。約 200 人，也是研究量到的最小族群
    FADE=920,             # 人數每多一倍，丟掉舊詞變成多少（千分比）。2 的 −0.12 次方，同一份研究
)

# ---------- 音 ----------
VOW = 'aiueoɑɐæəɛɪɨɯɔɒœøɤɵʊʌʏyɿʅãõĩũẽ'
MOD = 'ʰʷˤːˑ˞'
AFF = ('tɕ', 'dʑ', 'ts', 'dz', 'tʃ', 'dʒ', 'ʈʂ', 'ɖʐ', 'tʂ', 'dʐ')
SKIP = '˥˦˧˨˩*?.- '


# 音變只有這九類。每種語言填自己的規則和資料，套用方法相同
KINDS = ('弱化', '強化', '脫落', '增音', '合併', '顎化', '清濁', '元音移動', '聲調')


def spread(reach, road, same_realm, same_speech):
    """一條音變過得了這條邊界的機會，千分比。每條邊界只抽一次，擋住就一直擋著，所以會留下同言線。
    只看來往，不看文字，也不看官府命令。"""
    return (reach + 100) * (600 + road * 4 // 10) // 1000 * (1000 if same_realm else 860) // 1000 * (1000 if same_speech else 550) // 1000


def _scale(n, per):
    """從 CROWD 人開始，每多一倍乘上 per（千分比），中間直線內插。全用整數。"""
    b, r = P['CROWD'], 1000
    n = max(1, n)
    while n >= 2 * b:
        r = r * per // 1000
        n //= 2
    while n < b:
        n *= 2
        r = r * 1000 // per
    return r + r * (per - 1000) * (n - b) // (b * 1000)


def crowd(people):
    """互相聽得到、講同一種話的有多少人。people 是 [(人數, 往來程度千分比)]。只算真的有來往的，不是全部會講的人。"""
    return sum(n * w // 1000 for n, w in people)


def pace(n):
    """新說法出現得多快，千分比。人越多越快，到 TOP 就不再加快：一代孩子學得進去的新東西有限。"""
    return max(P['LOW'], min(P['TOP'], _scale(n, P['GROW'])))


def fade(n):
    """舊詞丟得多快，千分比。人越少丟得越快，丟了就跟鄰居借。範圍和 pace 用同樣的人數。"""
    return max(620, min(1610, _scale(n, P['FADE'])))


def speak(form, laws):
    """依序套用音變。laws 是 [(正規式, 取代, 是否每處都換)]，取代裡用 $1。"""
    for a, b, every in laws:
        v = re.sub(a, re.sub(r'\$(\d)', r'\\\1', b), form, count=0 if every else 1)
        form = v if v else form
    return form


def segs(s):
    """切成音段。聲調和構擬記號不算。y 在元音前後都當半元音，除非前面是輔音。"""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c in SKIP or '\u4e00' <= c <= '\u9fff':
            i += 1
            continue
        if ('\u0300' <= c <= '\u036f' or c in MOD) and out:
            out[-1] += c
            i += 1
            continue
        if s[i:i + 2] in AFF:
            out.append(s[i:i + 2])
            i += 2
            continue
        out.append(c)
        i += 1
    return out


def is_v(g):
    return g[0] in VOW and g[0] != 'y' or '\u0329' in g


def project(unit, lex, gs):
    """這種文字看得見的部分。記詞的只看得見是哪個詞。"""
    if unit == 'word':
        return [lex]
    if unit == 'consonant':
        return [g for g in gs if not is_v(g)]
    if unit == 'syllable':
        out, c = [], ''
        for g in gs:
            if is_v(g):
                out.append(c + g)
                c = ''
            else:
                if c:
                    out.append(c)
                c = g
        return out + ([c] if c else [])
    return list(gs)


def dist(a, b):
    """兩串符號差多少，千分比。"""
    if a == b:
        return 0
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1):
            q.append(min(p[j] + 1, q[j - 1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1] * 1000 // max(len(a), len(b), 1)


def gap(unit, old, new):
    """落差：照字該唸的，和現在嘴上說的，差多少。old、new 是 [(詞, 音段)]。
    記詞的文字只在換詞時有落差，記音的文字只在看得見的音變了才有。"""
    if not new:
        return 0
    return sum(dist(project(unit, *a), project(unit, *b)) for a, b in zip(old, new)) // len(new)


def ref_year(year, adopt, press=None, reforms=()):
    """現在的寫法是照哪一年的口語定的。印刷以前慢慢跟，印刷以後停住，改拼寫時一次追上。"""
    drift = (year if press is None or year < press else press) - P['LAG']
    return min(year, max([adopt, drift] + [r for r in reforms if r <= year]))


def readable(unit_a, unit_b, text, home):
    """甲地照自己的寫法寫，乙地看得懂多少。兩地要用同一套符號，而且記的東西一樣。"""
    return 1000 - gap(unit_a, text, home) if unit_a == unit_b else 0


def echo(pairs):
    """記詞的字裡，表音零件還像不像整個字的音。pairs 是 [(零件的音段, 整字的音段)]。"""
    return sum(1000 - dist(a, b) for a, b in pairs) // len(pairs) if pairs else 0


def ambiguity(unit, words):
    """有多少詞會寫成同一個樣子。"""
    a = {'|'.join(g) for _, g in words}
    b = {'|'.join(project(unit, l, g)) for l, g in words}
    return (len(a) - len(b)) * 1000 // len(a) if a and unit != 'word' else 0


# ---------- 缺了就借最近的，會混就加記號 ----------
CF = dict(p=(0, 0, 0), b=(0, 1, 0), m=(0, 1, 2), w=(0, 1, 4), f=(0, 0, 1), v=(0, 1, 1), t=(1, 0, 0), d=(1, 1, 0), n=(1, 1, 2),
          s=(1, 0, 1), z=(1, 1, 1), l=(1, 1, 3), r=(1, 1, 3), y=(2, 1, 4), k=(3, 0, 0), g=(3, 1, 0), ŋ=(3, 1, 2), x=(3, 0, 1), h=(4, 0, 1))
VF = dict(i=(0, 0), e=(1, 0), a=(2, 1), o=(1, 2), u=(0, 2))


def near(a, b):
    """兩個音段差多少；輔音和元音不能互借。"""
    if a == b:
        return 0
    x, y = CF.get(a[0]), CF.get(b[0])
    if x and y:
        return 2 * abs(x[0] - y[0]) + (0 if x[2] == y[2] else 4) + abs(x[1] - y[1]) + 1
    x, y = VF.get(a[0]), VF.get(b[0])
    if x and y:
        return 2 * abs(x[0] - y[0]) + 2 * abs(x[1] - y[1]) + 1
    return 99


def _borrow(want, have, need):
    """在 have 裡找最近的符號。同一個符號被好幾個音借去時，依序加第 1、2、3 號記號。"""
    if want in have:
        return want, 0
    if not have:
        return '', 0
    pick = lambda w: min(have, key=lambda k: (near(w, k), k))
    k = pick(want)
    if near(want, k) > 90:
        return '', 0
    rivals = [w for w in need if w not in have and near(w, pick(w)) <= 90 and pick(w) == k]
    clash = k in need or len(rivals) > 1
    return k, (rivals.index(want) + 1 if want in rivals else 1) if clash else 0


def encode(pack, words, need=(), stage=5):
    """把一串詞寫成符號。words 是 [(詞, 音段, 類)]，need 是這個語言分得出來的音。
    回傳 [[符號, 記號, 元音記號, 意符, 小寫]]；符號空字串是真的寫不出來。"""
    u, S = pack['unit'], pack['signs']
    need = sorted(set(need) | {g for w in words for g in w[1]}) if u != 'word' else []
    out = []
    if u == 'word':
        for lex, gs, cls in words:
            if lex in S:
                out.append([lex, 0, '', '', 0])
                continue
            rd = pack.get('reads', {})
            c = sorted((dist(segs(rd[k]), list(gs)), k) for k in S if k in rd) if gs else []
            c = [k for k in c if k[1] != cls]
            snd = c[0][1] if c and (c[0][0] <= P['LOAN'] or stage >= P['COMPOUND'] or cls not in S) else ''
            sem = cls if cls in S else ''
            if stage < P['COMPOUND'] and snd:
                out.append([snd, 0, '', '', 0])
            elif snd and sem:
                out.append([snd, 0, '', sem, 0])
            elif snd or sem:
                out.append([snd or sem, 1, '', '', 0])
            else:
                out.append(['', 0, '', '', 0])
        return out
    C = sorted(k for k in S if k[0] not in '+@' and k != '0' and len(segs(k)) == 1 and not is_v(k))
    V = sorted(k for k in S if k[0] not in '+@' and len(segs(k)) == 1 and is_v(k))
    for _, gs, _c in words:
        gs = list(gs)
        if u == 'phone':
            for g in gs:
                k, m = _borrow(g, V if is_v(g) else C, need)
                out.append([k, m, '', '', 0])
        elif u == 'consonant':
            if gs and is_v(gs[0]) and '0' in S:
                out.append(['0', 0, '', '', 0])
            for g in gs:
                if not is_v(g):
                    k, m = _borrow(g, C, need)
                    out.append([k, m, '', '', 0])
        elif u == 'feature':
            for g in gs:
                if is_v(g):
                    k, m = _borrow(g, V, need)
                    out.append([k, m, '', '', 0])
                else:
                    out.append([g if g in S else _part(g), 0, '', '', 0])
        else:
            i = 0
            while i < len(gs):
                c = '' if is_v(gs[i]) else gs[i]
                j = i + (1 if c else 0)
                v = gs[j] if j < len(gs) and is_v(gs[j]) else ''
                i = j + (1 if v else 0)
                if u == 'abugida':
                    if c:
                        k, m = _borrow(c, C, need)
                    else:
                        k, m = ('0', 0) if '0' in S else _borrow(v, V, need)
                    vm = '' if not v or (v == pack.get('inherent', 'a') and c) else v
                    if vm and not c and '0' not in S:
                        vm = ''
                    out.append([k, m, vm if v else '-', '', 0])
                else:
                    y = c + v
                    if v and y in S:
                        out.append([y, 0, '', '', 0])
                        continue
                    A = sorted(k for k in S if k[0] not in '+@0')
                    def far(k):
                        z = segs(k)
                        kc = z[0] if not is_v(z[0]) else ''
                        kv = z[-1] if is_v(z[-1]) else ''
                        a = 0 if kc == c else near(c, kc) if c and kc else 9
                        b = 0 if kv == v or not v else near(v, kv) if kv else 9
                        return a * 3 + b
                    k = min(A, key=lambda k: (far(k), k)) if A else ''
                    out.append([k, 0 if not v else 1, '', '', 0 if v else 1])
    return out


def _part(g):
    """拆成部位和發音方法的文字：什麼音都拼得出來，不用借。"""
    f = CF.get(g[0])
    if not f:
        return ''
    base = '@' + ('p', 't', 's', 'k', 'h')[f[0]]
    if f[0] == 1 and f[2] == 1:
        base = '@s'
    return base + {0: '', 1: '', 2: '+n', 3: '+l', 4: '+w'}[f[2]] + ('+b' if f[1] and f[2] < 2 else '')


# ---------- 借給別的語言 ----------
def adopt_unit(unit, related, years, words=()):
    """別的語言借去以後，一個符號記什麼會不會變。"""
    if unit == 'word' and not related and years >= P['REBUS']:
        return 'syllable'
    if unit == 'consonant' and not related and ambiguity('consonant', words) > P['AMBIG']:
        return 'phone'
    return unit


# ---------- 要學幾個符號、會不會失傳、失傳後讀得出什麼 ----------
def signs_needed(unit, c, v):
    return dict(word=P['WORDS'], syllable=c * v + v, abugida=c + v, consonant=c, phone=c + v, feature=5 + 4 + v)[unit]


def learn_months(n):
    """設計值：符號每多一倍，多學五個月。"""
    k = 0
    while n > 8:
        n = (n + 1) // 2
        k += 1
    return 6 + 5 * k


def literacy(now, unit, c, v, school, years):
    """會讀的人，千分比。上限看學校普及多少、要學多久；一代人（30 年）追上一半。"""
    m = learn_months(signs_needed(unit, c, v))
    cap = school * 36 // (24 + m)
    cap = min(980, cap)
    while years >= 30:
        now += (cap - now) // 2
        years -= 30
    return now + (cap - now) * years // 60


def decipher(unit, descendant, bilingual, kin):
    """失傳後挖出來，讀得出什麼。descendant：後代話還有人說；bilingual：有對照文；kin：同一套字還有別人在用。"""
    sound = unit != 'word' and (kin or bilingual) or unit == 'word' and kin and descendant
    sense = bilingual or unit == 'word' and kin or bool(sound) and descendant
    return dict(sound=bool(sound), sense=bool(sense))


# ---------- 字形 ----------
def cells(st):
    s = set()
    for a in st:
        for i in range(0, len(a) - 2, 2):
            x, y, X, Y = a[i:i + 4]
            n = max(abs(X - x), abs(Y - y)) // 4 + 1
            for k in range(n + 1):
                s.add((min(99, max(0, x + (X - x) * k // n)) * 16 // 100) + 16 * (min(99, max(0, y + (Y - y) * k // n)) * 16 // 100))
    return s


def apart(a, b):
    return len(cells(a) ^ cells(b))


def length(p):
    return sum(max(abs(p[i + 2] - p[i]), abs(p[i + 3] - p[i + 1])) + min(abs(p[i + 2] - p[i]), abs(p[i + 3] - p[i + 1])) // 2 for i in range(0, len(p) - 2, 2))


def complexity(st):
    return sum(length(p) // 10 + 2 + len(p) // 2 for p in st)


def thin(p, e):
    """拿掉不影響形狀的轉折；全用整數比較。"""
    q = [(p[i], p[i + 1]) for i in range(0, len(p), 2)]
    def go(q):
        if len(q) < 3:
            return q
        (ax, ay), (bx, by) = q[0], q[-1]
        L = (bx - ax) ** 2 + (by - ay) ** 2
        best, k = -1, 0
        for i in range(1, len(q) - 1):
            c = (bx - ax) * (ay - q[i][1]) - (ax - q[i][0]) * (by - ay)
            d = c * c if L else (q[i][0] - ax) ** 2 + (q[i][1] - ay) ** 2
            if d > best:
                best, k = d, i
        if best > e * e * (L or 1):
            return go(q[:k + 1])[:-1] + go(q[k:])
        return [q[0], q[-1]]
    return [v for a in go(q) for v in a]


def compress(signs, years):
    """新造的字在早期磨掉多餘的彎折和短筆，直到再磨就會和別的字混。之後不再變簡單。"""
    a = min(P['PRESS'], max(0, years))
    ks = sorted(signs)
    S = {k: [list(p) for p in signs[k]] for k in ks}
    if not a:
        return S
    m0 = min([apart(S[x], S[y]) for i, x in enumerate(ks) for y in ks[i + 1:]] or [P['KEEP']])
    keep = min(P['KEEP'], m0)
    ok = lambda k, st: st and all(apart(st, S[j]) >= keep for j in ks if j != k)
    for k in ks:
        t = [thin(p, a * 5 // P['PRESS']) for p in S[k]]
        if ok(k, t):
            S[k] = t
        for p in sorted(S[k], key=lambda p: (length(p), p)):
            if length(p) < a * 14 // P['PRESS'] and len(S[k]) > 1:
                t = [q for q in S[k] if q is not p]
                if ok(k, t):
                    S[k] = t
    return S


# ---------- 一步 ----------
def step(state, inp):
    """一個地方、一套文字，過一段時間。輸入由引擎提供，回傳新狀態和事件；不碰口音。
    state: year, unit, adopt, press, reforms, lit, lost
    inp: dt, gap, press(bool), school(千分比), order('' | 'shape' | 'spelling'), shock(bool), teach(bool), c, v"""
    s = dict(state, reforms=list(state['reforms']))
    y = s['year'] = state['year'] + inp['dt']
    ev = []
    log = lambda rule, what, cause: ev.append(dict(rule=rule, year=y, what=what, cause=cause))
    if s['lost']:
        if inp['teach']:
            s['lost'], s['adopt'], s['lit'] = False, y, P['LOSS']
            log('L10', '重新學回來', '有留下的字書')
        return s, ev
    if inp['press'] and s['press'] is None:
        s['press'] = y
        log('L3', '寫法停住', '開始印刷')
    if inp['order'] == 'shape':
        log('L9', '統一字形', '官府命令')
    if inp['order'] == 'spelling' or s['press'] is not None and inp['gap'] >= P['REFORM'] and inp['school'] >= P['SCHOOL']:
        s['reforms'].append(y)
        log('L9', '寫法追上口語', '官府命令' if inp['order'] == 'spelling' else '落差太大，學校推得動')
    s['lit'] = literacy(s['lit'], s['unit'], inp['c'], inp['v'], inp['school'], inp['dt'])
    if inp['shock'] and s['lit'] < P['LOSS']:
        s['lost'], s['lit'] = True, 0
        log('L10', '失傳', '會讀的人太少，又遇上大亂')
    return s, ev


# ---------- 文字包 ----------
KEYS = {'format', 'id', 'version', 'name', 'author', 'license', 'origin', 'unit', 'dir', 'layout', 'inherent', 'signs', 'reads', 'born', 'note', 'depends'}
LAYOUTS = ('plain', 'round', 'bar', 'join', 'spine', 'block')


def _text(v, n):
    return isinstance(v, str) and 0 < len(v) <= n


def _optional(p, e):
    """選填欄位的格式。空著不填可以，填錯不行。"""
    if 'layout' in p and p['layout'] not in LAYOUTS:
        e.append('layout 要是 ' + '、'.join(LAYOUTS) + ' 其中一個')
    if 'inherent' in p and p['inherent'] not in ('a', 'e', 'i', 'o', 'u'):
        e.append('inherent 要是 a、e、i、o、u 其中一個')
    b = p.get('born', 0)
    if isinstance(b, bool) or not isinstance(b, int) or not -100000 <= b <= 100000:
        e.append('born 要是整數年份')
    if 'note' in p and not _text(p['note'], 200):
        e.append('note 要是 1 到 200 個字')
    v = p.get('reads', {})
    if not isinstance(v, dict) or any(not _text(k, 8) or not _text(x, 24) for k, x in v.items()):
        e.append('reads 要是「符號：讀音」，讀音 24 字以內')
    v = p.get('depends', [])
    if not isinstance(v, list) or len(v) > 32 or any(not isinstance(x, str) or not re.fullmatch(r'[a-z0-9_-]{2,32}\.[a-z0-9_-]{2,32}(@[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4})?', x) for x in v):
        e.append('depends 要是「作者.名稱@版本」的清單')


def validate(p):
    """回傳 (錯誤, 提醒)。有錯誤就不能啟用。"""
    e, w = [], []
    if not isinstance(p, dict):
        return ['檔案不是文字包'], w
    if p.get('format') != FORMAT:
        e.append('format 要寫 ' + FORMAT)
    if not re.fullmatch(r'[a-z0-9_-]{2,32}\.[a-z0-9_-]{2,32}', str(p.get('id', ''))):
        e.append('id 要寫成「作者.名稱」，只用小寫英文、數字、底線和減號')
    if not re.fullmatch(r'[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}', str(p.get('version', ''))):
        e.append('version 要寫成 1.0.0 這樣')
    for k, t in (('name', '名稱'), ('author', '作者'), ('license', '授權')):
        if not isinstance(p.get(k), str) or not 0 < len(p[k]) <= 60:
            e.append(t + '要填，60 字以內')
    if p.get('unit') not in UNITS:
        e.append('unit 要是 ' + '、'.join(UNITS) + ' 其中一個')
    if p.get('dir', 'ltr') not in DIRS:
        e.append('dir 要是 ' + '、'.join(DIRS) + ' 其中一個')
    bad = sorted(set(p) - KEYS)
    if bad:
        e.append('文字包只能放資料，這些欄位不收：' + '、'.join(bad[:6]))
    _optional(p, e)
    S = p.get('signs')
    if not isinstance(S, dict) or not 1 <= len(S) <= 600:
        e.append('符號要有 1 到 600 個')
        return e, w
    for k in sorted(S):
        st = S[k]
        if not 0 < len(k) <= 8:
            e.append('符號的鍵要 1 到 8 個字')
        elif not isinstance(st, list) or not 1 <= len(st) <= 24:
            e.append(f'「{k}」要有 1 到 24 筆')
        elif any(not isinstance(q, list) or len(q) < 4 or len(q) > 200 or len(q) % 2 or any(type(v) is not int or not -10 <= v <= 110 for v in q) for q in st):
            e.append(f'「{k}」的筆畫要是整數座標，範圍 −10 到 110')
        if len(e) > 12:
            return e, w
    if e:
        return e, w
    ks = [k for k in sorted(S) if k[0] != '+']
    B = {k: cells(S[k]) for k in ks}
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            d = len(B[a] ^ B[b])
            if d == 0:
                e.append(f'「{a}」和「{b}」畫得一樣')
            elif d < P['KEEP']:
                w.append(f'「{a}」和「{b}」很像，縮小會分不出來')
    if p['unit'] == 'word' and not p.get('reads'):
        w.append('沒有填讀音，缺字時只能用意符，不能借音')
    return e[:12], w[:12]


def digest(p):
    return hashlib.sha256(json.dumps(p, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def load_order(packs):
    """依賴排序。編號重複、缺依賴、循環都整批拒絕。"""
    by, e = {}, []
    for p in packs:
        if p['id'] in by:
            e.append('編號重複：' + p['id'])
        by[p['id']] = p
    for p in packs:
        for d in p.get('depends', []):
            i, _, v = d.partition('@')
            if i not in by:
                e.append(f"{p['id']} 需要 {i}")
            elif v and by[i]['version'] != v:
                e.append(f"{p['id']} 需要 {i} {v}，現在是 {by[i]['version']}")
    out, left = [], dict(sorted(by.items()))
    while left and not e:
        r = [i for i, p in left.items() if all(d.partition('@')[0] not in left for d in p.get('depends', []))]
        if not r:
            e.append('依賴繞成一圈：' + '、'.join(left))
            break
        for i in r:
            out.append(i)
            del left[i]
    return ([], e) if e else (out, e)


if __name__ == '__main__':
    import sys
    for f in sys.argv[1:]:
        p = json.load(open(f, encoding='utf-8'))
        e, w = validate(p)
        print(f, '可以用' if not e else '不能用', digest(p)[:16])
        for x in e:
            print('  錯誤：' + x)
        for x in w:
            print('  提醒：' + x)

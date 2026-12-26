"""換文字的規則：表意和表音什麼時候會互相轉換。
只用標準庫，不讀時鐘、不用亂數、不寫入世界。比例一律用千分比，人數用人。
一句話：外面的力道（統治、買賣、經書、好學）要連續三代大過裡面的力道（會讀的人、舊書、話不通），才換得動。"""
try:
    from src import script_rules_candidate as SR
except ImportError:
    import script_rules_candidate as SR

P = dict(                 # 設計值，沒有校準
    GEN=30,               # 一代幾年
    HOLD=3,               # 理由要連續成立幾代
    COURT=420,            # 官府用另一套字，力道最多多少
    MASS=180,             # 同一國裡，多數讀書人用另一套字
    LEAGUE=300,           # 同一個聯盟裡，帳要大家都看得懂。往來越綁在一起越有力
    TRADE=340,            # 往來全是用那套字的人，力道多少
    FAITH=260,            # 全縣都信那套經書，力道多少
    EASE=250,             # 好學多少，最多加多少。有紙有學校才算
    BASE=160,             # 什麼都不做的慣性
    READ=250,             # 會讀的人到千分之幾，阻力就到頂
    BOOKS=120,            # 舊書多，阻力最多加多少
    AGE=600,              # 用滿幾年，舊書的阻力到頂
    TALKS=200,            # 記詞的字：國內好幾種話互相聽不懂時，換掉就散了
    TYPE=150,             # 有了電腦，再多字也打得出來，不急著換
    PAPER=140,            # 學校普及到千分之幾，「好學」才有用
    SCHOOL=300,           # 學校普及到千分之幾，官府一代就能推
    NEAR=950,             # 力道到阻力的幾成，會有人開始兩套並用
    CARRY=180,            # 已經有人在用，自己會帶人進來，力道最多再加多少
    DONE=850,             # 新字用到千分之幾，算換完
    GONE=40,              # 新字掉到千分之幾，算沒推成
    FOSSIL=120,           # 只有書吏會寫、又是別人的話，用滿幾年，整個拼法變成記號
    SCRIBE=60,            # 會讀的人低於千分之幾，算只有書吏會寫
    # 同一套字，各地寫法不同（像六國文字、希臘各地的字母）。改寫法比換一套字容易得多
    STYLE=60,             # 改寫法的慣性
    HEAD=120,             # 盟主或都城的寫法多這麼多
    RULER=300,            # 官府的寫法，國內用的人越多越有力
    DEAL=180,             # 做買賣的對方都用那種寫法
)
SENSE = ('word',)         # 記意思的；其他都記聲音
CAUSES = dict(            # 代號: (說明, 憑據)
    start=('有了文字，一開始就用這套', ()),
    court=('換了統治的人，公文用他們的字', ('realm', 'mine', 'theirs')),
    mass=('同一國裡多數讀書人用這套', ('realm', 'mine', 'theirs')),
    league=('同一個聯盟做買賣，帳寫成一種字', ('league', 'mine', 'theirs')),
    trade=('做買賣的對方都用這套', ('via',)),
    faith=('經書用這套寫', ('faith',)),
    school=('學校要教全部的人，挑好學的', ('school', 'easier')),
    back=('換到一半沒人用，回到舊的', ('pull', 'hold')),
    again=('文字失傳過，回來時學的是別人的', ('via',)),
    sound=('拿別人的字記自己的話，久了只取聲音', ('years',)),
    fossil=('寫的是別人的話，念的是自己的話，拼法變成記號', ('years', 'readers')),
    spell=('讀書的人多了，重新照聲音拼', ('readers',)),
)
KINDS = ('begin', 'try', 'done', 'fail', 'unit')


def fresh(year, script, unit, donor=0):
    """donor：這套字是不是別種話的人帶來的。"""
    return dict(s=script, unit=unit, at=year, donor=donor, to=None, wait={})


def cap(unit, school, c=20, v=5):
    """學校這麼普及時，這種文字最多幾成人會讀。"""
    return min(980, school * 36 // (24 + SR.learn_months(SR.signs_needed(unit, c, v))))


def pull(a):
    """外面的力道，拆成幾份。a 是這套字的條件：court（0/1）、mine（同國會這套字的人）、theirs（同國會舊字的人）、
    league（和盟裡的往來占多少，千分比，配 mine、theirs）、trade、faith（千分比）、unit、cur（舊字記什麼）、school、digital。缺的項目不算，不補零當證據。"""
    o = {}
    m, t = a.get('mine'), a.get('theirs')
    if m is not None and t is not None and m + t > 0:
        r = m * 1000 // (m + t)
        if a.get('court'):
            o['court'] = P['COURT'] * (400 + 600 * r // 1000) // 1000
        if a.get('league') is not None:
            o['league'] = P['LEAGUE'] * r // 1000 * min(1000, 400 + a['league']) // 1000
        else:
            o['mass'] = P['MASS'] * r // 1000
    if a.get('trade'):
        o['trade'] = P['TRADE'] * a['trade'] // 1000
    if a.get('faith'):
        o['faith'] = P['FAITH'] * a['faith'] // 1000
    if a.get('school', 0) >= P['PAPER'] and not a.get('digital') and o:
        e = easier(a['cur'], a['unit'], a['school'])
        o['school'] = max(-P['EASE'] // 2, min(P['EASE'], e // 3))
    return o


def chief(f):
    """記在紀錄上的主因。好學只是順水推舟，外面沒有別的力道時才算主因。"""
    x = max((k for k in f if k != 'school'), key=lambda k: f[k], default=None)
    return x if x and f[x] * 5 >= P['EASE'] * 2 or f.get('school', 0) <= 0 else 'school'


def easier(cur, unit, school):
    """換過去以後，會讀的人能多幾成（千分比）。負的是更難學。"""
    a, b = cap(cur, school), cap(unit, school)
    return b * 1000 // max(a, 1) - 1000


def hold(unit, readers, years, talks=0, digital=False):
    """裡面的力道。readers：會讀的人（千分比）；talks：國內用這套字的人，話有多雜（千分比）。"""
    return (P['BASE'] + min(P['READ'], readers) + P['BOOKS'] * min(P['AGE'], years) // P['AGE']
            + (P['TALKS'] * talks // 1000 if unit in SENSE else 0) + (P['TYPE'] if digital else 0))


def grow(share, up, down, school):
    """兩套並用的時候，一代以後新字用到幾成。力道大就漲，小就退；學校越多越快。"""
    d = up - down
    if d <= 0:
        return max(0, share * (500 + max(-300, d)) // 1000 - 5)
    k = min(900, d * 6) * (300 + min(700, school)) // 1000
    return min(1000, share + share * (1000 - share) // 1000 * k // 1000 + 20 + school // 3)


def step(st, year, readers, cands, school=0, talks=0, digital=False, related=True):
    """走一步（一代以內）。cands：{文字編號: 條件}。回傳 (新狀態, 事件或 None)。"""
    st = dict(st, wait=dict(st['wait']), to=dict(st['to']) if st['to'] else None)
    h = hold(st['unit'], readers, year - st['at'], talks, digital)
    f = {k: pull(dict(a, cur=st['unit'], school=school, digital=digital)) for k, a in cands.items() if k != st['s']}
    s = {k: sum(v.values()) for k, v in f.items() if v}

    def ev(kind, to, cause, ref, since):
        return dict(kind=kind, year=year, old=st['s'], to=to, cause=cause, ref=ref, since=since, pull=s.get(to, 0), hold=h)

    if st['to']:                                          # 正在兩套並用
        k = st['to']['s']
        up = s.get(k, 0)
        up += P['CARRY'] * st['to']['share'] // 1000 if up else 0
        st['to']['share'] = x = grow(st['to']['share'], up, h, school)
        if x >= P['DONE']:
            t = st['to']
            new = dict(s=k, unit=cands[k]['unit'], at=year, donor=int(not cands[k].get('kin', True)), to=None, wait={})
            return new, ev('done', k, t['cause'], t['ref'], t['since'])
        if x <= P['GONE'] and year - st['to']['since'] >= P['GEN'] * 2:
            t = st['to']
            e = ev('fail', k, 'back', dict(pull=up, hold=h), t['since'])
            st['to'] = None
            st['wait'] = {}
            return st, e
        return st, None
    for k in list(st['wait']):
        if s.get(k, 0) * 1000 < h * P['NEAR']:
            del st['wait'][k]
    for k, v in s.items():
        if v * 1000 >= h * P['NEAR']:
            st['wait'].setdefault(k, year)
    need = P['GEN'] * (1 if school >= P['SCHOOL'] else P['HOLD'])
    ripe = [k for k, y in st['wait'].items() if year - y >= need]
    if ripe:
        k = max(ripe, key=lambda k: (s[k], -k))
        c = chief(f[k])
        a = cands[k]
        ref = {n: v for n, v in dict(realm=a.get('realm'), league=a.get('lid'), mine=a.get('mine'), theirs=a.get('theirs'), via=a.get('via'), faith=a.get('book'),
                                     school=school, easier=easier(st['unit'], a['unit'], school)).items() if n in CAUSES[c][1] and v is not None}
        if len(ref) == len(CAUSES[c][1]):
            st['to'] = dict(s=k, since=year, share=60, cause=c, ref=ref)
            e = ev('try', k, c, ref, st['wait'][k])
            st['wait'] = {}
            return st, e
    # 同一套字，記的東西變了
    n = year - st['at']
    if st['unit'] == 'word' and st.get('sign') is None and not related and n >= SR.P['REBUS']:
        old = st['unit']
        st.update(unit='syllable', sign='')
        return st, dict(ev('unit', st['s'], 'sound', dict(years=n), st['at']), was=old, unit='syllable')
    if st['unit'] not in SENSE and st['donor'] and readers < P['SCRIBE'] and n >= P['FOSSIL'] and st.get('sign') is None:
        old = st['unit']
        st.update(unit='word', sign=old)
        return st, dict(ev('unit', st['s'], 'fossil', dict(years=n, readers=readers), st['at']), was=old, unit='word')
    if st.get('sign') and readers >= P['SCRIBE'] * 3 // 2:
        st.update(unit=st['sign'], sign='', donor=0)
        return st, dict(ev('unit', st['s'], 'spell', dict(readers=readers), st['at']), was='word', unit=st['unit'])
    return st, None


def lean(a):
    """往某一種寫法靠的力道。a 是用那種寫法的條件：league（盟裡識字的人占幾成用它）、bind（和盟裡的往來占幾成）、
    court（國內識字的人占幾成用它）、head（盟主或都城就用它）、trade（往來的人占幾成用它），都是千分比。"""
    o = {}
    if a.get('league') is not None:
        o['league'] = P['LEAGUE'] * a['league'] // 1000 * min(1000, 400 + a.get('bind', 0)) // 1000 + (P['HEAD'] if a.get('head') else 0)
    if a.get('court') is not None:
        o['court'] = P['RULER'] * a['court'] // 1000 + (P['HEAD'] if a.get('head') else 0)
    if a.get('trade'):
        o['trade'] = P['DEAL'] * a['trade'] // 1000
    return o


def restyle(st, year, readers, cands):
    """同一套字，要不要改用別處的寫法。st：dict(v=寫法, at=從哪年, wait={})。cands：{寫法: 條件}，現在用的那種也要給。
    別處的力道要連續三代大過自己這種加上慣性。回傳 (新狀態, 事件或 None)。"""
    f = {k: lean(a) for k, a in cands.items()}
    s = {k: sum(v.values()) for k, v in f.items()}
    h = s.get(st['v'], 0) + P['STYLE'] + min(P['READ'], readers) // 3
    wait = {k: st['wait'].get(k, year) for k, v in s.items() if k != st['v'] and v > h}
    ripe = [k for k, y in wait.items() if year - y >= P['GEN'] * P['HOLD']]
    if ripe and year - st['at'] >= P['GEN'] * P['HOLD']:
        k = max(ripe, key=lambda k: (s[k], -k))
        c = max(sorted(f[k]), key=lambda x: f[k][x])
        ref = dict(cands[k]['ref'][c])
        return dict(v=k, at=year, wait={}), dict(year=year, old=st['v'], to=k, cause=c, ref=ref, since=wait[k], pull=s[k], hold=h)
    return dict(st, wait=wait), None


def turned(old, new):
    """這次換字，是表意變表音、表音變表意，還是同一類。"""
    a, b = old in SENSE, new in SENSE
    return 'same' if a == b else 'to_sound' if a else 'to_sense'


def audit(log):
    """每一次都要有原因、有憑據、等夠久，而且前後接得上。"""
    bad = []
    cur, trying = None, None
    for i, e in enumerate(log):
        if e['cause'] not in CAUSES:
            bad.append((i, '不認得的原因'))
            continue
        if e['kind'] not in KINDS:
            bad.append((i, '不認得的事件'))
        if any(k not in e['ref'] for k in CAUSES[e['cause']][1]):
            bad.append((i, '沒有憑據'))
        if e['kind'] == 'begin':
            cur, trying = e['to'], None
            continue
        if e['old'] != cur:
            bad.append((i, '接不上'))
        if e['kind'] == 'try':
            if trying is not None:
                bad.append((i, '還沒換完又換'))
            if e['year'] - e['since'] < P['GEN']:
                bad.append((i, '理由撐得不夠久'))
            trying = e['to']
        elif e['kind'] in ('done', 'fail'):
            if trying != e['to']:
                bad.append((i, '沒有開始就結束'))
            if e['year'] <= e['since']:
                bad.append((i, '當天就換完'))
            if e['kind'] == 'done':
                cur = e['to']
            trying = None
    return bad

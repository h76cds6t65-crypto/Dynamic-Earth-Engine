"""人的來處與離開：備孕、孕期、生產、難產、過世、新生兒，以及創建人物。全整數、可重播，接在 valley_candidate 上。

生產不是一段播完的過場。它是一個有狀態的過程：開口、體力、孩子撐得住多少、胎位、出血，
每一段都由在場的人決定做什麼，結果寫進這個人的一生。非玩家的生產走同一套規則。
沒有「死亡率」這個參數：過世一定來自某個原因，而那個時代有什麼工具、懂什麼，決定原因擋不擋得住。
JavaScript 版 web/life.js 逐函式對應。
"""
import hashlib, json
from src import genome_candidate as G
from src import valley_candidate as V  # 互相引用，只在執行時取用

T = json.loads((V.BASE / 'life.json').read_text('utf-8'))
COST = dict(family=1, family_off=0, tell_preg=0, prenatal=1, nourish=0, ease=0, plan_birth=0, labor=0, hold=1, care_plan=0, visit=1, prepare=0, tend_ill=1, bury=1)
AXN = 8
EK = [e['k'] for e in T['eras']]


def rr(key, mod, *p): return int.from_bytes(hashlib.sha256('|'.join([key, *map(str, p)]).encode()).digest()[:4], 'big') % mod
def meta(s, p): return s['who'].get(p) or V.W['people'].get(p, {})
def sex(s, p): return meta(s, p).get('sex', '')
def likes(s, p): m = s['who'].get(p); return m.get('likes', '') if m else V.BD['likes'].get(p, '')
def tiny(s, p): return s['people'][p]['age'] < 3
def job(s, p): return T['jobs'].get(s['who'].get(p, {}).get('jk', ''), {})
def parents(s, p): m = meta(s, p); return [x for x in (m.get('mother', ''), m.get('father', '')) if x]
def kin(s, a, b):
    if b in V.BD['kin'].get(a, []): return True
    x, y = parents(s, a), parents(s, b)
    if b in x or a in y or any(q in y for q in x): return True
    return any(b in parents(s, q) for q in x) or any(a in parents(s, q) for q in y)
def era(s): return T['eras'][EK.index(s['era']['k'])]
def fit_era(e):
    e = e or dict(k=T['era0'], die=1); V.need(type(e) is dict and type(e.get('k')) is str and e['k'] in EK and type(e.get('die')) is int and e['die'] in (0, 1), 'BAD_ARGS'); o = dict(k=e['k'], die=e['die'])
    if 'sky' in e: from src import fate_candidate as F9; o['sky'] = F9.sky(e['sky'])  # 那一縣那一年的水：[旱季, 雨季] 是平常的幾成
    return o
def bag(E, care): return E['bag'].get('60' if care >= 60 else '40' if care >= 40 else '', []) or (E['bag'].get('40', []) if care >= 60 else [])
def weeks(k): return 2 + k * 10 // 7
def house(s, v): return sum(1 for p in ('me', 'mate') if p in s['people'] and s['people'][p]['home'] == v)
def name_ok(x): return type(x) is str and 1 <= len(x) <= 8 and x == x.strip() and all(c.isalpha() or c in ' ·' for c in x)


# ---------- 身體的底子 ----------
def weight(e, em, sx, k, nut, key):
    """出生體重：孩子的基因、母親的身形、待了幾週、母親吃得夠不夠。"""
    w = 3250 + (e['B01'] - 128) * 2 + (e['B02'] - 128) + (e['B05'] - 128) * 2 + (em['B01'] - 128) * 2 + (100 if sx == 'm' else 0) + rr(key, 401, 'w') - 200
    return V.clamp(w * T['ga'][str(V.clamp(k, 21, 28))] // 1000 * (780 + 220 * V.clamp(nut, 0, 110) // 100) // 1000, 1100, 5200)


# ---------- 生產：一段一段往前 ----------
def lab_new(key, e, em, sx, k, nut, pos, par, vig, load, age, care, mate, clot, era=1, kit=(), die=1, tox=0, dead=0):
    w = weight(e, em, sx, k, nut, key); g = weeks(k); care = min(care, T['eras'][era]['cap'])  # 手再穩，也只懂那個時代懂的事
    tight = 17 + max(0, w - 3300) // 16 + max(0, 120 - em['B01']) // 4 + max(0, 120 - em['B02']) // 4 + (14 if pos == 'back' else 0) + (-8 if par else 6)
    x = dict(key=key, st='open', n=0, r=0, hrs=0, h0=rr(key, 24, 'h0'), dil=0, desc=0, pw=V.clamp(62 + (vig - 60) // 3 + (nut - 80) // 4 - load // 40 - max(0, age - 37) * 2, 20, 95),
             baby=V.clamp(92 - max(0, 37 - g) * 6 - (100 - nut) // 5 - (10 if pos == 'breech' else 0), 30, 95), pos=pos, pos0=pos, seen=0, water=0, tear=0, bleed=0, b=0, c1=-1, c5=-1, soup=0, care=care, mate=mate, par=par, clot=clot, load=load, w=w, len=350 + w * 45 // 1000, g=g, sex=sx, mom='', log=[],
             era=era, kit=sorted(set(kit)), die=die, tox=tox, quiet=0, dead=dead, why='still' if dead else '', stuck=int(rr(key, 1000, 'stuck') < tight), hard=0, cord=int(rr(key, 1000, 'cord') < 24), hands=0, held=int(rr(key, 1000, 'held') < 24 + (16 if g < 36 else 0)), soft=0, cut='', tet=0, fever=0, worn=0, inside=0, mwhy='')
    x['log'].append([0, 'begin', dict(g=g)]); return x


def lab_opts(x):
    st, E, kit = x['st'], T['eras'][x['era']], x['kit']; grab = 'rope' in kit or 'pole' in kit
    if st == 'open': return ['walk', 'lie'] + (['soup'] if x['soup'] < 2 else []) + (['hold'] if x['mate'] else []) + (['feel'] if x['care'] >= 30 else []) + ['early']
    if st == 'push': return ['push', 'rest'] + (['rope'] if grab else []) + ['squat'] + (['guide'] if x['care'] >= 30 and x['pos'] != 'trans' else []) + (['turn'] if x['care'] >= 40 and x['pos'] == 'trans' else []) + (['forceps'] if 'forceps' in kit and x['care'] >= 55 and x['stuck'] and x['hard'] and not x['dead'] and x['pos'] != 'trans' else []) + (['take'] if x['dead'] and x['care'] >= 30 and x['hard'] else []) + (['press'] if x['mate'] else []) + (['csec'] if x['era'] >= 4 and x['r'] and not x['dead'] and (x['hard'] or x['pos'] != 'ok' or x['baby'] < 58 or x['tox'] or x['r'] > 4) else [])
    if st == 'first': return ['dry', 'clear', 'blow', 'wash', 'wait']
    if st == 'cut': return [k for k in E['cuts'] if k not in ('flint', 'burn', 'boil') or {'flint': 'flint', 'burn': 'moxa', 'boil': 'boil'}[k] in kit]
    if st == 'after': return ([] if x['dead'] else ['nurse']) + ['rub', 'med'] + (['lower'] if x['held'] and x['r'] and x['care'] >= 40 and x['era'] else []) + ['pull', 'wait']
    return []


def cry(b): z = V.clamp(b * 10 // 95, 0, 10); return z
def cry_word(z): return 0 if z <= 2 else 1 if z <= 5 else 2 if z <= 7 else 3


def lab_over(x, why, say):
    """母親撐不住了。開局選了「不會過世」時，改成危急。"""
    if not x['die']: x['mom'] = 'crit'; return False
    say('dead-' + why); x['mom'] = 'dead'; x['mwhy'] = why
    if x['st'] in ('open', 'push'): x['dead'] = 1; x['inside'] = 1; x['why'] = 'still'
    x['st'] = 'name'; x['r'] = 0; return True


def lab_fit(x, n, say):
    """子癇：先前臉腫、頭痛的人，陣痛時可能抽搐。"""
    say('fit'); x['baby'] -= 25; x['pw'] = max(0, x['pw'] - 25); x['tox'] = 2
    if rr(x['key'], 100, 'fit-end', n) < T['eras'][x['era']]['fit'] and lab_over(x, 'fit', say): return True
    say('fit-over'); return False


def lab_act(x, k):
    """做一件事，時間往前走。回傳要由世界結算的東西：[[種類, 數量]]。"""
    V.need(k in lab_opts(x), 'BAD_ARGS'); eff = []; n = x['n']; x['n'] += 1; x['r'] += 1; hd = x['care']; bad = x['pos'] != 'ok'; E = T['eras'][x['era']]; kit = x['kit']; soft = int('cloth' in kit or 'hide' in kit)
    def say(c, **d): x['log'].append([x['hrs'], c, d])
    def silent():
        if x['baby'] > 0 or x['dead']: return
        if x['die']: x['dead'] = 1; x['why'] = 'still'; say('silent') if x['seen'] else None
        else: x['baby'] = 8
    if x['st'] == 'open':
        x['hrs'] += 3; p = 22 + min(14, x['par'] * 14) + (x['pw'] - 50) // 6 - (6 if bad else 0) - max(0, x['load'] - 600) // 60 + hd // 14 + rr(x['key'], 9, 'open', n) - 4
        if k == 'walk': p += 9; x['pw'] -= 8
        elif k == 'lie': p -= 4; x['pw'] += 9; x['quiet'] = 1
        elif k == 'soup': x['pw'] += 13; x['soup'] += 1; eff.append(['grain', 1])
        elif k == 'hold': p += 3; x['pw'] += 2; x['load'] = max(0, x['load'] - 80); eff.append(['load', -25])
        elif k == 'early': p += 1; x['pw'] -= 20; x['baby'] -= 6; x['tear'] += 1
        if k != 'feel': say(k)
        else:
            x['seen'] = 1; x['hands'] += 1; say('feel-' + x['pos'])
            if x['dead']: say('silent')
            if bad and not x['dead']:
                ok = rr(x['key'], 100, 'turn', n) < (hd - 10 if x['pos'] == 'back' else hd - 45 if x['pos'] == 'breech' else hd - 58) + E['turn']; say('turn' if ok else 'noturn')
                if ok: x['pos'] = 'ok'
        x['pw'] = V.clamp(x['pw'] - 6, 0, 100); x['baby'] = min(100, x['baby'] - (5 if x['pos'] != 'ok' else 3)); x['dil'] = min(100, x['dil'] + max(4, p))
        if x['tox'] == 1 and (x['r'] == 2 and rr(x['key'], 100, 'fit', 1) < (14 if x['quiet'] else 26) or x['r'] == 4 and not x['quiet'] and rr(x['key'], 100, 'fit', 2) < 14) and lab_fit(x, n, say): return eff
        silent()
        if not x['water'] and x['dil'] >= 45: x['water'] = 1; say('water')
        if x['r'] >= 9: x['dil'] = 100
        if x['dil'] >= 100: x['st'] = 'push'; x['r'] = 0; say('full')
    elif x['st'] == 'push':
        trans = x['pos'] == 'trans'; hold = x['stuck'] and not x['dead'] or trans; slow = bool(x['hard']); x['hrs'] += 3 if slow else 1
        p = 22 + min(20, x['par'] * 20) + (x['pw'] - 40) // 4 - max(0, x['w'] - 3400) // 100 - (10 if x['pos'] == 'breech' else 4 if bad else 0) - x['tear'] * 3 + rr(x['key'], 9, 'push', n) - 4; ease = 6
        if k == 'push': p += 12; x['pw'] -= 9
        elif k == 'rest': p -= 8; x['pw'] += 12; x['baby'] += 3; ease = 3
        elif k == 'squat': p += 8; x['pw'] -= 3; ease = 11
        elif k == 'rope': p += 12; x['pw'] -= 4; ease = 14
        elif k == 'guide': p += 2; x['bleed'] -= 8; x['hands'] += 1
        elif k == 'press': p += 24; x['baby'] -= 14; x['bleed'] += 24; ease = 16
        elif k == 'csec': hold = trans = False; x['stuck'] = 0; x['pos'] = 'ok'; x['cord'] = 0; p = 100; x['baby'] += 8; x['tear'] += 1; x['bleed'] += 8; x['pw'] = max(20, x['pw'])
        elif k == 'turn':
            ok = rr(x['key'], 100, 'arm', n) < V.clamp(hd - 24 + E['turn'], 4, 85); x['hands'] += 2; x['pw'] -= 8; x['baby'] -= 6; p = 0
            if ok: x['pos'] = 'ok'; trans = False; hold = False; x['stuck'] = 0; x['hard'] = 0
        elif k == 'forceps':
            ok = rr(x['key'], 100, 'forceps', n) < V.clamp(30 + hd * 7 // 10, 10, 92); x['hands'] += 1; x['tear'] += 1; x['bleed'] += 10; x['baby'] -= 6
            if ok: hold = False; x['stuck'] = 0; p = 100
        elif k == 'take':
            ok = rr(x['key'], 100, 'take', n) < V.clamp(38 + hd // 2 + E['turn'], 15, 92); x['hands'] += 2; x['tear'] += 2; x['bleed'] += 8; x['pw'] -= 6; p = 0
            if ok: hold = trans = False; x['stuck'] = 0; x['desc'] = 100
        if 'tub' in kit and k in ('push', 'squat'): x['pw'] += 3
        say(k if k not in ('turn', 'forceps', 'take') else ('turned' if ok else 'noturned') if k == 'turn' else k if ok else 'no' + k)
        if hold and not trans and x['desc'] >= 55 and rr(x['key'], 100, 'free', n) < ease: x['stuck'] = 0; hold = False; say('free')
        x['pw'] = V.clamp(x['pw'] - 6, 0, 100); x['baby'] = min(100, x['baby'] - (8 if x['pos'] == 'breech' else 5) - (6 if slow else 0) - (13 if x['cord'] else 0))
        if x['cord'] and x['r'] == 1 and x['seen'] and not x['dead']: say('slow')
        x['desc'] = min(20 if trans else 65 if hold else 100, x['desc'] + max(3, p))
        if x['tox'] == 1 and x['r'] == 1 and rr(x['key'], 100, 'fit', 3) < (5 if x['quiet'] else 12) and lab_fit(x, n, say): return eff
        if hold and x['desc'] >= (20 if trans else 65):
            if not x['hard']: say('arm' if trans else 'stuck'); x['seen'] = 1
            x['hard'] += 1
        silent()
        if hold and x['dead'] and not trans: hold = False; x['stuck'] = 0
        if x['hard'] and x['dead'] and x['desc'] < 100:
            x['worn'] += 1; x['bleed'] += 3
            if rr(x['key'], 100, 'pass', n) < (6 if trans else 30): x['desc'] = 100
            elif x['worn'] >= 4 and rr(x['key'], 100, 'worn', n) < 22 + x['worn'] * 6 - x['pw'] // 5 and lab_over(x, 'worn', say): return eff
            elif x['worn'] >= 9: x['desc'] = 100
        elif not hold and x['desc'] < 100 and (x['r'] >= 7 or x['pw'] <= 0) and not trans: x['desc'] = 100; x['bleed'] += 12; x['baby'] -= 8; silent(); say('spent')
        elif x['desc'] < 100 and x['hard'] >= 14: x['desc'] = 100; x['baby'] = min(x['baby'], 12); silent()
        if x['desc'] >= 100:
            x['stuck'] = 0; x['r'] = 0
            if x['dead']: x['st'] = 'after'; x['c1'] = x['c5'] = 0; say('still', sex=x['sex'], w=x['w']); lab_blood(x)
            else:
                x['b'] = V.clamp(x['baby'] + rr(x['key'], 21, 'breath') - 10 - (15 if x['w'] < 2000 else 6 if x['w'] < 2500 else 0) - (8 if x['pos'] == 'breech' else 0), 3, 100)
                x['st'] = 'first'; x['c1'] = cry(x['b']); say('born', sex=x['sex'], w=x['w'], len=x['len']); say('cry1', t=cry_word(x['c1']))
    elif x['st'] == 'first':
        b = x['b']; d = dict(dry=14 + 3 * soft + (2 if 'straw' in kit else 0), clear=10 if b < 65 else 2, blow=10 + hd // 3 if b < 45 else -4, wash=-8, wait=-2)[k]; say(k); x['b'] = V.clamp(b + 6 + d - (6 if b < 22 else 0), 3, 100)
        if x['r'] >= 2:
            x['c5'] = cry(x['b']); say('cry5', t=cry_word(x['c5'])); x['r'] = 0
            if x['era'] >= 4 and x['b'] < 32 and rr(x['key'], 100, 'nicu') < 90: x['b'] = 45; say('nicu')
            if x['b'] < 32 and rr(x['key'], 32, 'air') >= x['b'] and x['die']: x['dead'] = 1; x['why'] = 'breath'; say('lost'); x['st'] = 'after'; lab_blood(x)
            else: x['st'] = 'cut'
    elif x['st'] == 'cut':
        x['cut'] = k; say('cut-' + k); x['tet'] = int(rr(x['key'], 1000, 'tet') < T['cut'][k][2] * (80 if soft else 100) // 100); x['st'] = 'after'; x['r'] = 0; lab_blood(x)
    elif x['st'] == 'after':
        h = E['herb']; d = dict(nurse=-12 if x['b'] >= 40 else -4, rub=-14, med=-(30 if 'ergot' in kit else h), pull=16, wait=4, lower=0)[k]
        if k != 'lower': say(k)
        if k == 'med' and not ('herb' in kit or 'ergot' in kit): eff.append(['med', 1])
        if x['held']:
            if k == 'lower':
                x['hands'] += 3; ok = rr(x['key'], 100, 'lower', n) < V.clamp(42 + hd // 2, 20, 95); say('lowered' if ok else 'nolower'); x['held'] = int(not ok); d = -4 if ok else 8
            elif rr(x['key'], 100, 'loose', n) < dict(nurse=22, rub=20, med=20, pull=38, wait=8)[k]: x['held'] = 0; say('placenta')
            if x['held']: d += 13; say('held') if x['r'] == 1 else None
        elif x['r'] == 1: say('placenta')
        if k == 'pull' and rr(x['key'], 100, 'torn', n) < 14: d += 34; say('torn')
        if x['soft']:
            if rr(x['key'], 100, 'firm', n) < dict(nurse=18, rub=14 + hd // 5 + h, med=14 + h * 2, pull=0, wait=5, lower=10)[k]: x['soft'] = 0; say('firm')
            else: d += 17; say('soft') if x['r'] <= 2 else None
        x['bleed'] = V.clamp(x['bleed'] - 3 + d, 0, 100)
        if x['era'] >= 4 and x['bleed'] >= 70 and rr(x['key'], 100, 'drip') < 98: x['bleed'] = 40; x['soft'] = 0; say('blood')
        if x['bleed'] >= 92 and lab_over(x, 'blood', say): return eff
        if x['r'] >= 2 and not x['held'] and not (x['soft'] and x['bleed'] >= 28) or x['r'] >= 6:
            if x['held']: x['hands'] += 14; say('left')
            x['mom'] = 'crit' if x['bleed'] >= 55 else 'weak' if x['bleed'] >= 28 else 'ok'; say(x['mom']); x['st'] = 'name'; x['r'] = 0
            x['fever'] = (6 + x['hands'] * 4 + x['tear'] * 4 + (12 if x['hrs'] > 26 else 0) + dict(ok=0, weak=6, crit=16)[x['mom']]) * (100 - (14 if 'straw' in kit else 0) - (14 if soft else 0)) // 100 * E['clean'] // 100 * (50 if 'boil' in kit else 100) // 100
    return eff


def lab_blood(x):
    """孩子離開母親以後，子宮收不收得緊。"""
    a = rr(x['key'], 1000, 'atony'); x['soft'] = int(a < 26); x['bleed'] = V.clamp(x['bleed'] + 14 + rr(x['key'], 22, 'bleed') + (24 if a < 90 else 0) + (22 if a < 26 else 0) + (10 if x['w'] > 4000 else 0) + (8 if x['hrs'] > 16 else 0) + 15 * x['clot'], 0, 91)


def lab_best(x, soup=1, med=1):
    """在這個時代懂的人會怎麼做。"""
    o = lab_opts(x); grab = 'rope' if 'rope' in o else 'squat'
    if x['st'] == 'open':
        if 'feel' in o and not x['seen']: return 'feel'
        if x['tox'] == 1 and x['care'] >= 40 and not x['quiet']: return 'lie'
        if x['pw'] < 38: return 'soup' if 'soup' in o and soup else 'lie'
        if x['load'] > 450 and 'hold' in o: return 'hold'
        return 'walk' if x['pw'] > 55 else 'hold' if 'hold' in o else 'lie'
    if x['st'] == 'push':
        if 'csec' in o: return 'csec'
        for k in ('take', 'turn', 'forceps'):
            if k in o: return k
        if x['pw'] < 22: return 'rest'
        if x['hard']: return grab
        if 'guide' in o and x['desc'] >= 60: return 'guide'
        return 'push' if x['pw'] > 45 else grab
    if x['st'] == 'first': return ('blow' if x['care'] >= 40 else 'clear') if x['b'] < 45 and x['r'] else 'dry' if x['b'] >= 30 or x['r'] == 0 and x['care'] < 40 else 'blow'
    if x['st'] == 'cut': return next(k for k in o if k != 'bite' or x['care'] >= 55 or 'knife' not in o)
    if 'lower' in o: return 'lower'
    if x['bleed'] >= 45 and (med or 'herb' in x['kit'] or 'ergot' in x['kit']): return 'med'
    return 'nurse' if x['r'] == 0 and x['b'] >= 40 and 'nurse' in o else 'rub'
def lab_auto(x, soup=1, med=1):
    """照著接生的人走一步。手越穩，越常做對。"""
    own = 'herb' in x['kit'] or 'ergot' in x['kit']; o = [k for k in lab_opts(x) if (k != 'soup' or soup) and (k != 'med' or med or own) and k not in ('take', 'forceps', 'turn', 'lower', 'csec')]
    return lab_best(x, soup, med) if rr(x['key'], 100, 'auto', x['n']) < V.clamp(45 + x['care'] + T['eras'][x['era']]['know'], 40, 98) else o[rr(x['key'], len(o), 'pick', x['n'])]


def vigor(x, e): return V.clamp(24 + x['c5'] * 4 + (x['w'] - 2500) // 60 - max(0, 37 - x['g']) * 3 + (e['V08'] - 128) // 12, 8, 95)
def record(x, t, place, by, wth, syn, **more): return dict(t=t, h=(x['h0'] + x['hrs']) % 24, hrs=x['hrs'], g=x['g'], w=x['w'], len=x['len'], pos=x['pos0'], turned=int(x['pos0'] != x['pos']), c1=x['c1'], c5=x['c5'], mom=x['mom'], cut=x['cut'], place=place, by=by, wth=wth, syn=syn, **more)


def past(seed, p, dna, mdna, sx, age, opt=None, era=1, die=1, alive=0):
    """已經長大的人是怎麼來的。用同一套生產規則補算，標成合成（syn），不冒充真實歷史。
    這個人活下來了，所以只收孩子活著的那一次；母親還在世的人，再要求母親也活著。"""
    key = '|'.join([seed, 'past', p]); B = T['born']; o = opt or {}; E = T['eras'][era]
    kind = o.get('kind') or ['easy', 'back', 'breech', 'early'][0 if rr(key, 100, 'kind') < 72 else 1 + rr(key, 3, 'kind2')]
    year = o.get('year') or ['plenty', 'fair', 'hunger'][min(2, rr(key, 5, 'year') // 2)]; by = o.get('by') or ['gran', 'gran', 'neigh', 'healer', 'alone'][rr(key, 5, 'by')]; place = o.get('place') or ['home', 'home', 'home', 'field', 'boat', 'high'][rr(key, 6, 'place')]
    e, em = G.express(dna), G.express(mdna); g = B['kind'][kind]; k = {40: 27, 39: 26, 35: 23}[g[1]]; care = B['by'][by][1]; kit = bag(E, care) + (['straw'] if 'straw' in E['tools'] and by != 'alone' else [])
    for n in range(60):
        x = lab_new(key + (f'|{n}' if n else ''), e, em, sx, k, B['year'][year][1], g[2], rr(key, 3, 'par'), 60, 260, 27, care, int(by != 'alone'), e['M04'], era, kit, die if n < 59 else 0)
        if kind == 'stuck': x['stuck'] = 1
        while x['st'] != 'name': lab_act(x, lab_auto(x))
        if not x['dead'] and not x['tet'] and (x['mom'] != 'dead' or not alive): break
    se = o['se'] if 'se' in o else rr(key, 3, 'se'); v = vigor(x, e)
    return record(x, -36 * age, place, by, [], 1, kind=kind, year=year, se=se), V.clamp(50 + (v - 50) // 2, 15, 90)


# ---------- 懷孕 ----------
def conceive(s, m, f, t0, par):
    i = V.nid(s, 'k'); A, B = G.decode(s['people'][m]['dna']), G.decode(s['people'][f]['dna']); z = V.roll(s, 1000, 'pos', i)
    q = max(0, s['t'] - t0); s['preg'][i] = dict(m=m, f=f, t0=t0, due=t0 + T['term'] + V.roll(s, 3, 'due', i) - 1, dna=G.encode(G.child(s['seed'], 'born-' + i, A, B)), sex='m' if V.roll(s, 1000, 'sex', i) < 512 else 'f', n=q * 9 // 5, q=q, strain=10, know=[], plan='', chk=0,
        pos='ok' if z < 846 else 'back' if z < 956 else 'breech' if z < 992 else 'trans', ease=0, fed=-1, work=0, par=par, kit=[], did=[-1, 0], dead=-1, tox=int(V.roll(s, 1000, 'tox', i) < (58 if not par else 24) + (22 if s['people'][m]['age'] >= 35 else 0))); return i
def bearing(s, p): return next((i for i in sorted(s['preg']) if s['preg'][i]['m'] == p), '')
def newborn(s, p): return next((c for c in sorted(s['people']) if 'baby' in s['people'][c] and s['people'][c]['baby']['m'] == p), '')
def births(s, p): return sum(1 for c in sorted(s['people']) if p in parents(s, c))


def fare(s, p):
    """這個人這旬吃得夠不夠：2 夠、1 少一點、0 不夠。"""
    if p in ('me', 'mate'): return 0 if V.flag(s, 'me_empty') else 2
    x = s['vill'][s['people'][p]['home']]; return 0 if x['short'] * 5 > V.pop(x) else 1 if x['short'] else 2
def shen_n(s): return sum(1 for p in ('shen-he', 'shen-miao', 'shen-po') if p in s['people'])
def nut(P): return min(110, P['n'] * 50 // max(1, P['q']))
def reach(s, a, b): return s['people'][a]['home'] == s['people'][b]['home'] or not s['road']
def helpers(s, m):
    """可以請來接生的成年人，手最穩的在前。"""
    l = [p for p in sorted(s['people']) if p != m and V.grown(s, p) and reach(s, p, m) and V.skill(s, p, 'care') >= 25]; return sorted(l, key=lambda p: (-V.skill(s, p, 'care'), p))
def elder(s, m): return next((p for p in sorted(s['people']) if p != m and s['people'][p]['age'] >= 50 and s['people'][p]['home'] == s['people'][m]['home'] and (kin(s, m, p) or V.rel(s, m, p)[0] >= 60)), '')


def carry(s):
    """每旬：吃得夠不夠、累不累，都算進孩子身上。"""
    t = s['t']
    for i in sorted(s['preg']):
        P = s['preg'][i]; m, f = P['m'], P['f']; k = t - P['t0']; z = fare(s, m); q = s['people'][m]; x = s['vill'][q['home']]
        if P['f'] != s['ctrl'] and P['m'] != s['ctrl'] and z == 2 and k % 2 == 0: P['fed'] = t
        P['n'] += min(3, z + int(P['fed'] == t)); P['q'] += 1
        P['strain'] = V.clamp(P['strain'] + (6 if z == 0 else 3 if z == 1 else 0) + (8 if q['load'] >= 700 else 4 if q['load'] >= 400 else 0) + (0 if P['ease'] else 3) + 7 * P['work'] + (14 if x['wet'] else 0) + (8 if s['evac'] and q['home'] == 'B' else 0) - 6, 0, 100); P['work'] = 0
        if lose(s, i, k): continue
        if k == 20: P['kit'] = sorted(set(P['kit']) | {z for z in era(s)['tools'] if s['ctrl'] not in (m, f) and V.roll(s, 100, 'kit', i, z) < 58 - 9 * sum(T['tools'][z][2].values())})
        if k == 18 and P['tox']: V.note(s, 'swell', list(P['know']), who=m)
        if k == 3: know(s, P, m); V.note(s, 'preg', [m], who=m)
        if k >= 4 and m != s['ctrl'] and f in s['people'] and f not in P['know']: know(s, P, f); V.note(s, 'preg-told', [f], who=m, by=m)
        if k == 12: V.load_add(s, m, -20); V.note(s, 'quick', list(P['know']), who=m); life(s, m, 'quick')
        if k == 14: V.note(s, 'preg-seen', '*', who=m)
        if k >= 20 and not P['plan'] and s['ctrl'] not in (m, f):
            h = helpers(s, m)
            if h: P['plan'] = max(h[:4], key=lambda p: (V.skill(s, p, 'care') + V.rel(s, m, p)[0] // 2, p)); V.note(s, 'plan', [m, f, P['plan']], who=P['plan'], by=m)
def lose(s, i, k):
    """小產，或是孩子在肚子裡停了。吃不夠、太累、年紀大都會多一點，但很多時候沒有原因。"""
    P = s['preg'][i]; m, f = P['m'], P['f']; old = s['people'][m]['age'] >= 35
    if not s['era']['die'] or P['dead'] >= 0: return False
    if 3 < k < 13:
        if V.roll(s, 1000, 'lose', i, s['t']) >= 7 + P['strain'] // 6 + (6 if nut(P) < 60 else 0) + (8 if old else 0): return False
        del s['preg'][i]; V.note(s, 'miscarry', sorted({m, *P['know']}), who=m); V.load_add(s, m, 130); s['people'][m]['weak'] = max(s['people'][m]['weak'], s['t'] + 2); life(s, m, 'miscarry'); mourn(s, m, '', 6, 8)
        if f in P['know'] and f in s['people']: V.load_add(s, f, 70)
        return True
    if k >= 14 and V.roll(s, 1000, 'lose', i, s['t']) < 1 + P['strain'] // 28 + (2 if nut(P) < 60 else 0) + (5 if P['tox'] else 0) + (1 if old else 0): P['dead'] = s['t']; V.note(s, 'no-move', [m], who=m); V.load_add(s, m, 80)
    return False
def know(s, P, p):
    if p not in P['know']: P['know'] = sorted(P['know'] + [p])
def life(s, p, code, **d):
    if p in s['people']: s['people'][p]['life'].append([s['t'], code, d])


def tries(s):
    """想要孩子的兩個人，每三旬有一次機會。"""
    if s['t'] % 3 != 2: return
    for z in list(s['try']):
        a, b = z.split('|'); m = a if sex(s, a) == 'f' else b; f = b if m == a else a
        if V.tie(s, a, b) not in ('lover', 'spouse') or bearing(s, m): s['try'].remove(z); continue
        if V.roll(s, 100, 'try', z, s['t']) < odds(s, m, f): s['try'].remove(z); conceive(s, m, f, s['t'], births(s, m))
def odds(s, m, f):
    a = s['people'][m]['age']; c = 26 if a <= 29 else 21 if a <= 34 else 14 if a <= 37 else 8 if a <= 40 else 3 if a <= 44 else 0
    v = (G.express(G.decode(s['people'][m]['dna']))['V06'] + G.express(G.decode(s['people'][f]['dna']))['V06']) // 2
    return c * (64 + v // 2) // 128 * (100, 60, 20)[2 - fare(s, m)] // 100 * (60 if s['people'][m]['load'] >= 700 else 100) // 100


# ---------- 開始生 ----------
def begin(s):
    """時間到了，或是撐不到足月。"""
    t = s['t']
    for i in sorted(s['preg']):
        P = s['preg'][i]; m = P['m']; k = t - P['t0']
        if i in s['labor']: continue
        early = V.clamp(2 + max(0, P['strain'] - 35) // 2 + (15 if nut(P) < 60 else 0) + (25 if s['water'] == 2 and s['vill'][s['people'][m]['home']]['wet'] else 0), 0, 45)
        if P['dead'] < 0 and t < P['due'] and not (k >= 21 and V.roll(s, 100, 'early', i, t) < early): continue
        h = helpers(s, m); by = P['plan'] if P['plan'] in s['people'] and reach(s, P['plan'], m) else h[0] if h else ''; home = s['people'][m]['home']
        wth = [p for p in sorted(s['people']) if p not in (m, by) and V.grown(s, p) and reach(s, p, m) and (p == P['f'] or s['people'][p]['home'] == home and (kin(s, m, p) or p == s['ctrl'] and V.rel(s, m, p)[0] >= 40))]
        A = G.express(G.decode(P['dna'])); M = G.express(G.decode(s['people'][m]['dna'])); q = s['people'][m]
        care = V.skill(s, by, 'care') if by else 8; x = lab_new('|'.join([s['seed'], 'lab', i]), A, M, P['sex'], V.clamp(k, 16 if P['dead'] >= 0 else 21, 28), nut(P), P['pos'], P['par'], q['vig'], q['load'], q['age'], care, int(bool(by or wth)), M['M04'], EK.index(s['era']['k']), P['kit'] + bag(era(s), care), s['era']['die'], P['tox'], int(P['dead'] >= 0))
        s['labor'][i] = dict(x=x, m=m, f=P['f'], by=by, wth=wth, t=t)
        if P['dead'] >= 0: x['desc'] = 0; x['stuck'] = 0; x['cord'] = 0
        if there(s, i, s['ctrl']): V.note(s, 'labor', [m, P['f'], by, *wth], who=m)
        else: auto(s, i)
def there(s, i, p): z = s['labor'][i]; return p in s['people'] and (p in (z['m'], z['by']) or p in z['wth'])
def waiting(s, p): return next((i for i in sorted(s['labor']) if there(s, i, p)), '')
def store(s, m): return V.purse(m) if m in ('me', 'mate', 'shen-he') else s['people'][m]['home']
def turn(s, i, k):
    z = s['labor'][i]; x = z['x']; c = store(s, z['m'])
    if k == 'soup': V.need(s['acc'][c]['grain'] >= 1, 'LACK')
    if k == 'med' and not ('herb' in x['kit'] or 'ergot' in x['kit']): V.need(s['acc'][s['people'][z['m']]['home']]['med'] >= 1, 'LACK')
    for a, n in lab_act(x, k):
        if a == 'grain': V.move(s, c, '#eat', 'grain', n)
        elif a == 'med': V.move(s, s['people'][z['m']]['home'], '#use', 'med', n)
        elif a == 'load': V.load_add(s, z['m'], n)
def advice(s, i, best=0):
    z = s['labor'][i]; a, b = int(s['acc'][store(s, z['m'])]['grain'] >= 1), int(s['acc'][s['people'][z['m']]['home']]['med'] >= 1); return (lab_best if best else lab_auto)(z['x'], a, b)
def fresh(s, i): l = T['names'][s['labor'][i]['x']['sex']]; used = {w.get('name') for w in s['who'].values()}; l = [n for n in l if n not in used] or l; return l[V.roll(s, len(l), 'name', i)]
def auto(s, i):
    while s['labor'][i]['x']['st'] != 'name': turn(s, i, advice(s, i))
    return deliver(s, i, '' if s['labor'][i]['x']['dead'] else fresh(s, i))


def deliver(s, i, name):
    """一次生產的結算，只會發生一次。孩子活著，就成為世界裡的一個人；沒有活下來，也留下紀錄。"""
    z = s['labor'].pop(i); P = s['preg'].pop(i); x = z['x']; m, f, by = z['m'], z['f'], z['by']; q = s['people'][m]; e = G.express(G.decode(P['dna'])); t = s['t']; home = q['home']; gone = x['mom'] == 'dead'; c = ''; near = [p for p in (by, *z['wth']) if p]
    rec = record(x, z['t'], 'high' if s['evac'] and home == 'B' else 'home', by, z['wth'], 0, se=V.season(z['t']), nut=nut(P), log=x['log'] + ([] if x['inside'] else [[x['hrs'], 'name' if name else 'name0', dict(name=name) if name else {}]]))
    if not x['inside']:
        c = V.nid(s, 'b'); s['who'][c] = dict(name=name, sex=P['sex'], job='孩子', mother=m, father=f, likes='')
    if c and not x['dead']:
        calm = V.clamp(V.roll(s, 61, 'calm', c) + 30 - P['strain'] // 4 - (10 if x['c5'] < 6 else 0), 0, 100); s['vill'][home]['kids'] += 1; s['vill'][home]['born'] += 1; V.bump(s, 'named_births')
        s['people'][c] = dict(home=home, age=0, temper=[(V.roll(s, 201, 'temper', c, j) - 100) // 2 for j in range(AXN)], skill=[0] * 8, load=0, brk=0, hab=[], dna=P['dna'], traits=V.traits(G.decode(P['dna'])), vig=vigor(x, e), born=rec, life=[], weak=0,
            baby=dict(m=m, f=f, t=t, g=x['g'], w=x['w'], wl=[x['w']], feed='milk', night='turns' if f in s['people'] and s['people'][f]['home'] == home else 'mother', ill=0, tet=x['tet'], wrap=int('cloth' in x['kit'] or 'hide' in x['kit']), bond={m: 30, **({f: 15} if f in s['people'] else {})}, mile=[], nat=[V.roll(s, 101, 'act', c), calm, V.roll(s, 101, 'keen', c)]))
        s['rel'][m + '>' + c] = [90, 90]; s['rel'][c + '>' + m] = [80, 90]; life(s, c, 'born'); V.note(s, 'birth', '*', who=c, by=m, v=home, sex=P['sex'], w=x['w'])
        if 'me' in (m, f): V.bump(s, 'me_child')
    elif c:
        if x['why'] == 'breath': s['vill'][home]['born'] += 1; s['vill'][home]['dead'] += 1
        s['gone'][c] = dict(t=t, why=x['why'], age=0, home=home, dna=P['dna'], born=rec, life=[], days=0, m=m, f=f, by='', bury='', near=sorted({m, f, *near})); V.note(s, 'stillborn', sorted({m, f, *near}), who=c, by=m, why=x['why'])
    if not gone:
        q['weak'] = t + dict(ok=3, weak=5, crit=9)[x['mom']]; V.load_add(s, m, dict(ok=-50, weak=-10, crit=60)[x['mom']]); s['bed'][m] = dict(t=t, risk=x['fever'], crit=int(x['mom'] == 'crit'), fever=0, cared=-1); life(s, m, 'lost' if x['dead'] else 'child', who=c)
    if f in s['people']:
        if not x['dead']: V.load_add(s, f, -60); s['rel'][f + '>' + c] = [80, 90]; s['rel'][c + '>' + f] = [60, 90]
        life(s, f, 'lost' if x['dead'] else 'child', who=c)
    if by:
        if not gone: V.rel_add(s, m, by, 12 if not x['dead'] else 2, 12 if not x['dead'] else 4); V.remember(s, m, by, 'birth')
        V.learn(s, by, 'care'); life(s, by, 'caught' if not x['dead'] else 'tried', who=c, m=m)
        if gone or x['dead']: V.load_add(s, by, 90 if gone else 45)
    for p in z['wth']:
        if not gone: V.rel_add(s, m, p, 6, 8)
    if s['ctrl'] == m: s['slots'] = 0
    elif s['ctrl'] in near: s['slots'] = max(0, s['slots'] - 1)
    if x['dead'] and c: grieve(s, c, [(m, 210, 12), (f, 140, 10)])
    if gone: pass_on(s, m, x['mwhy'], c)
    return c


# ---------- 離開 ----------
def mourn(s, p, who, n, k):
    if p in s['people'] and not tiny(s, p): s['mourn'][p] = dict(who=who, till=s['t'] + n, n=k)
def grieve(s, g, l):
    """失去他的人，心裡有多重。最近的那個人最重，體貼的人多一點。"""
    for p, a, k in l:
        if p in s['people'] and not tiny(s, p): V.load_add(s, p, a + V.temper(s, p, 'care') // 2); mourn(s, p, g, 12 if a >= 140 else 6, k)
def pass_on(s, p, why, c=''):
    """一個有名字的人過世。他留下的職務、約定、謀劃與關係，當場都要有交代。"""
    t = s['t']; q = s['people'][p]; w = meta(s, p); home = q['home']; baby = q.get('baby'); mate = V.spouse(s, p); l = []
    for o in sorted(s['people']):
        if o == p or tiny(s, o): continue
        r = V.rel(s, o, p)[0]; z = V.tie(s, o, p)
        if baby and o in (baby['m'], baby['f']): l.append((o, 240 if o == baby['m'] else 180, 12))
        elif z == 'spouse': l.append((o, 320, 14))
        elif p in parents(s, o) or o in parents(s, p): l.append((o, 260, 12))
        elif kin(s, o, p): l.append((o, 150, 8))
        elif z in ('friend', 'lover'): l.append((o, 140, 8))
        elif r >= 60: l.append((o, 70, 4))
        elif not baby and s['people'][o]['home'] == home: V.load_add(s, o, 12)
    near = sorted({x[0] for x in l}); s['gone'][p] = dict(t=t, why=why, age=q['age'], home=home, dna=q['dna'], born=q['born'], life=q['life'], days=(t - baby['t'] + 1) if baby else 0, m=w.get('mother', ''), f=w.get('father', ''), by=mate if mate not in ('', 'gone') else '', bury='', near=near)
    del s['people'][p]; x = s['vill'][home]; k = 'kids' if q['age'] < 15 else 'elders' if q['age'] >= 60 else 'adults'; x[k] -= 1; x['dead'] += 1; V.bump(s, 'named_deaths')
    for i in sorted(s['policies']):
        if s['policies'][i]['ex'] == p and s['policies'][i]['lv']: s['policies'][i]['lv'] = 0; s['policies'][i]['code'] = 'EXECUTOR_GONE'; V.note(s, 'ex-gone', [s['policies'][i]['owner']], pid=i, who=p)
    for k, f in (('drafts', lambda z: z['who'] == p), ('ev', lambda z: p in (z['who'], z['by'])), ('schemes', lambda z: p in (z['who'], z['to']))):
        for i in [i for i in s[k] if f(s[k][i])]: del s[k][i]
    for k, d in (('hooks', '>'), ('ties', '|')):
        for i in [i for i in s[k] if p in i.split(d)]: del s[k][i]
    s['try'] = [z for z in s['try'] if p not in z.split('|')]; s['mourn'].pop(p, None); s['bed'].pop(p, None)
    for i in [i for i in s['preg'] if s['preg'][i]['m'] == p]: del s['preg'][i]
    for i in s['preg']: P = s['preg'][i]; P['know'] = [o for o in P['know'] if o != p]; P['plan'] = '' if P['plan'] == p else P['plan']
    for z in s['labor'].values(): z['by'] = '' if z['by'] == p else z['by']; z['wth'] = [o for o in z['wth'] if o != p]
    for o in sorted(s['offices']):
        if s['offices'][o] == p: V.replace(s, o, '')
    V.note(s, 'dead', '*', who=p, why=why, c=c); grieve(s, p, l)
    if p == s['ctrl']: s['ctrl'] = 'observer'; s['over'] = p; s['slots'] = 0
def heirs(s): return [p for p in ('mate', 'me', 'shen-he', 'ye-lan', 'lu-yuan') if p in s['people'] and p != s['over']] if s['over'] else []


def childbed(s):
    """生完以後的幾旬：會不會發燒，撐不撐得過去。"""
    t = s['t']; E = era(s)
    for m in sorted(s['bed']):
        z = s['bed'][m]; q = s['people'][m]; i = t - z['t']; f = [p for p in sorted(s['people']) if p != m and V.grown(s, p) and s['people'][p]['home'] == q['home'] and (kin(s, m, p) or V.tie(s, m, p) in ('spouse', 'lover'))]
        if z['fever']:
            if z['cared'] < t and any(p != s['ctrl'] for p in f) and V.roll(s, 100, 'watch', m, t) < 70: z['cared'] = t
            if V.roll(s, 100, 'fever', m, t) < V.clamp((E['fever'] if z['fever'] == 1 else E['fever'] // 3) - (9 if z['cared'] == t else 0) - (q['vig'] - 50) // 5 + (8 if z['crit'] else 0), 3, 80) and s['era']['die']: pass_on(s, m, 'fever'); continue
            z['fever'] += 1
            if z['fever'] > 2: del s['bed'][m]; q['weak'] = max(q['weak'], t + 4); V.note(s, 'fever-well', sorted({m, *f}), who=m)
        elif i == 0 and V.roll(s, 1000, 'bed', m, t) < z['risk']: z['fever'] = 1; V.load_add(s, m, 60); V.note(s, 'fever', sorted({m, *f}), who=m)
        elif z['crit'] and i == 0 and V.roll(s, 100, 'pale', m, t) < 7 and s['era']['die']: pass_on(s, m, 'weak')
        elif i >= 1: del s['bed'][m]
def farewells(s):
    """沒有人出面，家人也會把他安葬。"""
    for g in sorted(s['gone']):
        z = s['gone'][g]
        if not z['bury'] and s['t'] - z['t'] >= 2: rest_in(s, g, 'plain', '')
    for p in [p for p in sorted(s['mourn']) if s['mourn'][p]['till'] <= s['t']]: del s['mourn'][p]
def rest_in(s, g, k, by):
    z = s['gone'][g]; z['bury'] = k
    for p in sorted(s['mourn']):
        if s['mourn'][p]['who'] == g: s['mourn'][p]['n'] = s['mourn'][p]['n'] * (45 if k == 'full' else 75) // 100; V.load_add(s, p, -90 if k == 'full' else -40)
        if by and p != by and s['mourn'][p]['who'] == g: V.rel_add(s, p, by, 6, 8)
    V.note(s, 'buried', '*' if g in V.W['people'] or g in ('me', 'mate') else z['near'], who=g, by=by, how=k)


# ---------- 新生兒：每一旬都算數 ----------
def guard(s, c):
    """誰在養這個孩子：母親、父親、家裡的長輩，都不在了就由村裡最會照顧人的成年人接手。"""
    b = s['people'][c]['baby']; home = s['people'][c]['home']
    for p in (b['m'], b['f']):
        if p in s['people']: return p
    l = [p for p in sorted(s['people']) if V.grown(s, p) and s['people'][p]['home'] == home]; a = [p for p in l if kin(s, p, c)]
    return max(a or l, key=lambda p: (V.skill(s, p, 'care') + V.temper(s, p, 'care'), p))
def risk_of(s, c, i, feed):
    """這一旬撐不過去的機會（千分之幾）與原因。"""
    q = s['people'][c]; b = q['baby']; E = era(s); cold = 0 if b['wrap'] else (4, 6, 12)[V.season(s['t'])]; thin = max(0, 2500 - b['w']) // 14 + max(0, 37 - b['g']) * 9 + max(0, 42 - q['vig']); hand = 30 if feed == 'gruel' else 6 if feed == 'aunt' else 0
    if i <= 3: return ((20 + thin + cold + hand) // (1, 2, 3)[i - 1] + (40 if b['ill'] else 0)) * E['sick'] // 100, 'small' if thin >= 30 else 'ill'
    if b['ill']: return (26 + max(0, 55 - q['vig']) + hand * 2) * E['sick'] // 100, 'milk' if feed == 'gruel' else 'ill'
    return (1 + hand // 5 + max(0, 30 - q['vig']) // 2) * E['sick'] // 100, 'milk' if feed == 'gruel' else 'ill'
def infants(s):
    t = s['t']; E = era(s)
    for c in sorted(s['people']):
        q = s['people'][c]
        if 'baby' not in q: continue
        b = q['baby']; m, f = guard(s, c), b['f']; M = s['people'][m]; i = t - b['t'] + 1; own = store(s, m); home = q['home']; x = s['vill'][home]; e = G.express(G.decode(q['dna'])); mine = s['ctrl'] in (b['m'], f, m); mum = b['m'] in s['people']; dad = f in s['people'] and s['people'][f]['home'] == home and f != m
        if not mum and b['feed'] == 'milk': b['feed'] = 'aunt'
        if b['night'] == 'turns' and not dad: b['night'] = 'mother'
        if not mine: b['feed'] = 'milk' if mum else 'aunt'; b['night'] = 'turns' if dad else 'elder' if elder(s, m) else 'mother'
        feed = b['feed']
        if feed == 'aunt' and not V.move(s, own, '#wage', 'cash', 1): feed = 'gruel'
        if feed == 'gruel': V.move(s, own, '#eat', 'grain', 1)
        milk = V.clamp(100 - (35 if fare(s, m) == 0 else 15 if fare(s, m) == 1 else 0) - (20 if M['load'] >= 700 else 8 if M['load'] >= 400 else 0) - (15 if M['weak'] - t > 4 else 0) - (20 if m in s['bed'] and s['bed'][m]['fever'] else 0), 30, 100) if feed == 'milk' else 88 if feed == 'aunt' else 55
        if i == 1: b['w'] = b['w'] * (98 + (milk - 70) // 10) // 100
        else: g = next(z[1] for z in T['grow'] if i <= z[0]); b['w'] += g * milk // 100 * (80 + q['vig'] // 4) // 100 * (3 if b['ill'] or b['tet'] == 2 else 10) // 10
        b['wl'].append(b['w']); top = max(b['bond'], key=lambda p: (b['bond'][p], p))
        q['vig'] = V.clamp(q['vig'] + ((2 if milk >= 80 and q['vig'] < 80 else 0) if milk >= 60 else -3) + (1 if b['bond'][top] >= 40 and q['vig'] < 88 else 0) - (6 if b['ill'] else 0), 5, 98)
        if s['era']['die']:
            if b['tet'] == 2:
                if V.roll(s, 100, 'tet', c, t) < E['tet']: pass_on(s, c, 'tet'); continue
                b['tet'] = 0; V.note(s, 'baby-well', sorted({m, *([f] if f in s['people'] else [])}), who=c)
            z, why = risk_of(s, c, i, feed)
            if V.roll(s, 1000, 'last', c, t) < z: pass_on(s, c, why); continue
        if b['tet'] == 1: b['tet'] = 2 if s['era']['die'] else 0; V.note(s, 'baby-tet', sorted({m, *([f] if f in s['people'] else [])}), who=c) if b['tet'] else None
        if b['ill']:
            b['ill'] -= 1
            if not mine and s['acc'][home]['med'] and V.roll(s, 100, 'cure', c, t) < 60: V.move(s, home, '#use', 'med', 1); b['ill'] = 0
            if not b['ill']: V.note(s, 'baby-well', [m, f], who=c)
        else:
            risk = V.clamp(12 - q['vig'] // 10 + (0, 3, 4)[V.season(t)] + (5 if x['health'] < 50 else 0) + (8 if x['wet'] or s['evac'] and home == 'B' else 0) + (10 if feed == 'gruel' else -3 if feed == 'milk' else 0) - (e['V08'] - 128) // 25, 1, 45)
            if i > 1 and b['tet'] != 2 and V.roll(s, 100, 'ill', c, t) < risk: b['ill'] = 3; V.note(s, 'baby-ill', [m, f], who=c); life(s, c, 'ill')
        n = max(0, 28 - i * 2 // 3) + (50 - b['nat'][1]) // 10 + (5 if b['ill'] else 0); old = elder(s, m) if b['night'] == 'elder' else ''; two = b['night'] == 'turns' and dad
        V.load_add(s, m, n // 3 if old else n // 2 if two else n)
        if old: V.load_add(s, old, n // 4); b['bond'][old] = min(100, b['bond'].get(old, 0) + 4)
        if two: V.load_add(s, f, n // 2); b['bond'][f] = min(100, b['bond'].get(f, 0) + 4)
        b['bond'][m] = min(100, b['bond'].get(m, 0) + (6 if feed == 'milk' or m != b['m'] else 3)); b['bond'] = {p: z for p, z in b['bond'].items() if p in s['people']}; top = max(b['bond'], key=lambda p: (b['bond'][p], p))
        late = max(0, 40 - b['g']) * 7 // 10 + (2 if q['vig'] < 35 else 0)
        for code, at, _ in T['mile']:
            if code not in b['mile'] and i >= max(1, at + late + (V.roll(s, 3, 'mile', c, code) - 1 if at > 3 and code != 'hundred' else 0)):
                b['mile'].append(code); life(s, c, code, who=top); V.note(s, 'mile', [p for p in (m, f, old) if p], who=c, code=code, by=top); V.load_add(s, m, -15)
                if f in s['people'] and f != m: V.load_add(s, f, -10)
        j = i % AXN; W = sorted(p for p in b['bond'] if V.grown(s, p)); tot = sum(b['bond'][p] for p in W); aim = sum(s['people'][p]['temper'][j] * b['bond'][p] for p in W) // max(1, tot); d = aim - q['temper'][j]; q['temper'][j] += V.clamp(d, -2, 2)


# ---------- 自己家 ----------
def eat_me(s):
    n = sum(1 for p in ('me', 'mate') if p in s['people'])
    if not n: return
    s['flags']['me_empty'] = int(V.move(s, 'me', '#eat', 'grain', n) < n)
    if s['flags']['me_empty']:
        V.bump(s, 'me_hungry'); V.note(s, 'hungry', [p for p in ('me', 'mate') if p in s['people']])
        for p in ('me', 'mate'):
            if p in s['people']: V.load_add(s, p, 60)
def earn(s, v, got):
    """自家的田，或村裡給的工錢。回傳要從村裡收成扣掉的份。"""
    cut = 0
    for p in ('me', 'mate'):
        if p not in s['people'] or s['people'][p]['home'] != v: continue
        j = job(s, p); V.move(s, v, 'me', 'grain', j.get('grain', 0)); V.move(s, '#craft', 'me', 'cash', j.get('cash', 0))
        if j.get('plot'): n = got // s['vill'][v]['plots'] * 6 // 10; cut += n; V.move(s, '#harvest', 'me', 'grain', n + (3 if p == ('me' if 'me' in s['people'] else 'mate') and V.flag(s, 'tend_me') and got else 0))
    if any(s['people'][p]['home'] == v for p in ('me', 'mate') if p in s['people']): s['flags']['tend_me'] = 0
    return cut
def tally(s):
    a = next((p for p in ('me', 'mate') if p in s['people']), '')
    if not a: return
    l = [V.tie(s, a, p) for p in sorted(s['people'])]; q = s['people'][a]; F = s['flags']; F['me_friend'] = sum(1 for k in l if k in ('friend', 'lover', 'spouse')); F['me_wed'] = int('spouse' in l); F['me_best'] = max(q['skill'])
    if q['load'] >= 700: F['me_broke'] = 1
def slots(s):
    """懷孕與坐月子的人，一旬做不了那麼多事。"""
    p = s['ctrl']; n = 3
    if p not in s['people']: return n
    if s['people'][p]['weak'] > s['t']: return 1 if s['people'][p]['weak'] - s['t'] > 2 else 2
    i = bearing(s, p)
    if i:
        k = s['t'] - s['preg'][i]['t0']
        if 3 <= k <= 8 and V.roll(s, 100, 'sick', i, s['t']) < 40: V.note(s, 'sick', [p], who=p); return 2
        if k >= 22: return 2
    return n


# ---------- 開局與創建 ----------
def fit(m):
    """檢查創建的人物。任何一項不合就整份退回。"""
    ok = lambda x: V.need(x, 'MADE')
    ok(type(m) is dict); num = lambda x, a, b: type(x) is int and a <= x <= b
    def body(q):
        ok(type(q) is dict and name_ok(q.get('name')) and q.get('sex') in ('f', 'm') and num(q.get('age'), 18, 80) and q.get('job') in T['jobs'])
        for k, a in (('temper', -100), ('skill', 0)): ok(type(q.get(k)) is list and len(q[k]) == 8 and all(num(x, a, 100) for x in q[k]))
        try: G.decode(q.get('dna'))
        except (ValueError, AttributeError, TypeError): ok(False)
    body(m); ok(m.get('home') in ('A', 'B') and m.get('likes') in ('', 'f', 'm', 'mf'))
    ok(type(m.get('path')) is list and len(m['path']) == 3 and all(type(k) is str and k in T['path'][i] for i, k in enumerate(m['path'])))
    b = m.get('born'); ok(type(b) is dict and all(type(b.get(k)) is str and b[k] in T['born'][k] for k in ('year', 'kind', 'by', 'place')) and num(b.get('se'), 0, 2))
    w = m.get('wish'); ok(type(w) is list and 1 <= len(w) <= 4 and len(set(map(str, w))) == len(w) and all(type(x) is str and x in T['wish'] for x in w))
    k = m.get('mate')
    if k is not None: body(k); ok(num(k.get('preg'), 0, 23) and (not k['preg'] or k['sex'] != m['sex']) and k['sex'] in m['likes'])
def grow(m):
    """基底加上三段成長，得到現在的性格與本事。"""
    te, sk, vig, why = list(m['temper']), list(m['skill']), 0, []
    for i, k in enumerate(m['path']):
        z = T['path'][i][k]; vig += z.get('vig', 0)
        for a, d in sorted(z['temper'].items()): te[V.AX[a]] = V.clamp(te[V.AX[a]] + d, -100, 100)
        for a, d in sorted(z['skill'].items()): sk[V.SKILL[a]] = V.clamp(sk[V.SKILL[a]] + d, 0, 100)
    return te, sk, vig
def settle(s, made):
    s['who'] = {}; s['preg'] = {}; s['labor'] = {}; s['try'] = []; s['gone'] = {}; s['mourn'] = {}; s['bed'] = {}; s['over'] = ''; ei, die = EK.index(s['era']['k']), s['era']['die']; V.set_tie(s, 'bob', 'luo-zhi', 'spouse')
    for p in sorted(V.W['people']):
        c = V.W['people'][p]; q = s['people'][p]; mo = c.get('mother'); q['born'], q['vig'] = past(s['seed'], p, G.decode(q['dna']), G.decode(s['people'][mo]['dna']) if mo in s['people'] else G.decode(q['dna']), c['sex'], c['age'], None, ei, die, int(mo in s['people'])); q['life'] = []; q['weak'] = 0
    if made:
        fit(made); s['acc']['me'] = dict(grain=22 + (8 if made['mate'] else 0), cash=10, mat=0, med=0)
        for p, m in (('me', made), ('mate', made['mate'])):
            if not m: continue
            te, sk, dv = grow(made) if p == 'me' else (list(m['temper']), list(m['skill']), 0); g = G.decode(m['dna']); b, v = past(s['seed'], p, g, g, m['sex'], m['age'], made['born'] if p == 'me' else None, ei, die)
            s['people'][p] = dict(home=made['home'], age=m['age'], temper=te, skill=sk, load=200, brk=0, hab=[], dna=m['dna'], traits=V.traits(g), born=b, vig=V.clamp(v + dv, 10, 95), life=[[0, 'path', dict(n=i, k=k)] for i, k in enumerate(made['path'])] if p == 'me' else [], weak=0)
            s['who'][p] = dict(name=m['name'], sex=m['sex'], job=T['jobs'][m['job']]['name'], jk=m['job'], mother='', father='', likes=made['likes'] if p == 'me' else made['sex'], playable=int(p == 'me'), **(dict(wish=list(m['wish'])) if p == 'me' else {}))
        for p in sorted(V.W['people']):
            if s['people'][p]['home'] == made['home'] and s['people'][p]['age'] >= 3: s['rel'][p + '>me'] = [25, 45]; s['rel']['me>' + p] = [25, 45]
        if made['mate']:
            V.set_tie(s, 'me', 'mate', 'spouse'); s['rel']['me>mate'] = [85, 80]; s['rel']['mate>me'] = [85, 80]
            if made['mate']['preg']: m = 'me' if made['sex'] == 'f' else 'mate'; i = conceive(s, m, 'mate' if m == 'me' else 'me', -made['mate']['preg'], 0); s['preg'][i]['know'] = ['mate', 'me'] if made['mate']['preg'] >= 3 else []
    for z in T['start']: i = conceive(s, z['m'], z['f'], z['t0'], z['par']); s['preg'][i]['know'] = sorted([z['m'], z['f'], 'he-an'])


# ---------- 指令 ----------
def child_of(s, a, me): c = a.get('to'); V.need(type(c) is str and c in s['people'] and 'baby' in s['people'][c], 'BAD_ARGS'); return c
def carried(s, a): i = a.get('id'); V.need(type(i) is str and i in s['preg'], 'STALE'); return s['preg'][i]
def pair(s, me, p):
    """能不能一起要孩子。"""
    if p not in s['people'] or p == me or V.tie(s, me, p) not in ('lover', 'spouse'): return 'NOT_CLOSE'
    if not (V.grown(s, me) and V.grown(s, p)): return 'UNDERAGE'
    if {sex(s, me), sex(s, p)} != {'f', 'm'}: return 'NO_PAIR'
    m = me if sex(s, me) == 'f' else p
    if s['people'][m]['age'] > 44: return 'TOO_OLD'
    if bearing(s, m) or '|'.join(sorted((me, p))) in s['try']: return 'GOAL_MET'
    c = newborn(s, m)
    if c and s['t'] - s['people'][c]['baby']['t'] < 9: return 'TOO_SOON'
    if s['t'] - s['cool'].get('family:' + '|'.join(sorted((me, p))), -9) < 4: return 'TOO_SOON'
    return ''
def willing(s, me, p): return V.clamp(45 + V.temper(s, p, 'care') // 3 + (V.rel(s, p, me)[1] - 50) // 2 - s['people'][p]['load'] // 20 - (30 if fare(s, p) == 0 else 12 if fare(s, p) == 1 else 0), 5, 95)
def op_family(s, me, a):
    p = a.get('to'); V.need(type(p) is str, 'BAD_ARGS'); e = pair(s, me, p); V.need(not e, e); z = '|'.join(sorted((me, p))); ok = V.roll(s, 100, 'family', z, s['t']) < willing(s, me, p)
    if ok: s['try'] = sorted(s['try'] + [z])
    else: s['cool']['family:' + z] = s['t']
    V.note(s, 'family' if ok else 'family-no', [me, p], who=p, by=me); return dict(ok=int(ok))
def op_family_off(s, me, a): z = '|'.join(sorted((me, str(a.get('to'))))); V.need(z in s['try'], 'STALE'); s['try'].remove(z); return {}
def op_tell_preg(s, me, a):
    P = carried(s, a); p = V.person(s, a.get('to'), me); V.need(P['m'] == me and me in P['know'], 'NO_AUTHORITY'); V.need(p not in P['know'], 'STALE'); know(s, P, p); V.rel_add(s, p, me, 4, 6); V.load_add(s, me, -25 if p == P['f'] or V.rel(s, me, p)[0] >= 50 else -5); V.note(s, 'preg-told', [me, p], who=p, by=me); return {}
def op_prenatal(s, me, a):
    P = carried(s, a); m = P['m']; V.need(me in P['know'], 'STALE'); h = [p for p in helpers(s, m) if V.skill(s, p, 'care') >= 40]; V.need(h, 'NO_HELPER'); V.need(s['cool'].get('chk:' + a['id'], -9) < s['t'] - 1, 'TOO_SOON'); s['cool']['chk:' + a['id']] = s['t']; by = h[0]; P['chk'] += 1; know(s, P, by); V.load_add(s, m, -25); ok = 0
    if s['t'] - P['t0'] >= 20 and P['pos'] != 'ok': ok = int(V.roll(s, 100, 'turn', a['id'], s['t']) < (V.skill(s, by, 'care') if P['pos'] == 'back' else V.skill(s, by, 'care') - 25)); P['pos'] = 'ok' if ok else P['pos']
    V.note(s, 'prenatal', [me, m, by], who=by, by=m, turned=ok); return {}
def op_nourish(s, me, a):
    P = carried(s, a); V.need(me in P['know'], 'STALE'); V.need(P['fed'] != s['t'], 'TOO_SOON'); c = V.purse(me) or (s['people'][me]['home'] if V.holder(s, s['people'][me]['home']) == me else ''); V.need(c and s['acc'][c]['grain'] >= 2, 'LACK'); V.move(s, c, '#eat', 'grain', 2); P['fed'] = s['t']
    if me != P['m']: V.rel_add(s, P['m'], me, 3, 4)
    V.note(s, 'nourish', [me, P['m']], who=P['m'], by=me); return {}
def op_ease(s, me, a): P = carried(s, a); V.need(me in (P['m'], P['f']) and me in P['know'], 'NO_AUTHORITY'); V.need(a.get('on') in (0, 1) and type(a.get('on')) is int, 'BAD_ARGS'); P['ease'] = a['on']; return {}
def op_plan_birth(s, me, a):
    P = carried(s, a); V.need(me in (P['m'], P['f']) and me in P['know'], 'NO_AUTHORITY'); p = a.get('by'); V.need(type(p) is str and p in helpers(s, P['m']), 'NO_HELPER'); V.need(V.rel(s, p, me)[1] >= 25 or p == me, 'TOO_FAR'); P['plan'] = p; know(s, P, p); V.note(s, 'plan', [me, P['m'], p], who=p, by=me); return {}
def op_labor(s, me, a):
    i = a.get('id'); V.need(type(i) is str and i in s['labor'] and there(s, i, me), 'STALE'); k = a.get('k'); x = s['labor'][i]['x']
    if k == 'name':
        V.need(x['st'] == 'name', 'BAD_ARGS'); n = a.get('name'); free = x['dead'] or x['mom'] == 'dead' and me == s['labor'][i]['m']; V.need(name_ok(n) or free and n == '', 'BAD_NAME')
        if not n and not x['dead']: n = fresh(s, i)
        return dict(child=deliver(s, i, n))
    V.need(type(k) is str and x['st'] != 'name', 'BAD_ARGS'); k = advice(s, i) if k == 'auto' else k; turn(s, i, k); return dict(k=k)
def op_prepare(s, me, a):
    """備產：趁還走得動，把要用的東西準備好。一旬最多備兩樣。"""
    P = carried(s, a); k = a.get('k'); V.need(me in (P['m'], P['f']) and me in P['know'], 'NO_AUTHORITY'); V.need(type(k) is str and k in era(s)['tools'], 'BAD_ARGS'); V.need(k not in P['kit'], 'STALE'); n = P['did'][1] if P['did'][0] == s['t'] else 0; V.need(n < 2, 'TOO_SOON'); c = V.purse(me); cost = T['tools'][k][2].get('cash', 0)
    if cost: V.need(c and s['acc'][c]['cash'] >= cost, 'LACK'); V.move(s, c, '#kit', 'cash', cost)
    P['kit'] = sorted(P['kit'] + [k]); P['did'] = [s['t'], n + 1]; V.note(s, 'prepare', sorted({me, P['m']}), tool=k, by=me); return {}
def op_tend_ill(s, me, a):
    m = V.person(s, a.get('to'), me); V.need(m in s['bed'] and s['bed'][m]['fever'], 'NOT_NEEDED'); V.need(reach(s, me, m) and (kin(s, me, m) or V.tie(s, me, m) or V.rel(s, m, me)[0] >= 30 or V.skill(s, me, 'care') >= 50), 'TOO_FAR'); z = s['bed'][m]; V.need(z['cared'] < s['t'], 'TOO_SOON'); z['cared'] = s['t']; h = s['people'][m]['home']
    if s['acc'][h]['med'] and V.move(s, h, '#use', 'med', 1): s['people'][m]['vig'] = min(95, s['people'][m]['vig'] + era(s)['herb'] // 3)
    V.rel_add(s, m, me, 8, 10); V.learn(s, me, 'care'); V.note(s, 'tended', [me, m], who=m, by=me); return {}
def op_bury(s, me, a):
    g, k = a.get('id'), a.get('k'); V.need(type(g) is str and g in s['gone'] and type(k) is str and k in T['bury'], 'BAD_ARGS'); z = s['gone'][g]; V.need(me in z['near'], 'NO_AUTHORITY'); V.need(not z['bury'], 'STALE'); c = V.purse(me); K = T['bury'][k][2]; V.need(not K or c and all(s['acc'][c][i] >= n for i, n in K.items()), 'LACK')
    for i in sorted(K): V.move(s, c, '#eat' if i == 'grain' else '#craft', i, K[i])
    rest_in(s, g, k, me); return {}
def op_hold(s, me, a):
    c = child_of(s, a, me); b = s['people'][c]['baby']; own = me in (b['m'], b['f']); V.need(own or kin(s, me, c) or V.rel(s, guard(s, c), me)[0] >= 30, 'TOO_FAR'); V.need(s['cool'].get(f'hold:{me}:{c}', -9) < s['t'], 'TOO_SOON'); s['cool'][f'hold:{me}:{c}'] = s['t']
    b['bond'][me] = min(100, b['bond'].get(me, 0) + (12 if own else 8)); b['nat'][1] = min(100, b['nat'][1] + 1); V.load_add(s, me, -26); r = V.rel(s, me, c); s['rel'][me + '>' + c] = [min(100, r[0] + 6), min(100, r[1] + 2)]; V.learn(s, me, 'care'); V.note(s, 'hold', [me], who=c); return {}
def op_care_plan(s, me, a):
    c = child_of(s, a, me); b = s['people'][c]['baby']; V.need(me in (b['m'], b['f'], guard(s, c)), 'NO_AUTHORITY'); f, n = a.get('feed', b['feed']), a.get('night', b['night']); V.need(type(f) is str and type(n) is str and f in T['feed'] and n in T['night'], 'BAD_ARGS'); V.need(f != 'milk' or b['m'] in s['people'], 'NO_MILK')
    V.need(n != 'turns' or b['m'] in s['people'] and b['f'] in s['people'] and s['people'][b['f']]['home'] == s['people'][c]['home'], 'NO_ELDER'); V.need(n != 'elder' or elder(s, guard(s, c)), 'NO_ELDER'); b['feed'], b['night'] = f, n; return {}
def op_visit(s, me, a):
    c = child_of(s, a, me); q = s['people'][c]; b = q['baby']; V.need(me in (b['m'], b['f']) or me == guard(s, c) or kin(s, me, c) or V.skill(s, me, 'care') >= 50, 'NO_AUTHORITY'); V.need(b['tet'] != 2, 'NO_CURE'); V.need(b['ill'], 'NOT_NEEDED'); h = [p for p in helpers(s, guard(s, c)) if V.skill(s, p, 'care') >= 40]; V.need(h, 'NO_HELPER'); V.need(s['acc'][q['home']]['med'] >= 1, 'LACK')
    V.move(s, q['home'], '#use', 'med', 1); b['ill'] = 0; q['vig'] = min(98, q['vig'] + 5); V.note(s, 'baby-well', [me, b['m'], b['f']], who=c); return {}


# ---------- 看得到的 ----------
def level(x, *cut): return sum(1 for c in cut if x >= c)
def look(s, who, out):
    """加進 view()。肚子裡的孩子是男是女、長什麼樣，生出來以前誰都不知道。"""
    t = s['t']; obs = who not in s['people']; out['folk'] = {p: {k: z[k] for k in ('name', 'sex', 'job', 'mother', 'father')} for p, z in s['who'].items()}; out['preg'] = {}; out['labor'] = {}; out['era'] = dict(s['era']); out['bed'] = {}; out['mourn'] = {}; out['over'] = s['over']; out['heirs'] = heirs(s)
    out['gone'] = {g: {k: z[k] for k in z if k not in ('born', 'life', 'near') or who in z['near'] or s['over'] == g} for g, z in s['gone'].items() if z['why'] not in ('still', 'breath') or who in z['near'] or s['over'] in z['near']}
    if obs: return
    for i in sorted(s['preg']):
        P = s['preg'][i]; k = t - P['t0']
        if i in s['labor']: continue
        if who not in P['know']:
            if k >= 14: out['preg'][i] = dict(m=P['m'], big=level(k, 14, 20, 24))
            continue
        a = (V.roll(s, 5, 'guess', i) - 2, V.roll(s, 3, 'guess', i) - 1, 0)[min(2, P['chk'])]; own = who in (P['m'], P['f'])
        out['preg'][i] = dict(m=P['m'], f=P['f'], g=weeks(k) + a, left=max(0, T['term'] - k - a), big=level(k, 14, 20, 24), chk=P['chk'], sure=int(P['chk'] >= 2), own=int(own), fed=int(P['fed'] == t), ease=P['ease'], plan=P['plan'], know=list(P['know']), nut=level(nut(P), 70, 90), strain=level(P['strain'], 30, 60), quick=int(k >= 12), pos=P['pos'] if P['chk'] and k >= 20 else '', helpers=[[p, V.skill(s, p, 'care') // 10 * 10] for p in helpers(s, P['m'])[:5]] if own else [],
            swell=int(P['tox'] and k >= 18), still=int(P['dead'] >= 0), kit=list(P['kit']), left2=2 - (P['did'][1] if P['did'][0] == t else 0))
    i = waiting(s, who)
    if i:
        z = s['labor'][i]; x = z['x']; c = x['care']
        born = x['st'] in ('first', 'cut', 'after', 'name') and not x['inside']; out['labor'] = dict(id=i, m=z['m'], f=z['f'], by=z['by'], wth=list(z['wth']), st=x['st'], hrs=x['hrs'], h=(x['h0'] + x['hrs']) % 24, opts=lab_opts(x), seen=x['seen'], dil=x['dil'] // 10 * 10 if c >= 50 or x['seen'] else -1, desc=x['desc'] // 20 * 20, pw=level(x['pw'], 20, 40, 60, 80), baby=level(x['baby'], 40, 65) if x['seen'] else -1, bleed=level(x['bleed'], 28, 55) if x['st'] in ('after', 'name') else -1, pos=x['pos'] if x['seen'] else '', breath=(cry_word(cry(x['b'])) if not x['dead'] else 0) if born else -1, water=x['water'], g=x['g'], log=[list(l) for l in x['log']], names=list(T['names'][x['sex']]) if x['st'] == 'name' and born else [], sex=x['sex'] if born else '', w=x['w'] if born else 0, kit=list(x['kit']), hard=x['hard'], held=int(x['held'] and x['st'] == 'after' and x['r'] > 0), dead=int(x['dead'] and (x['seen'] or born or x['mom'] == 'dead')), mom=x['mom'], cut=x['cut'], swell=int(x['tox'] > 0), inside=x['inside'],
            care=c // 10 * 10, soup=int(s['acc'][store(s, z['m'])]['grain'] >= 1), med=int(s['acc'][s['people'][z['m']]['home']]['med'] >= 1 or 'herb' in x['kit'] or 'ergot' in x['kit']), dna=s['preg'][i]['dna'] if born else '')
    for p in out['people']:
        d = out['people'][p]; q = s['people'][p]; near = p == who or kin(s, who, p) or V.rel(s, who, p)[0] >= 40
        if near: d['born'] = q['born']; d['life'] = [list(l) for l in q['life']]; d['vig'] = q['vig'] if p == who else q['vig'] // 10 * 10
        if q['weak'] > t and (near or q['home'] == s['people'][who]['home']): d['weak'] = q['weak'] - t
        if p in s['bed'] and (near or q['home'] == s['people'][who]['home']): d['bed'] = dict(fever=s['bed'][p]['fever'], cared=int(s['bed'][p]['cared'] == t))
        if p in s['mourn'] and (near or q['home'] == s['people'][who]['home']): d['mourn'] = s['mourn'][p]['who']
        if 'baby' in q:
            b = q['baby']; g = guard(s, p); d['young'] = t - b['t']
            for k in ('temper', 'skill', 'load', 'trust', 'back', 'mem'): d.pop(k, None)
            if who in (b['m'], b['f']) or near or V.rel(s, g, who)[1] >= 40: d['baby'] = dict(w=b['w'], wl=list(b['wl']), feed=b['feed'], night=b['night'], ill=b['ill'], mile=list(b['mile']), nat=[level(z, 34, 67) for z in b['nat']], bond=dict(b['bond']), mine=int(who in (b['m'], b['f'], g)), elder=elder(s, g), guard=g, tet=int(b['tet'] == 2), mum=int(b['m'] in s['people']), vig=level(q['vig'], 30, 60))
    p = next((q for q in sorted(s['people']) if V.tie(s, who, q) in ('spouse', 'lover')), '')
    out['fam'] = dict(to=p, no=pair(s, who, p), pct=willing(s, who, p), on=int('|'.join(sorted((who, p))) in s['try'])) if p else {}


V.COST.update(COST)
V.OPS.update({k[3:]: f for k, f in list(globals().items()) if k.startswith('op_')})

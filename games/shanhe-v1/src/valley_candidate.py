"""河谷一年：人物、委託、事件的遊戲核心。獨立候選，全整數、可重播，不接物理核心。

規則：所有改動都走 do() 或 step()；資源只用 move() 搬；畫面只能讀 view()。
JavaScript 版 web/core.js 逐函式對應，tests/test_valley.py 比對兩邊狀態雜湊。
"""
import copy, hashlib, json, pathlib
from src import genome_candidate as G

BASE = pathlib.Path(__file__).resolve().parent.parent / 'content' / 'valley'
W = json.loads((BASE / 'world.json').read_text('utf-8'))
EV = json.loads((BASE / 'events.json').read_text('utf-8'))
BD = json.loads((BASE / 'bonds.json').read_text('utf-8'))
ITEMS = ('grain', 'cash', 'mat', 'med')
END = 36
COST = dict(talk=1, tell=1, rest=1, volunteer=1, tend=1, petition=1, sign=1, sell_home=0, haul=1, imp=0, repay=0,
            project=1, cancel=0, focus=1, gate=1, place=1, pact_offer=1, pact_answer=1, offer=1, accept=1, withdraw=0,
            dispatch=0, lend=1, buy=1, audit=1, answer=1, evac=1, disclose=1, mend=1, policy=1, level=0, stop=0,
            draft_ok=0, draft_no=0, choose=0,
            plot=1, drop=0, gift=1, reconcile=1, favor=1, propose=1, hearth=1, teach=1, praise=1, scold=1, appoint=1, blackmail=1, expose=1,
            feast=2, cope=1, quit=0)
# 委託只能呼叫這些；其餘一律要本人決定
POLICY_OPS = ('offer', 'accept', 'buy', 'gate', 'project', 'mend', 'answer')
SECRET = ('private-canal', 'book-grain', 'book-cash', 'double-promise', 'levee-flaw', 'stash', 'bob-debt', 'gauge-forged')
SKILL = dict(farm=0, build=1, trade=2, govern=3, talk=4, study=5, care=6, guard=7)
AX = {a: i for i, a in enumerate(W['axes'])}


class Rejected(ValueError):
    pass


def canonical(x): return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(',', ':'), allow_nan=False)
def digest(x): return hashlib.sha256(canonical(x).encode()).hexdigest()
def roll(s, mod, *parts): return int.from_bytes(hashlib.sha256('|'.join([s['seed'], *map(str, parts)]).encode()).digest()[:4], 'big') % mod
def clamp(x, a, b): return max(a, min(b, x))
def need(ok, code):
    if not ok: raise Rejected(code)


# ---------- 開局 ----------
def genesis(seed='river-valley-1', ctrl='shen-he', looks=None, made=None, era=None):
    looks = looks or {}; era = L.fit_era(era)
    s = dict(v=0, seed=seed, t=0, n=0, ctrl=ctrl, slots=3, flow=0, gateA=999, road=0, alarm=0, water=0, debt=60,
             acc=copy.deepcopy(W['acc']), ext={i: 0 for i in ITEMS}, book=copy.deepcopy(W['book']), vill={}, people={},
             offices=dict(W['offices']), rel=copy.deepcopy(W['rel']), facts=copy.deepcopy(W['facts']), mem={}, flags=dict(private=1),
             contracts={}, orders={}, projects={}, petitions={}, signs=[], policies={}, drafts={}, plog=[], log=[], ev={},
             seen={}, evac={}, ties={}, hooks={}, schemes={}, cool={}, asked=[], pact=dict(st='NONE', by='', to='', share=50, help=0, t=0), era=era)
    for k in ('A', 'B'):
        s['vill'][k] = dict(W['vill'][k], focus='farm', place='self', wet=0, hist=[], neck='water', green=60, take=0, short=0, hungry=0, pop0=0, **{'born': 0, 'dead': 0, 'left': 0})
        s['vill'][k]['pop0'] = pop(s['vill'][k])
    for p in sorted(W['people']):
        c = W['people'][p]
        s['people'][p] = dict(home=c['home'], age=c['age'], temper=list(c['temper']), skill=list(c['skill']), load=200, brk=0, hab=[], dna=G.encode(genome(seed, p, looks)), traits=traits(genome(seed, p, looks)))
    L.settle(s, made); need(ctrl == 'observer' or ctrl in s['people'], 'BAD_ARGS')
    s['floodAt'] = 17 + roll(s, 3, 'flood')
    s['flow'] = flow_at(s, 0)
    s['init'] = totals(s)
    note(s, 'start', '*')
    events(s)
    check(s)
    return s


def genome(seed, p, looks=None):
    """自訂代碼優先；有父母者由父母遺傳；其餘由族群統計抽樣。"""
    c = W['people'].get(p, {}); looks = looks or {}
    if p in looks: return G.decode(looks[p])
    if c.get('mother'): return G.child(seed, 'born-' + p, genome(seed, c['mother'], looks), genome(seed, c['father'], looks))
    return G.founder(seed, p, W['pool'])


def traits(g):
    e = G.express(g)
    return [x[0] for x in W['traits'] if (e[x[2]] >= x[4] if x[3] == '>=' else e[x[2]] <= x[4])]
def has(s, p, x): return x in s['people'][p]['traits']


def flow_at(s, t): return W['flow'][t] * s['era'].get('sky', (100, 100))[t >= 12] // 100 + roll(s, 5, 'flow', t) - 2
def season(t): return min(2, t // 12)
def market(t): return (4, 3, 2)[season(t)]
def pop(v): return v['kids'] + v['adults'] + v['elders']
def totals(s): return {i: sum(a[i] for a in s['acc'].values()) - s['ext'][i] for i in ITEMS}


# ---------- 帳本與小工具 ----------
def move(s, a, b, item, q):
    """從 a 搬到 b。# 開頭是世界外部。數量不足時搬得動多少算多少，回傳實際數量。"""
    if a[0] != '#': q = min(q, s['acc'][a][item])
    q = max(0, q)
    if a[0] == '#': s['ext'][item] += q
    else: s['acc'][a][item] -= q
    if b[0] == '#': s['ext'][item] -= q
    else: s['acc'][b][item] += q
    return q


def nid(s, k): s['n'] += 1; return f"{k}{s['n']:03d}"
def flag(s, k): return s['flags'].get(k, 0)
def bump(s, k, d=1): s['flags'][k] = flag(s, k) + d
def rel(s, a, b): return s['rel'].get(a + '>' + b, [10, 35])
def rel_add(s, a, b, trust, close):
    if a == b: return
    r = rel(s, a, b); s['rel'][a + '>' + b] = [clamp(r[0] + close, 0, 100), clamp(r[1] + trust, 0, 100)]
def load_add(s, p, d):
    if p in s['people'] and s['people'][p]['age'] >= 3: s['people'][p]['load'] = clamp(s['people'][p]['load'] + d, 0, 1000)
def temper(s, p, a): return s['people'][p]['temper'][AX[a]]
def skill(s, p, k): return s['people'][p]['skill'][SKILL[k]]
def learn(s, p, k):
    i = SKILL[k]
    if p in s['people']: s['people'][p]['skill'][i] = min(100, s['people'][p]['skill'][i] + 1)
def knows(s, p, f): return p in s['facts'].get(f, [])
def tell(s, f, p):
    if not knows(s, p, f): s['facts'][f] = sorted(s['facts'].get(f, []) + [p])
def private_known(s, *ps):
    """私渠取走的水；只有知情的人算得進去。"""
    return max(0, flag(s, 'private')) if any(knows(s, p, 'private-canal') for p in ps) else 0
def remember(s, who, about, code): s['mem'].setdefault(who, []).append([s['t'], about, code])
def note(s, k, to, **d): s['log'].append(dict(t=s['t'], k=k, to=to, d=d))
def holder(s, v): return s['offices']['chief' + v]
def owner(s, acct): return holder(s, acct) if acct in ('A', 'B') else dict(shen='shen-he', lu='lu-yuan', ye='ye-lan', me='me' if 'me' in s['people'] else 'mate').get(acct, '')
def other(v): return 'B' if v == 'A' else 'A'
def active(s, v): return [k for k in sorted(s['projects']) if s['projects'][k]['v'] == v and s['projects'][k]['st'] == 'ACTIVE']


def seen_stock(s, v, item, who):
    """這個人眼中的庫存：不知道帳差的人只看得到帳面。"""
    true = s['acc'][v][item]
    d = s['book'].get(v, {}).get(item, 0)
    return true if knows(s, who, 'book-' + item) else true + d


def outlook(s, v, who, n):
    """以最近 n 旬最差的一次估算：每旬淨變化與還能撐幾旬。資料不足回傳 None。"""
    h = s['vill'][v]['hist'][-n:]
    if len(h) < n: return None
    eat = pop(s['vill'][v]) - (L.shen_n(s) if v == 'A' else 0) - L.house(s, v)
    net = min(h) - eat; g = seen_stock(s, v, 'grain', who)
    return dict(net=net, eat=eat, grain=g, last=99 if net >= 0 else g // -net)


# ---------- 指令 ----------
def do(s, who, op, a, via=''):
    """唯一的寫入口。via 為政策編號時不扣時段，但權限與資源檢查相同。"""
    need(op in COST and type(a) is dict, 'BAD_ARGS')
    need(who in s['people'], 'NO_AUTHORITY')
    if via: need(op in POLICY_OPS or op == 'evac_draft', 'ASK_HUMAN')
    cost = COST[op]
    if op == 'choose': cost = option(s, who, a)[1].get('slot', 0)
    if who == s['ctrl'] and not via and cost:
        need(s['slots'] > 0, 'NO_SLOT'); cost = min(cost, s['slots']) if cost == 9 else cost
        need(s['slots'] >= cost, 'NO_SLOT')
    r = OPS[op](s, who, a)
    if who == s['ctrl'] and not via and cost: s['slots'] -= cost; load_add(s, who, 18 * cost)
    return r


def chief_of(s, who, v):
    need(v in ('A', 'B'), 'BAD_ARGS'); need(holder(s, v) == who, 'NO_AUTHORITY')
def amount(x, hi=1000): need(type(x) is int and 1 <= x <= hi, 'BAD_ARGS'); return x
def person(s, p, me): need(type(p) is str and p in s['people'] and p != me, 'BAD_ARGS'); need(not L.tiny(s, p), 'TOO_YOUNG'); return p


def op_talk(s, me, a):
    p = person(s, a.get('to'), me); r = rel(s, p, me); easy = 4 if temper(s, p, 'social') >= 0 else 1
    rel_add(s, p, me, 3 + easy // 2, 6 + easy); rel_add(s, me, p, 2, 6); load_add(s, me, -24 if r[1] >= 60 else 0); learn(s, me, 'talk')
    got = ''
    for f in sorted(s['facts']):
        if knows(s, p, f) and not knows(s, me, f) and rel(s, p, me)[1] >= (60 if f in SECRET else 25) - (15 if L.job(s, me).get('skill') == 'study' else 0): got = f; break
    if got: tell(s, got, me); note(s, 'learn', [me], who=p, fact=got)
    else: note(s, 'talk', [me], who=p)
    return dict(fact=got)


def op_tell(s, me, a):
    p = person(s, a.get('to'), me); f = a.get('fact'); need(knows(s, me, f), 'BAD_ARGS'); need(not knows(s, p, f), 'STALE')
    ok = rel(s, p, me)[1] >= 30
    if ok: tell(s, f, p); rel_add(s, p, me, 4, 3)
    note(s, 'told' if ok else 'unheard', [me, p], who=p, by=me, fact=f)
    if ok and f == 'private-canal' and p == holder(s, 'A') and me == 'shen-he': s['flags']['canal_told'] = 1
    if ok and f in ('book-grain', 'book-cash') and p == s['ctrl']: pass
    return dict(ok=int(ok))


def op_rest(s, me, a): load_add(s, me, (-81 if has(s, me, 'T09') else -99 if has(s, me, 'T10') else -90) - (s['people'][me]['vig'] - 50) // 4); return {}


def op_volunteer(s, me, a):
    k = a.get('project'); need(k in s['projects'] and s['projects'][k]['st'] == 'ACTIVE', 'STALE')
    s['projects'][k]['done'] += (7 if has(s, me, 'T03') else 6) + (4 if L.job(s, me).get('op') == 'build' else 0); toil(s, me); learn(s, me, 'build'); rel_add(s, holder(s, s['projects'][k]['v']), me, 3, 2); finish(s, k); return {}


def toil(s, me):
    i = L.bearing(s, me)
    if i: s['preg'][i]['work'] += 1
def op_tend(s, me, a): k = 'tend' if me == 'shen-he' else 'tend_me'; need(me == 'shen-he' or L.job(s, me).get('plot'), 'NO_AUTHORITY'); need(not flag(s, k), 'STALE'); s['flags'][k] = 1; toil(s, me); learn(s, me, 'farm'); return {}


def op_petition(s, me, a):
    k = a.get('kind'); need(k in ('canal', 'clinic', 'levee', 'private'), 'BAD_ARGS'); v = s['people'][me]['home']
    if k == 'private': need(me == 'shen-he' and flag(s, 'private') > -1 and not flag(s, 'canal_clear'), 'STALE')
    need(not any(p['kind'] == k and p['v'] == v and p['st'] == 'OPEN' for p in s['petitions'].values()), 'STALE')
    petition(s, me, k, v); return {}
def petition(s, me, k, v):
    i = nid(s, 'q'); s['petitions'][i] = dict(by=me, kind=k, v=v, st='OPEN', t=s['t'])
    if k == 'private': tell(s, 'private-canal', holder(s, v))
    note(s, 'petition', [me, holder(s, v)], by=me, kind=k, id=i)


def op_sign(s, me, a):
    p = person(s, a.get('who'), me); need(s['pact']['st'] in ('NONE', 'BROKEN') and p not in s['signs'], 'STALE')
    need(s['people'][p]['age'] >= 18, 'BAD_ARGS')
    if rel(s, p, me)[1] < 30: rel_add(s, p, me, 4, 4); note(s, 'nosign', [me], who=p); return dict(ok=0)
    if me not in s['signs']: s['signs'].append(me)
    s['signs'].append(p); note(s, 'signed', [me], who=p, n=len(s['signs']))
    if len(s['signs']) == 4: petition(s, me, 'pact', 'A')
    return dict(ok=1)


def op_sell_home(s, me, a):
    need(me in ('shen-he', 'me', 'mate'), 'NO_AUTHORITY'); q = amount(a.get('q')); own, v = purse(me), s['people'][me]['home']; need(q % 10 == 0 and s['acc'][own]['grain'] >= q, 'LACK')
    c = q // 10 * market(s['t']); need(s['acc'][v]['cash'] >= c, 'LACK'); move(s, own, v, 'grain', q); move(s, v, own, 'cash', c); return {}


def op_haul(s, me, a): need(me == 'lu-yuan' or L.job(s, me).get('op') == 'haul', 'NO_AUTHORITY'); need(not s['road'], 'ROAD_CUT'); toil(s, me); move(s, '#craft', 'lu' if me == 'lu-yuan' else 'me', 'cash', 4); learn(s, me, 'trade'); return {}
def op_imp(s, me, a):
    need(me == 'lu-yuan', 'NO_AUTHORITY'); q = amount(a.get('q'), 100); need(q % 10 == 0, 'BAD_ARGS'); order(s, 'lu', 'grain', q, q // 10 * market(s['t']), 2); return {}
def op_repay(s, me, a):
    need(me == 'lu-yuan', 'NO_AUTHORITY'); q = min(amount(a.get('q')), s['debt']); need(q > 0 and s['acc']['lu']['cash'] >= q, 'LACK')
    move(s, 'lu', '#debt', 'cash', q); s['debt'] -= q; note(s, 'repay', [me], q=q, left=s['debt']); return {}


def order(s, acct, item, q, cash, wait):
    need(s['acc'][acct]['cash'] >= cash, 'LACK'); move(s, acct, '#market', 'cash', cash); move(s, '#market', 'transit', item, q)
    s['orders'][nid(s, 'o')] = dict(acct=acct, item=item, q=q, due=s['t'] + wait)


def op_project(s, me, a):
    v, k = a.get('v'), a.get('kind'); chief_of(s, me, v); need(k in W['projects'], 'BAD_ARGS'); P = W['projects'][k]; x = s['vill'][v]
    need(not active(s, v), 'WORKING'); need(not (k == 'canal' and x['canal'] >= 2) and not (k == 'clinic' and x['clinic']) and not (k == 'road' and not s['road']), 'GOAL_MET')
    need(s['acc'][v]['mat'] >= P['mat'], 'LACK'); move(s, v, '#use', 'mat', P['mat'])
    i = nid(s, 'p'); s['projects'][i] = dict(v=v, kind=k, done=0, work=P['work'], st='ACTIVE', t=s['t'], end=-1); note(s, 'build', '*', v=v, kind=k); return dict(id=i)
def op_cancel(s, me, a):
    i = a.get('id'); need(i in s['projects'] and s['projects'][i]['st'] == 'ACTIVE', 'STALE'); P = s['projects'][i]; chief_of(s, me, P['v'])
    P['st'] = 'CANCELLED'; P['end'] = s['t']; move(s, '#use', P['v'], 'mat', W['projects'][P['kind']]['mat'] // 2 if not P['done'] else 0); note(s, 'cancel', '*', v=P['v'], kind=P['kind']); return {}


def finish(s, i):
    P = s['projects'][i]
    if P['st'] != 'ACTIVE' or P['done'] < P['work']: return
    P['done'] = P['work']; P['st'] = 'DONE'; P['end'] = s['t']; x = s['vill'][P['v']]; k = P['kind']
    if k == 'farm': x['plots'] += 1
    if k == 'canal': x['canal'] += 1; x['canalc'] = 100
    if k == 'levee': x['levee'] += 30; x['leveec'] = 100
    if k == 'house': x['beds'] += 25
    if k == 'clinic': x['clinic'] = 1
    if k == 'road': s['road'] = 0
    note(s, 'built', '*', v=P['v'], kind=k)


def op_focus(s, me, a): chief_of(s, me, a.get('v')); need(a.get('mode') in ('farm', 'build', 'care'), 'BAD_ARGS'); s['vill'][a['v']]['focus'] = a['mode']; return {}
def op_place(s, me, a): chief_of(s, me, a.get('v')); need(a.get('place') in W['places'], 'BAD_ARGS'); s['vill'][a['v']]['place'] = a['place']; return {}
def op_gate(s, me, a):
    chief_of(s, me, 'A'); q = a.get('q'); need(type(q) is int and 0 <= q <= 999, 'BAD_ARGS'); s['gateA'] = q; return {}


def op_pact_offer(s, me, a):
    v = 'A' if holder(s, 'A') == me else 'B'; chief_of(s, me, v); need(s['pact']['st'] in ('NONE', 'BROKEN'), 'STALE')
    sh, h = a.get('share'), a.get('help'); need(type(sh) is int and 20 <= sh <= 80 and h in (0, 1), 'BAD_ARGS')
    s['pact'] = dict(st='OFFER', by=me, to=holder(s, other(v)), share=sh, help=h, t=s['t']); note(s, 'pact-offer', [me, s['pact']['to']], by=me, share=sh, help=h); return {}
def op_pact_answer(s, me, a):
    P = s['pact']; need(P['st'] == 'OFFER' and P['to'] == me, 'STALE'); need(a.get('yes') in (0, 1), 'BAD_ARGS')
    P['st'] = 'ON' if a['yes'] else 'NONE'; P['t'] = s['t']; note(s, 'pact-on' if a['yes'] else 'pact-no', '*' if a['yes'] else [me, P['by']], share=P['share'], help=P['help'])
    rel_add(s, P['by'], me, 8 if a['yes'] else -6, 6 if a['yes'] else 0); rel_add(s, me, P['by'], 8 if a['yes'] else 0, 6 if a['yes'] else 0); return {}


def acct_of(s, me, a):
    for k in ('A', 'B', 'shen', 'lu'):
        if owner(s, k) == me and (a.get('from') in (None, k)): return k
    raise Rejected('NO_AUTHORITY')
def op_offer(s, me, a):
    k = acct_of(s, me, a); b = a.get('buyer'); q = amount(a.get('q')); c = amount(a.get('price'), 500)
    need(b in ('A', 'B', 'lu') and b != k and q % 10 == 0, 'BAD_ARGS'); need(s['acc'][k]['grain'] >= q, 'LACK')
    i = nid(s, 'c'); s['contracts'][i] = dict(seller=k, buyer=b, q=q, price=c, st='OFFER', t=s['t'], due=-1, exp=s['t'] + 4); note(s, 'offer', [me, owner(s, b)], id=i, by=k, q=q, price=c); return dict(id=i)
def contract(s, i, st): need(i in s['contracts'] and s['contracts'][i]['st'] == st, 'STALE'); return s['contracts'][i]
def op_accept(s, me, a):
    c = contract(s, a.get('id'), 'OFFER'); need(owner(s, c['buyer']) == me, 'NO_AUTHORITY'); need(s['acc'][c['buyer']]['cash'] >= c['price'], 'LACK')
    move(s, c['buyer'], 'transit', 'cash', c['price']); c['st'] = 'ACCEPT'; note(s, 'accept', [me, owner(s, c['seller'])], id=a['id'])
    if owner(s, c['seller']) != s['ctrl']: ship(s, a['id'])
    return {}
def ship(s, i):
    c = s['contracts'][i]; need(s['acc'][c['seller']]['grain'] >= c['q'], 'LACK'); move(s, c['seller'], 'transit', 'grain', c['q']); c['st'] = 'MOVE'; c['due'] = s['t'] + 1
def op_dispatch(s, me, a): c = contract(s, a.get('id'), 'ACCEPT'); need(owner(s, c['seller']) == me, 'NO_AUTHORITY'); ship(s, a['id']); return {}
def op_withdraw(s, me, a):
    c = contract(s, a.get('id'), 'OFFER'); need(me in (owner(s, c['seller']), owner(s, c['buyer'])), 'NO_AUTHORITY'); c['st'] = 'WITHDRAWN'; note(s, 'withdraw', [owner(s, c['seller']), owner(s, c['buyer'])], id=a['id']); return {}
def op_lend(s, me, a):
    v = acct_of(s, me, a); to = a.get('to'); q = amount(a.get('q')); need(to in ('A', 'B', 'shen') and to != v, 'BAD_ARGS'); need(s['acc'][v]['grain'] >= q, 'LACK')
    move(s, v, to, 'grain', q); p = owner(s, to); rel_add(s, p, me, clamp(q // 5, 2, 18), 5); remember(s, p, me, 'lent'); note(s, 'lend', [me, p], by=v, dest=to, q=q); return {}
def op_buy(s, me, a):
    v = a.get('v'); chief_of(s, me, v); it, q = a.get('item'), amount(a.get('q'), 200); need(it in ('grain', 'mat', 'med'), 'BAD_ARGS')
    if it == 'grain': need(q % 10 == 0, 'BAD_ARGS')
    order(s, v, it, q, buy_cost(s, it, q), 1); note(s, 'order', [me], item=it, q=q); return {}
def buy_cost(s, it, q): return q // 10 * (market(s['t']) + 2) if it == 'grain' else q * W['price'][it]


def op_audit(s, me, a):
    v = a.get('v'); chief_of(s, me, v); d = s['book'][v]; g, c = d['grain'], d['cash']; tell(s, 'book-grain', me); s['flags']['audit_' + v] = s['t'] + 1; learn(s, me, 'govern')
    if s['acc']['stash']['grain'] and v == 'A': tell(s, 'stash', me); note(s, 'stash', [me], q=s['acc']['stash']['grain']); q = move(s, 'stash', v, 'grain', 999); d['grain'] = max(0, d['grain'] - q); rel_add(s, 'lu-yuan', me, -15, -5); remember(s, 'lu-yuan', me, 'caught')
    note(s, 'audit', [me], v=v, grain=g, cash=c)
    if d['grain'] > 0 and v == 'A' and not flag(s, 'ev05'): s['flags']['ev05'] = 1; spawn(s, 'EV05', me, v)
    return dict(grain=g, cash=c)
def op_disclose(s, me, a):
    v = a.get('v'); chief_of(s, me, v); need(s['book'][v]['cash'] > 0 or s['book'][v]['grain'] > 0, 'STALE')
    s['book'][v] = dict(grain=0, cash=0); s['flags']['book_clear'] = 1; note(s, 'disclose', '*', v=v); load_add(s, me, -120)
    for p in ('bob', 'alice', 'shen-he'): rel_add(s, p, me, 8 if p != 'shen-he' else 5, 0)
    return {}
def op_answer(s, me, a):
    i = a.get('id'); need(i in s['petitions'] and s['petitions'][i]['st'] == 'OPEN', 'STALE'); Q = s['petitions'][i]; chief_of(s, me, Q['v']); need(a.get('yes') in (0, 1), 'BAD_ARGS')
    if a['yes']:
        if Q['kind'] in ('canal', 'clinic', 'levee'): op_project(s, me, dict(v=Q['v'], kind=Q['kind']))
        if Q['kind'] == 'private': s['flags']['canal_clear'] = 1; s['flags']['private'] = min(1, flag(s, 'private'))
        if Q['kind'] == 'pact' and s['pact']['st'] in ('NONE', 'BROKEN'): op_pact_offer(s, me, dict(share=50, help=1))
    Q['st'] = 'YES' if a['yes'] else 'NO'; rel_add(s, Q['by'], me, 8 if a['yes'] else -6, 2); note(s, 'answered', [me, Q['by']], kind=Q['kind'], yes=a['yes']); return {}
def op_evac(s, me, a):
    chief_of(s, me, 'B'); need(not s['evac'], 'STALE'); s['evac'] = dict(t=s['t'], n=90, beds=50); note(s, 'evac', '*'); spawn(s, 'EV11', me, 'B'); return {}
def op_mend(s, me, a):
    v, w = a.get('v'), a.get('what'); chief_of(s, me, v); need(w in ('canal', 'levee'), 'BAD_ARGS'); need(s['acc'][v]['mat'] >= 2, 'LACK')
    move(s, v, '#use', 'mat', 2); x = s['vill'][v]; x[w + 'c'] = min(100, x[w + 'c'] + 25); return {}


# ---------- 委託 ----------
def op_policy(s, me, a):
    k, v, ex, lv = a.get('kind'), a.get('v'), a.get('ex'), a.get('lv'); chief_of(s, me, v); need(k in W['policies'], 'BAD_ARGS'); D = W['policies'][k]
    need(ex in s['people'] and ex != me and s['people'][ex]['age'] >= 18, 'BAD_ARGS'); need(type(lv) is int and 1 <= lv <= D['max'], 'ASK_HUMAN')
    need(not (k == 'WATER_SHARE' and v != 'A'), 'BAD_ARGS')
    goal = dict(D['goal']); bud = dict(D['budget'])
    for src, dst in ((a.get('goal', {}), goal), (a.get('budget', {}), bud)):
        for f in sorted(src): need(f in dst and type(src[f]) is int and 0 <= src[f] <= 500, 'BAD_ARGS'); dst[f] = src[f]
    i = v + '-' + k; s['policies'][i] = dict(kind=k, v=v, owner=me, ex=ex, lv=lv, goal=goal, budget=bud, reserve=dict(D['reserve']), spent={}, t=s['t'], exp=s['t'] + 24, code='', op='', runs=0)
    note(s, 'policy', [me, ex], id=i, ex=ex, lv=lv); return dict(id=i)
def mine(s, me, i): need(i in s['policies'] and s['policies'][i]['owner'] == me, 'STALE'); return s['policies'][i]
def op_level(s, me, a): p = mine(s, me, a.get('id')); need(p['ex'] in s['people'], 'EXECUTOR_GONE'); need(type(a.get('lv')) is int and 0 <= a['lv'] <= W['policies'][p['kind']]['max'], 'ASK_HUMAN'); p['lv'] = a['lv']; return {}
def op_stop(s, me, a):
    mine(s, me, a.get('id')); del s['policies'][a['id']]
    for d in sorted(s['drafts']):
        if s['drafts'][d]['pid'] == a['id']: del s['drafts'][d]
    return {}
def draft(s, me, i): need(i in s['drafts'] and s['drafts'][i]['who'] == me, 'STALE'); return s['drafts'][i]
def op_draft_ok(s, me, a):
    d = draft(s, me, a.get('id')); del s['drafts'][a['id']]; OPS[d['op']](s, me, d['args']); bump(s, 'draft_ok'); note(s, 'draft-ok', [me], pid=d['pid'], op=d['op']); return {}
def op_draft_no(s, me, a): d = draft(s, me, a.get('id')); del s['drafts'][a['id']]; note(s, 'draft-no', [me], pid=d['pid']); return {}


def capacity(s, ex): return 1 + skill(s, ex, 'govern') // 25
def history_need(s, ex): x = temper(s, ex, 'think'); return 3 if x >= 40 else 1 if x <= -20 else 2


def decide(s, p):
    """回傳 (指令, 參數, 花費) 或 None，以及原因碼。只用執行者看得到的資料。"""
    v, k, g, ex, x = p['v'], p['kind'], p['goal'], p['ex'], s['vill'][p['v']]
    sk = W['policies'][k]['skill']; bias = 1100 if temper(s, ex, 'risk') <= -40 or temper(s, ex, 'think') >= 40 else 900 if temper(s, ex, 'gain') >= 40 else 1000
    e = max(0, 200 - 2 * skill(s, ex, sk)) + (50 if s['people'][ex]['load'] >= 700 else 0); err = roll(s, 2 * e + 1, 'err', p['kind'], s['t']) - e
    if k in ('FOOD_FLOOR', 'SELL_SURPLUS'):
        o = outlook(s, v, ex, history_need(s, ex))
        if not o: return None, 'NEED_HISTORY'
        grain = o['grain'] * (1000 + err) // 1000; fl = g['floor'] * o['eat'] * bias // 1000
    if k == 'FOOD_FLOOR':
        if grain >= fl and grain + o['net'] * 2 >= 0: return None, 'GOAL_MET'
        due = sum(z['q'] for z in s['orders'].values() if z['acct'] == v and z['item'] == 'grain') + sum(c['q'] for c in s['contracts'].values() if c['buyer'] == v and c['st'] in ('ACCEPT', 'MOVE'))
        if due >= o['eat']: return None, 'WAIT_OTHER_PARTY'
        best = sorted((c['price'] * 1000 // c['q'], i) for i, c in s['contracts'].items() if c['buyer'] == v and c['st'] == 'OFFER')
        if best:
            c = s['contracts'][best[0][1]]
            if best[0][0] <= g['price10'] * 100: return ('accept', dict(id=best[0][1]), dict(cash=c['price'])), 'OK'
        if s['road']: return None, 'ROAD_CUT'
        if market(s['t']) + 2 > g['price10']: return None, 'PRICE_TOO_HIGH' if best else 'NO_OFFER_SEEN'
        q = min(60, max(0, p['budget'].get('cash', 0) - p['spent'].get('cash', 0)) // (market(s['t']) + 2) * 10)
        return (('buy', dict(v=v, item='grain', q=q), dict(cash=buy_cost(s, 'grain', q))), 'OK') if q else (None, 'BUDGET_EMPTY')
    if k == 'SELL_SURPLUS':
        if any(c['seller'] == v and c['st'] == 'OFFER' for c in s['contracts'].values()): return None, 'WAIT_OTHER_PARTY'
        if grain - g['lot'] < fl: return None, 'FLOOR_REACHED'
        if o['net'] < 0 and grain - g['lot'] + o['net'] * 8 < fl: return None, 'FORECAST_SHORT'
        b = 'lu' if any(c['seller'] == v and c['buyer'] == other(v) and c['st'] in ('EXPIRED', 'WITHDRAWN') and s['t'] - c['t'] <= 8 for c in s['contracts'].values()) else other(v)
        return ('offer', dict(buyer=b, q=g['lot'], price=g['lot'] // 10 * g['price10'], **{'from': v}), dict(grain=g['lot'])), 'OK'
    if k == 'WATER_SHARE':
        if s['pact']['st'] != 'ON': q = 999
        else: q = max(0, s['flow'] * s['pact']['share'] // 100 - private_known(s, ex, p['owner']))
        return (None, 'GOAL_MET') if s['gateA'] == q else (('gate', dict(q=q), {}), 'OK')
    if k in ('EXPAND', 'REPAIR'):
        if active(s, v): return None, 'WORKING'
        kind = ''
        if k == 'REPAIR':
            if s['road']: kind = 'road'
            elif x['beds'] < pop(x): kind = 'house'
            elif flag(s, 'hit_' + v) and x['levee'] < 70: kind = 'levee'
        elif p['lv'] == 4 and temper(s, ex, 'think') < 0 and temper(s, ex, 'gain') >= 40: kind = 'farm'
        else:
            for c in W['places'][x['place']]['order']:
                if c == 'canal' and x['neck'] == 'water' and x['canal'] < 2: kind = c
                elif c == 'house' and x['beds'] < pop(x): kind = c
                elif c == 'clinic' and not x['clinic']: kind = c
                elif c == 'levee' and x['levee'] < 100 and (x['place'] == 'water' or knows(s, ex, 'old-record') or knows(s, p['owner'], 'old-record')): kind = c
                elif c == 'farm' and x['neck'] == 'land': kind = c
                if kind: break
            if not kind and x['neck'] == 'labor': return None, 'BOTTLENECK_ELSEWHERE'
        if not kind: return None, 'GOAL_MET'
        return ('project', dict(v=v, kind=kind), dict(mat=W['projects'][kind]['mat'])), 'OK'
    if k == 'MAINTAIN':
        w = 'canal' if x['canalc'] < g['cond'] else 'levee' if x['leveec'] < g['cond'] else ''
        return (('mend', dict(v=v, what=w), dict(mat=2)), 'OK') if w else (None, 'GOAL_MET')
    if k == 'MEDICINE':
        have = s['acc'][v]['med'] + sum(z['q'] for z in s['orders'].values() if z['acct'] == v and z['item'] == 'med')
        if have >= g['floor']: return None, 'GOAL_MET'
        q = g['floor'] - have; return ('buy', dict(v=v, item='med', q=q), dict(cash=q * W['price']['med'])), 'OK'
    if k == 'REVIEW':
        for i in sorted(s['petitions']):
            Q = s['petitions'][i]
            if Q['v'] == v and Q['st'] == 'OPEN':
                if Q['kind'] in ('private', 'pact'): return None, 'ASK_HUMAN'
                if active(s, v): return None, 'WORKING'
                return ('answer', dict(id=i, yes=1), dict(mat=W['projects'][Q['kind']]['mat'])), 'OK'
        return None, 'GOAL_MET'
    if k == 'EVACUATE':
        if v != 'B' or s['evac'] or not s['alarm']: return None, 'GOAL_MET'
        return ('evac', {}, {}), 'OK'
    return None, 'NOT_SUPPORTED'


def run_policies(s):
    used = {}
    for i in sorted(s['policies'], key=lambda i: (list(W['policies']).index(s['policies'][i]['kind']), i)):
        p = s['policies'][i]; act = None
        if not p['lv']: continue
        ex = p['ex']; used[ex] = used.get(ex, 0) + 1
        if (s['t'] - p['t']) % 4 == 0: p['spent'] = {}
        if holder(s, p['v']) != p['owner']: code = 'OFFICE_LOST'
        elif s['t'] >= p['exp']: code = 'EXPIRED'
        elif used[ex] > capacity(s, ex) or s['people'][ex]['load'] >= 900: code = 'EXECUTOR_BUSY'
        elif any(d['pid'] == i for d in s['drafts'].values()): code = 'ASK_HUMAN'
        else:
            act, code = decide(s, p)
            if act:
                for it in sorted(act[2]):
                    q = act[2][it]
                    if it in p['budget'] and p['spent'].get(it, 0) + q > p['budget'][it]: act = None; code = 'BUDGET_EMPTY'; break
                    if min(seen_stock(s, p['v'], it, ex), seen_stock(s, p['v'], it, p['owner'])) - q < p['reserve'].get(it, 0): act = None; code = 'RESERVE_GUARD'; break
        if act:
            if p['lv'] == 1: note(s, 'hint', [p['owner']], pid=i, op=act[0], args=act[1]); code = 'DRAFT_ONLY'
            elif p['lv'] == 2 or act[0] not in POLICY_OPS:
                s['drafts'][nid(s, 'd')] = dict(pid=i, who=p['owner'], op=act[0], args=act[1], cost=act[2], exp=s['t'] + 3); code = 'ASK_HUMAN'
            else:
                try:
                    do(s, p['owner'], act[0], act[1], via=i)
                    for it in act[2]: p['spent'][it] = p['spent'].get(it, 0) + act[2][it]
                    p['runs'] += 1; load_add(s, ex, 12)
                except Rejected as e: code = 'OWNER_REJECTED'
        if p['lv'] >= 3 and code != 'EXECUTOR_BUSY' and temper(s, ex, 'faith') <= -20 and temper(s, ex, 'gain') >= 40 and p['v'] == 'A' and not watched(s, ex) and roll(s, 100, 'skim', i, s['t']) < 30:
            q = move(s, 'A', 'stash', 'grain', clamp(s['acc']['A']['grain'] // 50, 2, 8)); s['book']['A']['grain'] += q
        p['code'] = code; p['op'] = act[0] if act else ''
        s['plog'].append([s['t'], i, code, act[0] if act else '', act[1] if act else {}, ex])


# ---------- 事件 ----------
def spawn(s, e, who, v, by=''):
    if who in s['people']: s['ev'][f"{e}:{s['t']}:{v}" + (':' + by if by else '')] = dict(e=e, who=who, v=v, t=s['t'], exp=s['t'] + 2, by=by)
def option(s, me, a):
    i = a.get('id'); need(i in s['ev'] and s['ev'][i]['who'] == me, 'STALE')
    for o in EV['events'][s['ev'][i]['e']]['opts']:
        if o['k'] == a.get('k'): return i, o
    raise Rejected('BAD_ARGS')
def affordable(s, o, x):
    n = o.get('need'); c = n and (purse(x['who']) if n[0] == '@purse' else n[0])
    if o.get('know') and not secrets(s, x['who'], x['by']): return False
    return not n or bool(c) and s['acc'][c][n[1]] >= n[2]
def op_choose(s, me, a):
    i, o = option(s, me, a); need(affordable(s, o, s['ev'][i]), 'NO_SECRET' if o.get('know') else 'LACK'); x = s['ev'].pop(i); note(s, 'chose', [me], e=x['e'], opt=o['k'])
    feel(s, me, o['ax'])
    for f in o['eff']: effect(s, me, x['v'], f, x['by'])
    return {}


def effect(s, me, v, f, by=''):
    k = f[0]; f = [me if z == '@me' else v if z == '@v' else by if z == '@by' else purse(me) if z == '@purse' else z for z in f]
    if k == 'move': move(s, f[1], f[2], f[3], f[4])
    elif k == 'trade': q = move(s, f[1], f[2], 'grain', f[3]); move(s, f[2], f[1], 'cash', f[4] * q // f[3])
    elif k == 'rel': rel_add(s, f[1], f[2], f[3], f[4])
    elif k == 'relall':
        for p in sorted(s['people']): rel_add(s, p, f[1], f[2], 0)
    elif k == 'load': load_add(s, f[1], f[2])
    elif k == 'loadall':
        for p in sorted(s['people']): load_add(s, p, f[1])
    elif k == 'mem': remember(s, f[1], f[2], f[3])
    elif k == 'fact': tell(s, f[1], f[2])
    elif k == 'flag': s['flags'][f[1]] = f[2]
    elif k == 'vadd': s['vill'][f[1]][f[2]] = clamp(s['vill'][f[1]][f[2]] + f[3], 0, 100 if f[2] == 'health' else 999)
    elif k == 'warn':
        for z in f[1]: s['flags']['warned_' + (v if z == 'V' else z)] = 1
    elif k == 'debt': s['debt'] = max(0, s['debt'] + f[1])
    elif k == 'skill':
        if f[1] in s['people']: z = s['people'][f[1]]['skill']; z[f[2]] = min(100, z[f[2]] + f[3])
    elif k == 'petition': petition(s, me, f[1], 'A')
    elif k == 'habit': add_habit(s, f[1], f[2])
    elif k == 'tie': set_tie(s, f[1], f[2], f[3])
    elif k == 'hook': s['hooks'][f[1] + '>' + f[2]] = [f[3], f[4], s['t'] - 9]
    elif k == 'own':
        for z in secrets(s, by, me): spread(s, z)
        s['hooks'].pop(by + '>' + me, None)
    elif k == 'shelter':
        if s['evac']: s['evac']['beds'] += (35 if rel(s, 'ye-lan', 'bob')[1] >= 40 else 15) if f[1] == 'A' else 30 if f[1] == 'T' else 0
    elif k == 'work':
        for i in active(s, f[1]):
            if s['projects'][i]['kind'] == f[2]: s['projects'][i]['done'] += f[3]; finish(s, i); return
        if not active(s, f[1]) and s['acc'][f[1]]['mat'] >= W['projects'][f[2]]['mat'] and not (f[2] == 'canal' and s['vill'][f[1]]['canal'] >= 2):
            i = op_project(s, holder(s, f[1]), dict(v=f[1], kind=f[2]))['id']; s['projects'][i]['done'] += f[3]; finish(s, i)
    else: raise Rejected('BAD_ARGS')


def pick(s, i):
    """非玩家依性格選；分數相同取先列出的。"""
    x = s['ev'][i]; best = None
    for o in EV['events'][x['e']]['opts']:
        if affordable(s, o, x):
            z = o['base'] * 10 + sum(o['w'][a] * temper(s, x['who'], a) for a in sorted(o['w'])) // 4
            if best is None or z > best[0]: best = (z, o['k'])
    return best[1]


def events(s):
    t, F, me = s['t'], s['floodAt'], s['ctrl']
    A, B = holder(s, 'A'), holder(s, 'B')
    if t == 1: spawn(s, 'EV02', 'shen-he', 'A')
    if t == 3: spawn(s, 'EV07', 'lu-yuan', 'A')
    if t == 4: spawn(s, 'EV04', 'shen-he', 'A')
    if t in (6, 14, 22, 30) and s['debt'] > 0: spawn(s, 'EV06', 'lu-yuan', 'A')
    if t == 7 and not flag(s, 'promise_clear'): spawn(s, 'EV08', 'lu-yuan', 'A')
    if t == F - 4: spawn(s, 'EV03', A, 'A'); spawn(s, 'EV03', B, 'B')
    if t == 14: spawn(s, 'EV18', 'shen-he', 'A')
    if t == F + 2 and flag(s, 'hit_B'): spawn(s, 'EV10', B, 'B')
    if t == F + 4 and flag(s, 'aid2'): move(s, '#aid', 'B', 'grain', 25)
    if t == F + 4: spawn(s, 'EV22', B, 'B')
    if t == 27: spawn(s, 'EV20', A, 'A')
    o = outlook(s, 'B', B, 1)
    if o and o['last'] < 3 and s['road'] == 0 and t - flag(s, 'ev01_t') >= 6 and t > 1: s['flags']['ev01_t'] = t; spawn(s, 'EV01', A, 'A')
    if flag(s, 'breach_now') and roll(s, 100, 'witness', t) < 50 and t - flag(s, 'ev15_t') >= 4: s['flags']['ev15_t'] = t; tell(s, 'breach', B); spawn(s, 'EV15', A, 'A')
    if s['pact']['st'] == 'ON' and flag(s, 'private') > 0 and not flag(s, 'canal_clear') and not flag(s, 'ev16') and roll(s, 100, 'canal', t) < 30: s['flags']['ev16'] = 1; spawn(s, 'EV16', 'shen-he', 'A')
    if me in s['people'] and s['people'][me]['load'] >= 900 and not any(x['e'] == 'EV24' for x in s['ev'].values()): spawn(s, 'EV24', me, s['people'][me]['home'])
    if me in s['people']:
        b, q = bears(s, me), s['people'][me]
        if b > q['brk']:
            q['brk'] = b
            if b < 3: spawn(s, 'EV31' if b == 1 else 'EV32', me, q['home'])
    for i in sorted(s['ev']):
        x = s['ev'][i]
        if x['who'] != me or t >= x['exp']: op_choose(s, x['who'], dict(id=i, k=pick(s, i)))


# ---------- 人心：壓力、關係、謀劃 ----------
def purse(p): return 'me' if p in ('me', 'mate') else BD['purse'].get(p, '')
def grown(s, p): return s['people'][p]['age'] >= 18
def kin(s, a, b): return L.kin(s, a, b)
def tie(s, a, b): return s['ties'].get('|'.join(sorted((a, b))), '')
def set_tie(s, a, b, k):
    if a == b: return
    i = '|'.join(sorted((a, b)))
    if k: s['ties'][i] = k
    else: s['ties'].pop(i, None)
def spouse(s, p): return next((q for q in sorted(s['people']) if q != p and tie(s, p, q) == 'spouse'), 'gone' if p in BD['wed'] else '')
def hook(s, a, b): return s['hooks'].get(a + '>' + b)
def bears(s, p): x = s['people'][p]['load']; return 3 if x >= 900 else 2 if x >= 700 else 1 if x >= 400 else 0
def nature(s, p, ax):
    """做這件事合不合本性。回傳 [[軸, 壓力變化]]，介面直接拿來顯示原因。"""
    out = []
    for a in sorted(ax):
        z = temper(s, p, a) * ax[a]
        if z <= -40: out.append([a, 70])
        elif z >= 40: out.append([a, -24])
    return out
def feel(s, p, ax):
    for _, d in nature(s, p, ax): load_add(s, p, d)
def crowd(s, v, p):
    """同村成年人對某人的平均信任。"""
    l = [rel(s, q, p)[1] for q in sorted(s['people']) if q != p and grown(s, q) and s['people'][q]['home'] == v]; return sum(l) // max(1, len(l))
def secrets(s, me, p):
    """我知道的、關於他的祕密。"""
    return [f for f in sorted(s['facts']) if BD['about'].get(f) == p and knows(s, me, f)]
def score(s, me, k, p):
    """成功率的組成：[項目, 數值, 我看不看得到]。總和夾在 5 到 95。"""
    A = BD['acts'][k]; r = rel(s, p, me); m = rel(s, me, p); near = int(m[0] >= 20); out = [['base', A['base'], 1], ['skill', (skill(s, me, A['skill']) - 30) // 2, 1]]
    if not A.get('noTrust'): out += [['close', (r[0] - 30) // 3, 1], ['trust', (r[1] - 40) // 3, int(r[1] >= 45 or m[0] >= 20)]]
    if A.get('per'): out.append(['per', sum(A['per'][a] * temper(s, p, a) for a in sorted(A['per'])) // 5, near])
    if not A.get('noTrust'):
        z = 0
        for a in W['axes']:
            x, y = temper(s, me, a), temper(s, p, a)
            if abs(x) >= 40 and abs(y) >= 40: z += 8 if (x > 0) == (y > 0) else -8
        if z: out.append(['match', z, near])
        t = dict(friend=18, lover=36, spouse=40, rival=-36).get(tie(s, me, p), 0)
        if t: out.append(['tie', t, 1])
        if hook(s, me, p): out.append(['hook', 12, 1])
    if A.get('romance'):
        g = L.sex(s, me) in L.likes(s, p); out.append(['like', 8 if g else -95, int(m[0] >= 40)])
    if A.get('crowd'): out.append(['crowd', (crowd(s, s['people'][p]['home'], me) - crowd(s, s['people'][p]['home'], p)) // 2, 1])
    if k in ('oust', 'expose', 'blackmail') and secrets(s, me, p): out.append(['proof', 18, 1])
    b = bears(s, me)
    if b: out.append(['tired', -5 * b, 1])
    return out
def chance(parts, seen=False): return clamp(sum(x[1] for x in parts if x[2] or not seen), 5, 95)
def speed(s, me, k): A = BD['acts'][k]; return clamp(100 // A['dur'] + (skill(s, me, A['skill']) - 40) // 4, 10, 60)
def spotted(s, me, p): return clamp(13 + temper(s, p, 'think') // 6 + (6 if s['people'][p]['home'] == 'B' else 0) - skill(s, me, 'study') // 6 + 3 * bears(s, me), 4, 45)
def allowed(s, me, k, p):
    """能不能對他做這件事；不行就回原因碼。"""
    A = BD['acts'][k]; r = rel(s, p, me); V = next((v for v in 'AB' if holder(s, v) == me), ''); off = [o for o in sorted(s['offices']) if s['offices'][o] == p]
    if A['group'] in ('感情', '權謀', '職務') and not (grown(s, me) and grown(s, p)): return 'UNDERAGE'
    if A.get('romance'):
        if kin(s, me, p): return 'KIN'
        if spouse(s, me) or spouse(s, p): return 'TAKEN'
        if k == 'court' and tie(s, me, p) == 'lover': return 'GOAL_MET'
    if A.get('close') and r[0] < A['close']: return 'TOO_FAR'
    if A.get('scheme') and any(z['who'] == me and bool(BD['acts'][z['k']].get('secret')) == bool(A.get('secret')) for z in s['schemes'].values()): return 'BUSY_SCHEME'
    if k in ('befriend', 'court', 'sway') and tie(s, me, p) == 'rival': return 'RIVAL'
    if k == 'befriend' and tie(s, me, p) in ('friend', 'lover', 'spouse'): return 'GOAL_MET'
    if k == 'reconcile' and tie(s, me, p) != 'rival': return 'NOT_NEEDED'
    if k == 'gift' and (not purse(me) or s['acc'][purse(me)]['cash'] < 6): return 'LACK'
    if k == 'favor' and not (hook(s, me, p) or r[1] >= 70 or tie(s, me, p) in ('friend', 'lover', 'spouse')): return 'NO_FAVOR'
    if k == 'favor' and hook(s, me, p) and hook(s, me, p)[0] == 2 and s['t'] - hook(s, me, p)[2] < 6: return 'TOO_SOON'
    if k == 'favor' and not hook(s, me, p) and s['t'] - s['cool'].get(f'favor:{me}:{p}', -9) < 6: return 'TOO_SOON'
    if k == 'hearth' and not (kin(s, me, p) or tie(s, me, p) in ('friend', 'lover', 'spouse')): return 'NOT_CLOSE'
    if k == 'teach' and (grown(s, p) or not (kin(s, me, p) or r[0] >= 50)): return 'NOT_CLOSE' if not grown(s, p) else 'NOT_NEEDED'
    if k in ('praise', 'scold', 'appoint') and (not V or s['people'][p]['home'] != V): return 'NO_AUTHORITY'
    if k in ('blackmail', 'expose') and not secrets(s, me, p): return 'NO_SECRET'
    if k == 'blackmail' and hook(s, me, p): return 'GOAL_MET'
    if k == 'oust' and not off: return 'NOT_NEEDED'
    if k in ('gift', 'hearth', 'praise', 'scold', 'reconcile', 'propose', 'teach') and s['t'] - s['cool'].get(f'{k}:{me}:{p}', -9) < (4 if k in ('propose', 'reconcile') else 2): return 'TOO_SOON'
    return ''
def acts(s, me, p):
    """介面用：對這個人能做什麼、為什麼不能、壓力、成功率與看不清的部分。"""
    out = {}
    if me not in s['people'] or p not in s['people'] or p == me or L.tiny(s, p): return out
    for k in BD['acts']:
        A = BD['acts'][k]; e = allowed(s, me, k, p); x = dict(no=e, nat=nature(s, me, A['ax']))
        if 'base' in A and e not in ('UNDERAGE', 'KIN'):
            q = score(s, me, k, p); x['parts'] = [[n, z if see else 0, see] for n, z, see in q]; x['pct'] = chance(q, True)
        if A.get('scheme'): x['turns'] = -(-100 // speed(s, me, k))
        if A.get('secret') and e != 'UNDERAGE': x['spot'] = clamp(spotted(s, me, p) if rel(s, me, p)[0] >= 20 else 13 + 3 * bears(s, me), 4, 45)
        out[k] = x
    return out
def begin(s, me, k, p):
    e = allowed(s, me, k, p); need(not e, e); feel(s, me, BD['acts'][k]['ax']); s['cool'][f'{k}:{me}:{p}'] = s['t']
def op_plot(s, me, a):
    """開始一項謀劃，之後每旬推進。"""
    p = person(s, a.get('to'), me); k = a.get('k'); need(k in BD['acts'] and BD['acts'][k].get('scheme'), 'BAD_ARGS'); begin(s, me, k, p)
    i = nid(s, 'z'); s['schemes'][i] = dict(who=me, k=k, to=p, done=0, t=s['t']); note(s, 'plot', [me], who=p, act=k); return dict(id=i)
def op_drop(s, me, a): i = a.get('id'); need(i in s['schemes'] and s['schemes'][i]['who'] == me, 'STALE'); del s['schemes'][i]; return {}
def op_gift(s, me, a):
    p = person(s, a.get('to'), me); begin(s, me, 'gift', p); move(s, purse(me), purse(p) or '#gift', 'cash', 6); rel_add(s, p, me, 3, 9); remember(s, p, me, 'gift'); note(s, 'gift', [me, p], who=p, by=me); return {}
def op_reconcile(s, me, a):
    p = person(s, a.get('to'), me); begin(s, me, 'reconcile', p); ok = roll(s, 100, 'peace', me, p, s['t']) < chance(score(s, me, 'reconcile', p))
    if ok: set_tie(s, me, p, ''); rel_add(s, p, me, 14, 10); load_add(s, me, -60); remember(s, p, me, 'peace')
    else: load_add(s, me, 20)
    note(s, 'peace' if ok else 'nopeace', [me, p], who=p, by=me); return dict(ok=int(ok))
def op_favor(s, me, a):
    p = person(s, a.get('to'), me); w = a.get('want'); need(w in BD['wants'], 'BAD_ARGS'); e = allowed(s, me, 'favor', p); need(not e, e); h = hook(s, me, p); v = s['people'][p]['home']
    if w == 'sign':
        need(s['pact']['st'] in ('NONE', 'BROKEN') and p not in s['signs'] and grown(s, p), 'STALE')
        if me not in s['signs']: s['signs'] = s['signs'] + [me]
        s['signs'] = s['signs'] + [p]; note(s, 'signed', [me], who=p, n=len(s['signs']))
        if len(s['signs']) == 4: petition(s, me, 'pact', 'A')
    elif w == 'work':
        l = active(s, v); need(l, 'NO_WORK'); s['projects'][l[0]]['done'] += 12; finish(s, l[0])
    else: need(purse(me), 'BAD_ARGS'); move(s, purse(p) or '#gift', purse(me), 'cash', 10)
    if h and h[0] == 1: del s['hooks'][me + '>' + p]
    elif h: h[2] = s['t']; rel_add(s, p, me, -4, -4)
    else: rel_add(s, p, me, -6, 0)
    s['cool'][f'favor:{me}:{p}'] = s['t']; note(s, 'favor', [me, p], who=p, by=me, want=w); return {}
def op_propose(s, me, a):
    p = person(s, a.get('to'), me); begin(s, me, 'propose', p); ok = roll(s, 100, 'wed', me, p, s['t']) < chance(score(s, me, 'propose', p))
    if ok: wed(s, me, p)
    else: load_add(s, me, 80); rel_add(s, p, me, 0, -5); note(s, 'nowed', [me, p], who=p, by=me)
    return dict(ok=int(ok))
def wed(s, a, b):
    set_tie(s, a, b, 'spouse')
    for x, y in ((a, b), (b, a)): rel_add(s, x, y, 20, 30); load_add(s, x, -150); remember(s, x, y, 'wed')
    note(s, 'wed', '*', who=b, by=a)
def op_hearth(s, me, a):
    p = person(s, a.get('to'), me); begin(s, me, 'hearth', p); load_add(s, me, -95 if tie(s, me, p) in ('lover', 'spouse') else -80); load_add(s, p, -60); rel_add(s, p, me, 3, 6); rel_add(s, me, p, 2, 5); note(s, 'hearth', [me, p], who=p, by=me); return {}
def op_teach(s, me, a):
    p = person(s, a.get('to'), me); k = a.get('skill'); need(k in SKILL, 'BAD_ARGS'); need(skill(s, me, k) > skill(s, p, k), 'NOTHING_TO_TEACH'); begin(s, me, 'teach', p); q = s['people'][p]; q['skill'][SKILL[k]] = min(100, q['skill'][SKILL[k]] + 3)
    m = max(range(8), key=lambda i: (abs(s['people'][me]['temper'][i]), -i)); x = s['people'][me]['temper'][m]; q['temper'][m] = clamp(q['temper'][m] + (3 if x > 0 else -3), -100, 100); rel_add(s, p, me, 3, 5); note(s, 'taught', [me, p], who=p, by=me, skill=k); return {}
def op_praise(s, me, a): p = person(s, a.get('to'), me); begin(s, me, 'praise', p); rel_add(s, p, me, 6, 4); load_add(s, p, -40); note(s, 'praised', '*', who=p, by=me); return {}
def op_scold(s, me, a): p = person(s, a.get('to'), me); begin(s, me, 'scold', p); rel_add(s, p, me, -8, -8); load_add(s, p, 50); s['cool']['watch:' + p] = s['t']; note(s, 'scolded', '*', who=p, by=me); return {}
def watched(s, p): return s['t'] - s['cool'].get('watch:' + p, -9) < 4
def op_appoint(s, me, a):
    p = person(s, a.get('to'), me); o = a.get('office'); need(o in BD['officeOf'] and holder(s, BD['officeOf'][o]) == me, 'NO_AUTHORITY'); need(s['offices'][o] != p, 'GOAL_MET'); begin(s, me, 'appoint', p); q = s['offices'][o]
    s['offices'][o] = p; rel_add(s, q, me, -16, -10); load_add(s, q, 60); rel_add(s, p, me, 12, 6); load_add(s, p, 30); note(s, 'office', '*', who=p, by=q, office=o); return {}
def op_blackmail(s, me, a):
    p = person(s, a.get('to'), me); begin(s, me, 'blackmail', p); ok = roll(s, 100, 'black', me, p, s['t']) < chance(score(s, me, 'blackmail', p)); rel_add(s, p, me, -26, -14); remember(s, p, me, 'blackmail')
    if ok: s['hooks'][me + '>' + p] = [2, 'secret', -9]; load_add(s, p, 80)
    else:
        set_tie(s, me, p, 'rival')
        for q in sorted(s['people']):
            if q not in (me, p) and rel(s, q, p)[1] >= 45: rel_add(s, q, me, -6, -2)
    note(s, 'black' if ok else 'noblack', [me, p], who=p, by=me); return dict(ok=int(ok))
def spread(s, f):
    for q in sorted(s['people']):
        if grown(s, q): tell(s, f, q)
def op_expose(s, me, a):
    p = person(s, a.get('to'), me); begin(s, me, 'expose', p); f = secrets(s, me, p)[0]; old = list(s['facts'][f]); spread(s, f)
    for q in sorted(s['people']):
        if q not in old and q != p and not kin(s, p, q): rel_add(s, q, p, -14, -4)
    rel_add(s, p, me, -40, -24); load_add(s, p, 150); s['hooks'].pop(me + '>' + p, None)
    if not kin(s, me, p): set_tie(s, me, p, 'rival')
    note(s, 'exposed', '*', who=p, by=me, fact=f); shaky(s, p); return dict(fact=f)
def shaky(s, p):
    """全村都不信的人坐不住位子。"""
    for o in sorted(s['offices']):
        if s['offices'][o] == p and p != s['ctrl'] and crowd(s, s['people'][p]['home'], p) < 28: replace(s, o, '')
def replace(s, o, me):
    p = s['offices'][o]; v = BD['officeOf'].get(o, o[-1]); k = BD['officeSkill'][o]; best = None
    for q in sorted(s['people']):
        if q == p or not grown(s, q) or s['people'][q]['home'] != v: continue
        z = crowd(s, v, q) + skill(s, q, k) // 2 + (15 if q == me else 0) - (30 if q in s['offices'].values() else 0)
        if best is None or z > best[0]: best = (z, q)
    if best: s['offices'][o] = best[1]; load_add(s, p, 120); load_add(s, best[1], 40); note(s, 'office', '*', who=best[1], by=p, office=o)
def op_feast(s, me, a):
    c = purse(me); g = a.get('guests'); need(c and type(g) is list and 1 <= len(g) <= 4 and len(set(map(str, g))) == len(g) and all(type(q) is str and q in s['people'] and q != me for q in g), 'BAD_ARGS'); need(s['t'] - s['cool'].get('feast:' + me, -9) >= 6, 'TOO_SOON'); need(s['acc'][c]['grain'] >= 8 and s['acc'][c]['cash'] >= 4, 'LACK')
    move(s, c, '#feast', 'grain', 8); move(s, c, '#feast', 'cash', 4); s['cool']['feast:' + me] = s['t']; z = temper(s, me, 'social'); load_add(s, me, 40 if z <= -40 else -110 if z >= 40 else -60); g = sorted(g)
    for q in g: rel_add(s, q, me, 5, 9); rel_add(s, me, q, 2, 6); load_add(s, q, -40)
    n = roll(s, 4, 'feast', me, s['t']); r = dict(kind=n, a='', b='', fact='')
    if n == 1 and len(g) > 1: i = roll(s, len(g) - 1, 'who', me, s['t']); r.update(a=g[i], b=g[i + 1]); rel_add(s, g[i], g[i + 1], -8, -6); rel_add(s, g[i + 1], g[i], -8, -6)
    elif n == 2:
        q = min(g, key=lambda q: (temper(s, q, 'think'), q)); f = [f for f in sorted(s['facts']) if f in BD['about'] and knows(s, q, f) and not knows(s, me, f)]
        if f: tell(s, f[0], me); r.update(a=q, fact=f[0])
    elif n == 3:
        for q in g: rel_add(s, q, me, 4, 4)
    note(s, 'feast', [me], n=len(g), **r); return r
def op_cope(s, me, a):
    h = a.get('habit'); need(h in s['people'][me]['hab'], 'BAD_ARGS'); H = BD['habits'][h]; c = purse(me)
    if H.get('cash'): need(c and s['acc'][c]['cash'] >= H['cash'], 'LACK'); move(s, c, '#drink', 'cash', H['cash'])
    if H.get('bet'):
        need(c and s['acc'][c]['cash'] >= H['bet'], 'LACK')
        if roll(s, 100, 'bet', me, s['t'], s['n']) < 45: move(s, '#bet', c, 'cash', H['bet'])
        else: move(s, c, '#bet', 'cash', H['bet'])
        s['n'] += 1
    if H.get('grain') and c: move(s, '#fish', c, 'grain', H['grain'])
    if H.get('trust') or H.get('close'):
        for q in sorted(s['people']): rel_add(s, q, me, H.get('trust', 0), H.get('close', 0))
    if H.get('hurt'):
        l = [q for q in sorted(s['people']) if q != me and s['people'][q]['home'] == s['people'][me]['home']]; q = l[roll(s, len(l), 'snap', me, s['t'], s['slots'])]; rel_add(s, q, me, H['hurt'], -4); load_add(s, q, 40); note(s, 'snapped', [me, q], who=q, by=me)
    load_add(s, me, H['load']); note(s, 'cope', [me], habit=h); return {}
def op_quit(s, me, a):
    """戒掉一個習慣：很難受，但不再每旬扣。"""
    h = a.get('habit'); need(h in s['people'][me]['hab'], 'BAD_ARGS'); s['people'][me]['hab'] = [x for x in s['people'][me]['hab'] if x != h]; load_add(s, me, 60 if BD['habits'][h]['good'] else 110); note(s, 'quit', [me], habit=h); return {}
def add_habit(s, p, h):
    if h not in s['people'][p]['hab']: s['people'][p]['hab'] = sorted(s['people'][p]['hab'] + [h])
def settle(s, i):
    """謀劃到頭，擲一次決定成敗。"""
    z = s['schemes'].pop(i); me, p, k = z['who'], z['to'], z['k']; ok = roll(s, 100, 'plot', i, s['t']) < chance(score(s, me, k, p)); got = ''
    if allowed(s, me, k, p) not in ('', 'TOO_SOON', 'TOO_FAR'): note(s, 'plot-void', [me], who=p, act=k); return
    if k in ('sway', 'befriend', 'court'):
        if ok:
            rel_add(s, p, me, 16, 14); rel_add(s, me, p, 6, 10)
            if k == 'befriend': set_tie(s, me, p, 'friend'); remember(s, p, me, 'friend'); load_add(s, me, -60); load_add(s, p, -60)
            elif k == 'court': set_tie(s, me, p, 'lover'); remember(s, p, me, 'lover'); load_add(s, me, -100); load_add(s, p, -100)
            else: remember(s, p, me, 'swayed')
        else: rel_add(s, p, me, -3, -3); load_add(s, me, 25)
    elif k == 'probe' and ok:
        l = [f for f in sorted(s['facts']) if BD['about'].get(f) == p and not knows(s, me, f) and s['facts'][f]] + [f for f in sorted(s['facts']) if knows(s, p, f) and not knows(s, me, f)]; got = l[0] if l else 'none'
        if l: tell(s, got, me)
    elif k == 'rumor' and ok:
        for q in sorted(s['people']):
            if q not in (me, p) and not kin(s, p, q): rel_add(s, q, p, -9, -2)
        load_add(s, p, 60)
    elif k == 'oust' and ok:
        for o in sorted(s['offices']):
            if s['offices'][o] == p: replace(s, o, me); break
        rel_add(s, p, me, -30, -20); set_tie(s, me, p, 'rival')
    if not ok and k in ('probe', 'rumor', 'oust'): load_add(s, me, 30)
    note(s, 'plot-ok' if ok else 'plot-fail', [me], who=p, act=k, fact=got if got != 'none' else '', none=int(got == 'none'))
def plots(s):
    for i in sorted(s['schemes']):
        z = s['schemes'][i]; me, p, k = z['who'], z['to'], z['k']; z['done'] += speed(s, me, k); load_add(s, me, 12 if BD['acts'][k].get('secret') else 5)
        if BD['acts'][k].get('secret') and roll(s, 100, 'spot', i, s['t']) < spotted(s, me, p):
            del s['schemes'][i]; rel_add(s, p, me, -16, -10); load_add(s, me, 50)
            if rel(s, p, me)[1] < 25 and not kin(s, me, p): set_tie(s, me, p, 'rival')
            if p == s['ctrl'] and k == 'rumor': spawn(s, 'EV36', p, s['people'][p]['home'], me)
            note(s, 'plot-caught', [me, p], who=p, by=me, act=k); continue
        if z['done'] >= 100: settle(s, i)
def burden(s, p):
    """每旬壓在心上的事：守著的祕密、職務、債，還有失去的人。"""
    return (s['mourn'][p]['n'] if p in s['mourn'] else 0) + (7 if any(BD['about'][f] == p and len(s['facts'].get(f, [])) < 4 for f in sorted(BD['about']) if s['facts'].get(f)) else 0) + (12 if p in (s['offices']['chiefA'], s['offices']['chiefB']) else 4 if p in s['offices'].values() else 0) + (8 if p == 'lu-yuan' and s['debt'] > 0 else 0)
def minds(s):
    """每旬：習慣、伴侶與朋友的影響，壓力過線的崩潰，非玩家自己的盤算。"""
    for p in sorted(s['people']):
        q = s['people'][p]; d = 0
        for h in q['hab']: d += -5 if BD['habits'][h]['good'] else BD['habits'][h]['daily']
        d += burden(s, p) - 2 * min(3, sum(1 for x in sorted(s['people']) if x != p and tie(s, p, x) in ('friend', 'lover'))) - (8 if spouse(s, p) not in ('', 'gone') else 0)
        d += 6 * min(3, sum(1 for x in sorted(s['people']) if x != p and tie(s, p, x) == 'rival'))
        if d: load_add(s, p, d)
        b = bears(s, p)
        if b < q['brk'] and q['load'] < [250, 550, 750][q['brk'] - 1]: q['brk'] -= 1
        if b > q['brk'] and p != s['ctrl'] and grown(s, p):
            q['brk'] = b; bad = temper(s, p, 'think') + temper(s, p, 'faith') < 30; l = [h for h in sorted(BD['habits']) if bool(BD['habits'][h]['good']) != bad and h not in q['hab']]
            if l: h = l[roll(s, len(l), 'habit', p, s['t'])]; add_habit(s, p, h); note(s, 'npc-break', '*' if bad else [x for x in sorted(s['people']) if x != p and rel(s, p, x)[1] >= 45], who=p, habit=h)
            load_add(s, p, -140)
    c = s['ctrl']; busy = {z['who'] for z in s['schemes'].values()}
    for p in sorted(s['people']):
        if p == c or not grown(s, p) or p in busy or s['t'] < 3: continue
        n = roll(s, 100, 'mind', p, s['t'])
        if n >= 16: continue
        if temper(s, p, 'gain') >= 40 and temper(s, p, 'faith') <= -20:
            if c in s['people'] and secrets(s, p, c) and not hook(s, p, c) and not any(f'EV34:{p}' == x for x in s['asked']): s['asked'] = s['asked'] + [f'EV34:{p}']; s['hooks'][p + '>' + c] = [1, 'secret', s['t']]; spawn(s, 'EV34', c, s['people'][c]['home'], p)
            else:
                l = [q for q in sorted(s['people']) if q != p and grown(s, q) and s['people'][q]['home'] == s['people'][p]['home'] and not secrets(s, p, q)]
                if l: attempt(s, p, 'plot', dict(to=l[roll(s, len(l), 'target', p, s['t'])], k='probe'))
        elif temper(s, p, 'care') >= 40 and any(s['people'][q]['load'] >= 500 for q in s['people'] if q != p):
            q = max((q for q in sorted(s['people']) if q != p), key=lambda q: s['people'][q]['load']); load_add(s, q, -70); rel_add(s, q, p, 4, 6); note(s, 'visited', [q], who=q, by=p)
        elif s['t'] - s['cool'].get('ask', -9) < 5: pass
        elif c in s['people'] and grown(s, c) and not kin(s, p, c) and rel(s, p, c)[0] >= 45 and tie(s, p, c) == '' and f'EV33:{p}' not in s['asked']: s['asked'] = s['asked'] + [f'EV33:{p}']; s['cool']['ask'] = s['t']; spawn(s, 'EV33', c, s['people'][c]['home'], p)
        elif c in s['people'] and grown(s, c) and not kin(s, p, c) and rel(s, p, c)[0] >= 70 and tie(s, p, c) in ('', 'friend') and not spouse(s, p) and not spouse(s, c) and L.sex(s, c) in L.likes(s, p) and f'EV35:{p}' not in s['asked']: s['asked'] = s['asked'] + [f'EV35:{p}']; s['cool']['ask'] = s['t']; spawn(s, 'EV35', c, s['people'][c]['home'], p)
        elif c in s['people'] and tie(s, p, c) == 'rival': attempt(s, p, 'plot', dict(to=c, k='rumor'))
        elif temper(s, p, 'social') >= 20:
            l = sorted((q for q in s['people'] if q not in (p, c) and grown(s, q) and tie(s, p, q) == '' and not kin(s, p, q)), key=lambda q: (-rel(s, q, p)[0], q))
            if l: attempt(s, p, 'plot', dict(to=l[0], k='befriend'))


# ---------- 非玩家 ----------
def attempt(s, who, op, a):
    if who not in s['people']: return False
    try: OPS[op](s, who, a); return True
    except Rejected: return False


def npc_chief(s, v):
    me = holder(s, v); x = s['vill'][v]; ac = s['acc'][v]; o = outlook(s, v, me, 1); t = s['t']
    if s['pact']['st'] == 'ON' and v == 'A' and temper(s, me, 'faith') >= 0: s['gateA'] = max(0, s['flow'] * s['pact']['share'] // 100 - private_known(s, me))
    elif s['pact']['st'] != 'ON' and v == 'A': s['gateA'] = 999
    x['focus'] = 'build' if active(s, v) and (not o or o['last'] >= 4) else 'farm'
    for i in sorted(s['petitions']):
        Q = s['petitions'][i]
        if Q['v'] == v and Q['st'] == 'OPEN' and t > Q['t']:
            if Q['kind'] == 'pact': return attempt(s, me, 'answer', dict(id=i, yes=1))
            if active(s, v) and Q['kind'] != 'private': continue
            if attempt(s, me, 'answer', dict(id=i, yes=1 if Q['kind'] != 'private' or rel(s, me, Q['by'])[1] >= 35 else 0)): return True
    if s['pact']['st'] == 'OFFER' and s['pact']['to'] == me and t > s['pact']['t']:
        mine_ = s['pact']['share'] if v == 'A' else 100 - s['pact']['share']
        score = mine_ + temper(s, me, 'care') // 4 + rel(s, me, s['pact']['by'])[1] // 3 + (12 if v == 'A' and s['pact']['help'] else 0) + (15 if v == 'B' else 0)
        return attempt(s, me, 'pact_answer', dict(yes=int(score >= 80)))
    if v == 'B' and s['pact']['st'] in ('NONE', 'BROKEN') and o and o['last'] < 5 and t >= 5 and t % 4 == 1 and season(t) == 0: return attempt(s, me, 'pact_offer', dict(share=50, help=0))
    if s['alarm'] and v == 'B' and not s['evac'] and (knows(s, me, 'old-record') or flag(s, 'warned_B') or roll(s, 100, 'guts', t) < 35): return attempt(s, me, 'evac', {})
    if o and o['last'] < 4:
        for i in sorted(s['contracts']):
            c = s['contracts'][i]
            if c['buyer'] == v and c['st'] == 'OFFER' and c['price'] * 10 <= c['q'] * 7 and ac['cash'] >= c['price']: return attempt(s, me, 'accept', dict(id=i))
        if ac['cash'] >= 30 and not s['road'] and o['last'] < 3 and not any(z['acct'] == v and z['item'] == 'grain' for z in s['orders'].values()): return attempt(s, me, 'buy', dict(v=v, item='grain', q=(ac['cash'] - 6) // (market(t) + 2) * 10))
    if not active(s, v):
        k = ''
        if s['road'] and ac['mat'] >= 8 and v == 'A': k = 'road'
        elif knows(s, me, 'old-record') and t < s['floodAt'] and t >= 8 and x['levee'] < 100: k = 'levee'
        elif x['neck'] == 'water' and x['canal'] < 2 and t >= 4 and season(t) == 0: k = 'canal'
        elif flag(s, 'hit_' + v) and x['beds'] < pop(x): k = 'house'
        elif t > 24 and not x['clinic']: k = 'clinic'
        if k and ac['mat'] >= W['projects'][k]['mat'] and attempt(s, me, 'project', dict(v=v, kind=k)): return True
    if ac['med'] < 2 and ac['cash'] >= 16: return attempt(s, me, 'buy', dict(v=v, item='med', q=2))
    if ac['mat'] < 20 and ac['cash'] >= 40: return attempt(s, me, 'buy', dict(v=v, item='mat', q=12))
    if x['leveec'] < 60 and ac['mat'] >= 10: return attempt(s, me, 'mend', dict(v=v, what='levee'))
    return False


def npcs(s):
    t, me = s['t'], s['ctrl']
    for v in ('A', 'B'):
        if holder(s, v) != me: npc_chief(s, v)
    if me != 'lu-yuan':
        a = s['acc']['lu']; o = outlook(s, 'B', 'lu-yuan', 1)
        if t % 2 == 0 and not s['road']: move(s, '#craft', 'lu', 'cash', 4)
        live = [c for c in s['contracts'].values() if c['seller'] == 'lu' and c['st'] in ('OFFER', 'ACCEPT', 'MOVE')]
        if o and o['last'] < 5 and a['grain'] >= 30 and not live and t != 2: attempt(s, 'lu-yuan', 'offer', dict(buyer='B', q=30, price=18))
        elif a['grain'] < 30 and a['cash'] >= 20 and season(t) == 0 and not any(z['acct'] == 'lu' for z in s['orders'].values()): attempt(s, 'lu-yuan', 'imp', dict(q=40))
        if a['cash'] >= 30 and s['debt'] > 0: attempt(s, 'lu-yuan', 'repay', dict(q=10))
        for i in sorted(s['contracts']):
            c = s['contracts'][i]
            if c['buyer'] == 'lu' and c['st'] == 'OFFER' and c['price'] * 10 <= c['q'] * 4 and a['cash'] >= c['price'] + 10: attempt(s, 'lu-yuan', 'accept', dict(id=i))
    if me != 'shen-he':
        if t == 3 and not any(p['kind'] == 'canal' for p in s['petitions'].values()): attempt(s, 'shen-he', 'petition', dict(kind='canal'))
        if t % 3 == 0: s['flags']['tend'] = 1
        if s['acc']['shen']['grain'] >= 40: attempt(s, 'shen-he', 'sell_home', dict(q=20))
    if t == 3: tell(s, 'med-low', 'bob')
    if t == 14 and rel(s, 'bob', 'xu-zhiwei')[1] >= 45: tell(s, 'old-record', 'bob')


# ---------- 世界 ----------
def arrivals(s):
    t = s['t']
    for i in sorted(s['orders']):
        z = s['orders'][i]
        if t >= z['due'] and not s['road']: move(s, 'transit', z['acct'], z['item'], z['q']); note(s, 'arrive', [owner(s, z['acct'])], item=z['item'], q=z['q']); del s['orders'][i]
    for i in sorted(s['contracts']):
        c = s['contracts'][i]
        if c['st'] == 'MOVE' and t >= c['due']:
            if s['road'] and 'A' in (c['seller'], c['buyer'], 'A' if c['seller'] == 'lu' else ''): continue
            move(s, 'transit', c['buyer'], 'grain', c['q']); move(s, 'transit', c['seller'], 'cash', c['price']); c['st'] = 'DONE'; bump(s, 'deals'); rel_add(s, owner(s, c['buyer']), owner(s, c['seller']), 6, 4); note(s, 'deliver', [owner(s, c['seller']), owner(s, c['buyer'])], id=i, q=c['q'])
        elif c['st'] == 'OFFER' and t >= c['exp']: c['st'] = 'EXPIRED'; note(s, 'expired', [owner(s, c['seller'])], id=i)
        elif c['st'] == 'ACCEPT' and t >= c['exp'] + 2: move(s, 'transit', c['buyer'], 'cash', c['price']); c['st'] = 'EXPIRED'; rel_add(s, owner(s, c['buyer']), owner(s, c['seller']), -12, -4); note(s, 'expired', [owner(s, c['seller']), owner(s, c['buyer'])], id=i)
    for i in sorted(s['drafts']):
        if t >= s['drafts'][i]['exp']: del s['drafts'][i]
    if s['pact']['st'] == 'OFFER' and t >= s['pact']['t'] + 3: s['pact']['st'] = 'NONE'; note(s, 'pact-old', [s['pact']['by'], s['pact']['to']])


def flood(s):
    t = s['t']; s['water'] = max(0, s['water'] - 1); s['alarm'] = int(t == s['floodAt'] - 1)
    if s['alarm']: note(s, 'alarm', '*')
    if s['evac'] and t >= s['evac']['t'] + 5 or (s['evac'] and t > s['floodAt'] + 2): s['evac'] = {}; note(s, 'home', '*')
    if t != s['floodAt']: return
    s['water'] = 2; worst = 0
    for v in ('A', 'B'):
        x = s['vill'][v]; dmg = max(0, x['height'] * s['era'].get('sky', (100, 100))[1] // 100 - x['levee'] * x['leveec'] // 100); worst = max(worst, dmg)
        if v == 'B' and (s['evac'] or dmg < 25): s['flags']['evac_ok'] = 1
        if not dmg: note(s, 'held', '*', v=v); continue
        s['flags']['hit_' + v] = dmg; x['wet'] = 1 + dmg // 30; x['canalc'] = max(10, x['canalc'] - dmg // 2); x['leveec'] = max(20, x['leveec'] - 30)
        x['beds'] = max(20, x['beds'] - dmg // (1 if v == 'B' else 3)); lost = move(s, v, '#lost', 'grain', s['acc'][v]['grain'] * dmg // 300); x['health'] = max(10, x['health'] - dmg // (6 if s['evac'] else 3)); dead = 0
        if v == 'A' and dmg >= 20: s['flags']['lost_A'] = 1
        if v == 'B' and not s['evac'] and dmg >= 25: dead = 2 + dmg // 12; die(s, v, dead)
        note(s, 'flood', '*', v=v, dmg=dmg, grain=lost, dead=dead)
    s['road'] = 1 if worst else 0; s['flags']['road_t'] = t + 3 + worst // 8
    if s['evac']:
        out = max(0, s['evac']['n'] - s['evac']['beds']); s['vill']['B']['health'] = max(10, s['vill']['B']['health'] - out // 6)


def die(s, v, n):
    x = s['vill'][v]; e = min(n, max(0, x['elders'] - 3)); x['elders'] -= e; a = min(n - e, max(0, x['adults'] - 12)); x['adults'] -= a; x['dead'] += e + a; bump(s, 'deaths', e + a)


def fields(s):
    f = s['flow']; A, B = s['vill']['A'], s['vill']['B']; P = s['pact']; priv = max(0, flag(s, 'private')) if s['t'] < 12 else 0
    per = {v: 4 - (x['canal'] if x['canalc'] >= 50 else max(0, x['canal'] - 1)) for v, x in (('A', A), ('B', B))}
    want = {v: 0 if s['vill'][v]['wet'] else s['vill'][v]['plots'] * per[v] for v in ('A', 'B')}
    a = min(want['A'], s['gateA'], f); b = min(want['B'], max(0, f - a - priv)); A['take'], B['take'] = a, b; s['flags']['breach_now'] = 0
    if P['st'] == 'ON':
        if a + priv <= f * P['share'] // 100 + 1 or b >= want['B']: bump(s, 'pact_kept')
        else:
            s['flags']['breach_now'] = 1; bump(s, 'breach'); rel_add(s, holder(s, 'B'), holder(s, 'A'), -5, 0)
            if flag(s, 'breach') >= 5 and rel(s, holder(s, 'B'), holder(s, 'A'))[1] < 25: P['st'] = 'BROKEN'; note(s, 'pact-broken', '*')
    for v in ('A', 'B'):
        x = s['vill'][v]; labor = x['adults'] * (50 + x['health'] // 2) // 100
        if v == 'B' and s['evac']: labor = labor * 40 // 100
        if v == 'B' and P['st'] == 'ON' and P['help'] and active(s, 'A') and not s['road']: labor -= 6
        labor -= min(labor, sum(1 for p in s['policies'].values() if p['v'] == v and p['lv'])); care = min(labor, x['kids'] // 5 + (6 if x['focus'] == 'care' else 0)); labor -= care
        can = min(x['plots'] * 100, x['take'] * 100 // per[v]) if want[v] else 0
        jobs = active(s, v); first = min(labor // 2, 24) if x['focus'] == 'build' and jobs else 0; crew = min(labor - first, (can * 3 + 99) // 100); real = min(can, crew * 100 // 3); left = labor - crew + (skill(s, s['offices']['engineer'], 'build') // 25 if v == 'A' and jobs else 0)
        x['green'] = real // x['plots']; x['neck'] = 'flood' if x['wet'] else 'labor' if real < can else 'water' if can < x['plots'] * 100 else 'land'
        got = real * W['yield'] // 100; home = 0
        if v == 'A':
            home = got // 10 * 6 // 10 + (3 if flag(s, 'tend') and got else 0) + (1 if flag(s, 'helper') and got else 0) + (2 * priv if can < x['plots'] * 100 else 0)
            got -= got // 10 * 6 // 10; move(s, '#harvest', 'shen', 'grain', home); s['flags']['tend'] = 0
        got -= L.earn(s, v, real * W['yield'] // 100)
        move(s, '#harvest', v, 'grain', got); x['hist'] = (x['hist'] + [got])[-6:]
        if v == 'A' and P['st'] == 'ON' and P['help'] and jobs and not s['road']: left += 6
        for i in jobs: s['projects'][i]['done'] += left; left = 0; finish(s, i)
        move(s, '#craft', v, 'cash', left // 6)
        x['canalc'] = max(0, x['canalc'] - 2); x['leveec'] = max(0, x['leveec'] - 1); x['wet'] = max(0, x['wet'] - 1)


def eat(s):
    for v in ('A', 'B'):
        x = s['vill'][v]; n = pop(x) - (L.shen_n(s) if v == 'A' else 0) - L.house(s, v); ate = move(s, v, '#eat', 'grain', n); short = n - ate; x['short'] = short
        x['hungry'] = x['hungry'] + 1 if short * 10 > n else 0
        d = -(short * 14 // n) if short else 2 + (3 if x['clinic'] else 0) + (1 if x['focus'] == 'care' else 0)
        if x['health'] < 75 and s['acc'][v]['med']: move(s, v, '#use', 'med', 1); d += 4
        x['health'] = clamp(x['health'] + d, 5, 95)
        over = s['acc'][v]['grain'] - W['spoil']['cycles'] * n
        if over > 0: move(s, v, '#rot', 'grain', over * W['spoil']['permille'] // 1000)
        if short: bump(s, 'short_' + v, short); note(s, 'short', '*', v=v, q=short)
        if x['health'] < 35 and short: dead = 1 + (35 - x['health']) // 15; die(s, v, dead); note(s, 'died', '*', v=v, n=dead)
        if x['hungry'] >= 3 and x['adults'] > 20: x['adults'] -= 2; x['left'] += 2; note(s, 'leave', '*', v=v, n=2)
        if s['t'] % 9 == 8 and x['health'] >= 60: x['kids'] += 1; x['born'] += 1; note(s, 'born', '*', v=v)
        for p in sorted(s['people']):
            if s['people'][p]['home'] == v: load_add(s, p, ((20 if short * 5 > n else 5) if short else -6) + weather(s, p))
    L.eat_me(s)
    n = L.shen_n(s)
    if move(s, 'shen', '#eat', 'grain', n) < n: bump(s, 'hungry_shen'); load_add(s, 'shen-he', 60); note(s, 'hungry', ['shen-he'])


def weather(s, p):
    """體質只影響累不累，不影響能不能做決定。"""
    z = season(s['t'])
    return 0 if z == 1 else (-3 if has(s, p, 'T07' if z == 0 else 'T08') else 3 if has(s, p, 'T08' if z == 0 else 'T07') or (z == 0 and has(s, p, 'T16')) else 0)


def step(s):
    """推進一旬。先到貨與非玩家，再委託，再自然與田地，最後事件。"""
    need(s['t'] < END, 'ENDED'); need(not L.waiting(s, s['ctrl']), 'IN_LABOR')
    for i in sorted(s['labor']): L.auto(s, i)
    arrivals(s); npcs(s); plots(s); minds(s); run_policies(s); flood(s)
    if s['road'] and s['t'] >= flag(s, 'road_t'): s['road'] = 0; note(s, 'road-open', '*')
    fields(s); eat(s); L.carry(s); L.tries(s); L.infants(s); L.childbed(s); L.farewells(s)
    s['t'] += 1; s['slots'] = L.slots(s)
    if s['t'] < END: s['flow'] = flow_at(s, s['t'])
    L.begin(s); L.tally(s)
    events(s)
    return dict(t=s['t'])


def check(s):
    need(totals(s) == s['init'], 'LEDGER')
    for a in s['acc'].values(): need(all(type(a[i]) is int and a[i] >= 0 for i in ITEMS), 'NEGATIVE')
    for x in s['vill'].values(): need(pop(x) == x['pop0'] + x['born'] - x['dead'] - x['left'], 'PEOPLE')
    m = {i: 0 for i in ITEMS}
    for z in s['orders'].values(): m[z['item']] += z['q']
    for c in s['contracts'].values():
        if c['st'] in ('ACCEPT', 'MOVE'): m['cash'] += c['price']
        if c['st'] == 'MOVE': m['grain'] += c['q']
    need(m == s['acc']['transit'], 'TRANSIT')


OPS = {k[3:]: f for k, f in list(globals().items()) if k.startswith('op_')}
from src import life_candidate as L  # noqa: E402  人的來處；載入後把自己的指令登記進 OPS 與 COST


def test_goal(s, g):
    x = s
    for k in g['test'][0].split('.'):
        x = x[int(k)] if isinstance(x, list) else x.get(k, [10, 35] if '>' in k else 0)
    return x >= g['test'][2] if g['test'][1] == '>=' else x <= g['test'][2]
def goals(s, who):
    w = s['who'].get('me' if who == 'mate' else who, {}).get('wish')
    return [dict(id=g, ok=int(test_goal(s, L.T['wish'][g]))) for g in w] if w else [dict(id=g['id'], ok=int(test_goal(s, g))) for g in EV['goals'].get(who, EV['goals']['observer'])]


# ---------- 只給看得到的 ----------
def view(s, who):
    """畫面、引導與提示的唯一資料來源。藏起來的事實改變時，這裡的輸出不能變。"""
    obs = who not in s['people']; home = '' if obs else s['people'][who]['home']; out = dict(t=s['t'], season=season(s['t']), flow=s['flow'], road=s['road'], water=s['water'], alarm=s['alarm'], who=who, slots=s['slots'], evac=dict(s['evac']), end=int(s['t'] >= END), home=home)
    out['vill'] = {}
    for v in ('A', 'B'):
        x = s['vill'][v]; mine_ = not obs and holder(s, v) == who; near = v == home
        r = {k: x[k] for k in ('kids', 'adults', 'elders', 'plots', 'canal', 'levee', 'beds', 'clinic', 'wet', 'green')}; r['chief'] = holder(s, v)
        r['job'] = [dict(id=i, **{k: s['projects'][i][k] for k in ('kind', 'done', 'work')}) for i in active(s, v)]
        if near or mine_: r.update(health=x['health'], neck=x['neck'], take=x['take'], short=x['short'], hist=list(x['hist']), canalc=x['canalc'], leveec=x['leveec'], focus=x['focus'], place=x['place'], grain=seen_stock(s, v, 'grain', who)); o = outlook(s, v, who, 3) or outlook(s, v, who, 1); r['look'] = o
        if mine_: r.update({k: seen_stock(s, v, k, who) for k in ITEMS}); r['audit'] = flag(s, 'audit_' + v); r['gap'] = int(knows(s, who, 'book-cash') and s['book'][v]['cash'] > 0 or knows(s, who, 'book-grain') and s['book'][v]['grain'] > 0)
        out['vill'][v] = r
    out['acc'] = {k: dict(s['acc'][k]) for k in ('shen', 'lu', 'ye', 'me') if k in s['acc'] and owner(s, k) == who}
    P = s['pact']; out['pact'] = dict(P) if P['st'] in ('ON', 'BROKEN') or who in (P['by'], P['to']) else dict(st='NONE', by='', to='', share=50, help=0, t=0); out['pact']['kept'] = flag(s, 'pact_kept')
    if obs: out['people'] = {p: dict(home=s['people'][p]['home'], age=s['people'][p]['age'], dna=s['people'][p]['dna']) for p in sorted(s['people'])}
    else:
        out['people'] = {}
        for p in sorted(s['people']):
            q = s['people'][p]; r = rel(s, p, who); m = rel(s, who, p); d = dict(home=q['home'], age=q['age'], dna=q['dna'], close=m[0], trust=m[1])
            if p == who or m[0] >= 20: d['traits'] = list(q['traits']); d['temper'] = list(q['temper']); d['skill'] = list(q['skill'])
            if p == who or m[1] >= 40: d['load'] = q['load'] // 100 * 100 if p != who else q['load']
            if p == who or r[1] >= 45: d['mem'] = [z for z in s['mem'].get(p, []) if z[1] == who or p == who]; d['back'] = r[1]
            out['people'][p] = d
        out['facts'] = [f for f in sorted(s['facts']) if knows(s, who, f)]
    out['deals'] = {i: dict(c) for i, c in s['contracts'].items() if who in (owner(s, c['seller']), owner(s, c['buyer'])) and c['st'] in ('OFFER', 'ACCEPT', 'MOVE')}
    out['orders'] = [dict(z) for i, z in sorted(s['orders'].items()) if owner(s, z['acct']) == who]
    out['ev'] = {i: dict(x) for i, x in s['ev'].items() if x['who'] == who}; out['petitions'] = {i: dict(q) for i, q in s['petitions'].items() if who in (q['by'], holder(s, q['v'])) and (q['st'] == 'OPEN' or q['by'] == who)}
    out['policies'] = {i: {k: p[k] for k in p} for i, p in s['policies'].items() if p['owner'] == who}; out['drafts'] = {i: dict(d) for i, d in s['drafts'].items() if d['who'] == who}
    out['plog'] = [z for z in s['plog'] if z[1] in out['policies']][-60:]; out['log'] = [z for z in s['log'] if z['to'] == '*' or who in z['to']]
    if who == 'shen-he': out['mine'] = dict(private=flag(s, 'private'), clear=flag(s, 'canal_clear'), school=flag(s, 'school'), tend=flag(s, 'tend'), signs=list(s['signs']))
    if who == 'lu-yuan': out['mine'] = dict(debt=s['debt'], clear=flag(s, 'promise_clear'))
    if not obs:
        out['ties'] = {q: tie(s, who, q) for q in sorted(s['people']) if tie(s, who, q)}; out['wed'] = sorted(k for k in s['ties'] if s['ties'][k] == 'spouse'); out['hooks'] = {q: s['hooks'][who + '>' + q][0] for q in sorted(s['people']) if who + '>' + q in s['hooks']}; out['owed'] = [q for q in sorted(s['people']) if q + '>' + who in s['hooks'] and s['hooks'][q + '>' + who][1] != 'secret']
        out['schemes'] = {i: dict(z, step=speed(s, who, z['k'])) for i, z in s['schemes'].items() if z['who'] == who}; out['hab'] = list(s['people'][who]['hab']); out['brk'] = s['people'][who]['brk']; out['burden'] = burden(s, who); out['offices'] = dict(s['offices'])
    if who in ('me', 'mate'): out['mine'] = dict(tend=flag(s, 'tend_me'), jk=s['who'][who]['jk'], signs=list(s['signs']), tries=len(s['try']))
    L.look(s, who, out); out['price'] = market(s['t']); out['goals'] = goals(s, who)
    return out


# ---------- 一局：指令紀錄就是存檔 ----------
class Game:
    def __init__(self, seed='river-valley-1', ctrl='shen-he', cmds=(), looks=None, made=None, era=None):
        self.first = ctrl; self.looks = dict(looks or {}); self.made = copy.deepcopy(made); self.s = genesis(seed, ctrl, self.looks, self.made, era); self.era = dict(self.s['era']); self.cmds = []
        for c in cmds: self.send(*c)
    def send(self, op, a=None):
        """失敗時世界完全不變。"""
        a = a or {}; s = copy.deepcopy(self.s)
        if op == 'step': r = step(s)
        elif op == 'switch':
            need(type(a.get('to')) is str and a['to'] in s['people'] and (L.meta(s, a['to']).get('playable') or a['to'] == 'mate' and 'me' in s['gone']) or a.get('to') == 'observer', 'BAD_ARGS'); s['ctrl'] = a['to'] if a['to'] in s['people'] else 'observer'; s['slots'] = max(1, L.slots(s)) if s['over'] else min(s['slots'], 1); s['over'] = ''; r = {}
        else: r = do(s, s['ctrl'], op, a)
        s['v'] += 1; check(s); self.s = s; self.cmds.append([op, a]); return r
    def save(self): return dict(schema=3, era=dict(self.era), made=copy.deepcopy(self.made), seed=self.s['seed'], first=self.first, looks=dict(self.looks), cmds=copy.deepcopy(self.cmds), digest=digest(self.s))
    @staticmethod
    def load(d):
        g = Game(d['seed'], d['first'], d['cmds'], d.get('looks'), d.get('made'), d.get('era')); need(digest(g.s) == d['digest'], 'SAVE_MISMATCH'); return g

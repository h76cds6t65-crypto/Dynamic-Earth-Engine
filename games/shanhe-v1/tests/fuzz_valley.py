"""產生可重現的亂數指令串，包含大量不合法指令。Python 與 JavaScript 共用同一份。"""
import json, random, sys
from src import valley_candidate as V, life_candidate as L, genome_candidate as G

def bonds(s, r, pid, P):
    B = V.BD; me = s['ctrl']; near = r.choice([q for q in ('alice', 'zhou-mu', 'lu-yuan', 'ye-lan', 'shen-miao', 'shen-he') if q != me]); q = r.choice([pid, near, near]); hab = (s['people'][me]['hab'] if me in s['people'] else []) or sorted(B['habits'])
    return [('plot', dict(to=q, k=r.choice(sorted(B['acts'])))), ('plot', dict(to=q, k=r.choice(['sway', 'befriend', 'court', 'probe', 'rumor', 'oust']))), ('plot', dict(to=near, k=r.choice(['probe', 'court', 'befriend']))), ('drop', dict(id=r.choice(sorted(s['schemes']) or ['none']))), ('gift', dict(to=q)), ('reconcile', dict(to=q)), ('favor', dict(to=q, want=r.choice(['sign', 'work', 'loan', 'x']))),
        ('propose', dict(to=q)), ('hearth', dict(to=q)), ('teach', dict(to=q, skill=r.choice(sorted(V.SKILL)))), ('praise', dict(to=q)), ('scold', dict(to=q)), ('appoint', dict(to=q, office=r.choice(sorted(B['officeText'])))), ('blackmail', dict(to=q)), ('expose', dict(to=q)),
        ('feast', dict(guests=r.sample(P, r.randint(0, 5)))), ('cope', dict(habit=r.choice(hab))), ('cope', dict(habit=r.choice(hab))), ('quit', dict(habit=r.choice(sorted(B['habits']))))]

def someone(r, k, age=None):
    return dict(name=r.choice(['河生', '阿寶', 'Mira', '小雨']), sex=r.choice('fm'), age=age or r.randint(18, 60), job=r.choice(sorted(L.T['jobs'])), temper=[r.randint(-60, 60) for _ in range(8)], skill=[r.randint(0, 70) for _ in range(8)], dna=G.encode(G.founder(k, 'x', V.W['pool'])))
def maker(r, k):
    m = someone(r, k); m.update(home=r.choice('AB'), likes='mf', path=[r.choice(sorted(z)) for z in L.T['path']], born={q: r.choice(sorted(L.T['born'][q])) for q in ('year', 'kind', 'by', 'place')}, wish=r.sample(sorted(L.T['wish']), r.randint(1, 4)), mate=None); m['born']['se'] = r.randint(0, 2)
    if r.random() < .8: m['mate'] = someone(r, k + 'm', r.randint(18, 40)); m['mate']['sex'] = 'm' if m['sex'] == 'f' else 'f'; m['mate']['preg'] = r.choice([0, 0, 2, 8, 15, 23])
    return m

def lives(s, r, pid):
    me = s['ctrl']; P = sorted(s['people']); b = [c for c in P if 'baby' in s['people'][c]] or ['none']; i = r.choice(sorted(s['preg']) or ['none']); c = r.choice(b); q = r.choice([p for p in ('mate', 'me', 'bob', 'he-an') if p in P])
    l = [('family', dict(to=q)), ('family', dict(to=r.choice(P))), ('family_off', dict(to=q)), ('tell_preg', dict(id=i, to=pid)), ('prenatal', dict(id=i)), ('nourish', dict(id=i)), ('ease', dict(id=i, on=r.choice([0, 1, 2]))), ('plan_birth', dict(id=i, by=r.choice(['he-an', 'shen-po', pid]))), ('hold', dict(to=c)), ('hold', dict(to=pid)), ('visit', dict(to=c)),
         ('prepare', dict(id=i, k=r.choice(sorted(L.T['tools'])))), ('prepare', dict(id=i, k=r.choice(L.era(s)['tools']))), ('tend_ill', dict(to=r.choice(sorted(s['bed']) or [pid]))), ('bury', dict(id=r.choice(sorted(s['gone']) or ['none']), k=r.choice(['plain', 'full', 'x']))), ('switch', dict(to=r.choice(['mate', 'me', 'shen-he']))) if s['over'] else ('ease', dict(id=i, on=1)),
         ('care_plan', dict(to=c, feed=r.choice(['milk', 'aunt', 'gruel', 'x']), night=r.choice(['mother', 'turns', 'elder']))), ('talk', dict(to=c)), ('gift', dict(to=c))]
    l += [('bury', dict(id=g, k=r.choice(['plain', 'full']))) for g, z in sorted(s['gone'].items()) if not z['bury'] and me in z['near']] * 12 + [('tend_ill', dict(to=m)) for m, z in sorted(s['bed'].items()) if z['fever']] * 12
    w = L.waiting(s, me)
    if w: x = s['labor'][w]['x']; l += [('labor', dict(id=w, k=r.choice(L.lab_opts(x) or ['name']), name=r.choice(['小河', '阿 寶', 'Ana', '', '', '123', ' 雨'])))] * 30 + [('labor', dict(id=w, k='auto'))] * 6 + [('labor', dict(id=w, k=r.choice(sorted(L.T['acts']))))] * 3
    return l

def moves(g, r):
    s = g.s; P = sorted(s['people']); v = r.choice('AB'); ids = lambda k: sorted(s[k]) or ['none']; pid = r.choice(P)
    return r.choice([
        ('talk', dict(to=pid)), ('talk', dict(to=pid)), ('tell', dict(to=pid, fact=r.choice(sorted(s['facts'])))), ('rest', {}), ('volunteer', dict(project=r.choice(ids('projects')))), ('tend', {}),
        ('petition', dict(kind=r.choice(['canal', 'clinic', 'levee', 'private', 'x']))), ('sign', dict(who=pid)), ('sign', dict(who=pid)), ('sell_home', dict(q=r.choice([10, 15, 20]))), ('haul', {}), ('imp', dict(q=r.choice([20, 40, 400]))),
        ('repay', dict(q=r.randint(-1, 20))), ('project', dict(v=v, kind=r.choice(sorted(V.W['projects'])))), ('project', dict(v='A', kind=r.choice(sorted(V.W['projects'])))), ('cancel', dict(id=r.choice(ids('projects')))), ('focus', dict(v=v, mode=r.choice(['farm', 'build', 'care', 'z']))),
        ('place', dict(v='A', place=r.choice(sorted(V.W['places'])))), ('gate', dict(q=r.choice([-1, 0, 20, 25, 30, 999]))), ('pact_offer', dict(share=r.choice([10, 40, 50, 60]), help=r.randint(0, 1))), ('pact_answer', dict(yes=r.randint(0, 1))),
        ('offer', dict(buyer=r.choice(['A', 'B', 'lu', 'shen']), q=r.choice([10, 30, 60, 7]), price=r.randint(0, 30))), ('accept', dict(id=r.choice(ids('contracts')))), ('dispatch', dict(id=r.choice(ids('contracts')))), ('withdraw', dict(id=r.choice(ids('contracts')))),
        ('lend', dict(to=r.choice(['A', 'B', 'shen', 'lu']), q=r.randint(0, 60))), ('buy', dict(v=v, item=r.choice(['grain', 'mat', 'med', 'cash']), q=r.choice([2, 5, 10, 20]))), ('audit', dict(v=v)), ('disclose', dict(v=v)), ('evac', {}), ('mend', dict(v=v, what=r.choice(['canal', 'levee']))),
        ('answer', dict(id=r.choice(ids('petitions')), yes=r.randint(0, 1))), ('policy', dict(kind=r.choice(sorted(V.W['policies'])), v=v, ex=pid, lv=r.randint(0, 5))), ('policy', dict(kind=r.choice(sorted(V.W['policies'])), v='A', ex=r.choice(['alice', 'zhou-mu', 'lu-yuan', 'he-an']), lv=r.randint(1, 4))),
        ('level', dict(id=r.choice(ids('policies')), lv=r.randint(0, 5))), ('stop', dict(id=r.choice(ids('policies')))), ('draft_ok', dict(id=r.choice(ids('drafts')))), ('draft_no', dict(id=r.choice(ids('drafts')))), ('switch', dict(to=r.choice(['shen-he', 'lu-yuan', 'ye-lan', 'observer', 'bob', 'me']))),
        ('step', {}), ('step', {}), ('step', {}), ('step', {}), ('step', {}), ('step', {})] + bonds(s, r, pid, P) + lives(s, r, pid) + [('choose', dict(id=i, k=r.choice(V.EV['events'][x['e']]['opts'])['k'])) for i, x in sorted(s['ev'].items())] * 4)

def doomed(seed, r):
    """找一個主角自己會過世的世界，專門走過世、接續與沒有母親的孩子這條路。"""
    for j in range(400):
        m = maker(r, f'dm{seed}-{j}'); m['sex'] = r.choice('fff' + 'm'); m['mate'] = m['mate'] or someone(r, 'dm', 30); m['mate']['sex'] = 'm' if m['sex'] == 'f' else 'f'; m['mate']['preg'] = 23; m['mate']['age'] = m['age'] = 33; era = dict(k=r.choice(['stone', 'iron', 'song']), die=1); s = f'fuzz-{seed}-{j}'
        g = V.Game(s, 'observer', (), None, m, era)
        while g.s['t'] < 8 and not g.s['gone'].keys() & {'me', 'mate'}: g.send('step')
        if g.s['gone'].keys() & {'me', 'mate'}: return s, m, era
    return f'fuzz-{seed}', m, era
def make(n, seed, sky=None):
    r = random.Random(seed); made = maker(r, f'fz{seed}') if seed % 2 else None
    if seed % 4 == 1 and made['mate']: made['mate']['preg'] = r.choice([0, 8, 15, 23]); made['mate']['age'] = min(made['mate']['age'], 36); made['age'] = min(made['age'], 38)
    who = 'me' if made and r.random() < .8 else r.choice(['shen-he', 'lu-yuan', 'ye-lan', 'ye-lan']); name = f'fuzz-{seed}'; era = r.choice([None] + [dict(k=k, die=d) for k in L.EK for d in (1, 1, 1, 0)]); era = dict(era or dict(k='iron', die=1), sky=sky) if sky else era
    if seed % 6 == 5: name, made, era = doomed(seed, r); who = 'me'
    g = V.Game(name, who, (), None, made, era); rows = []; kill = r.choice([p for p in sorted(g.s['people']) if p != who]) if seed % 6 == 3 else ''  # 任何人都可能不在
    if kill: L.pass_on(g.s, kill, 'ill')
    for _ in range(n):
        if g.s['t'] >= V.END: break
        op, a = r.choice(lives(g.s, r, r.choice(sorted(g.s['people'])))) if g.s['ctrl'] in g.s['people'] and r.random() < (.92 if L.waiting(g.s, g.s['ctrl']) else .55 if seed % 4 == 1 else .5 if seed % 6 == 5 or g.s['bed'] or g.s['mourn'] else 0) else ('switch', dict(to=r.choice(['mate', 'me', 'shen-he']))) if g.s['over'] and r.random() < .7 else ('step', {}) if (seed % 4 == 1 or seed % 6 == 5) and r.random() < .5 else moves(g, r) if r.random() > .04 or g.s['ctrl'] != 'observer' else ('step', {})
        try: g.send(op, a); code = ''
        except V.Rejected as e: code = str(e)
        rows.append([op, a, code, V.digest(g.s)[:16] if op == 'step' or len(rows) % 9 == 0 else ''])
    who2 = g.s['ctrl']
    return dict(seed=name, first=who, made=made, era=era, kill=kill, rows=rows, end=V.digest(g.s), view=V.digest(V.view(g.s, who2)), acts=V.digest({p: V.acts(g.s, who2, p) for p in sorted(g.s['people'])}), who=who2), g

if __name__ == '__main__':
    json.dump([make(int(sys.argv[2]), i)[0] for i in range(int(sys.argv[1]))], sys.stdout)

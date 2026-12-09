"""C01 explicit demographic fixture; no demographic prediction or named succession."""
from src.natural import need, bounded
from src import health
LIMIT=10000
FIELDS=('births','deaths','inbound','outbound','person_cycles','adult_cycles')
def init(v):
    v['dependents']=[0]*5
    v['demography']=dict.fromkeys(FIELDS,0)

def adults(v):return sum(v['health']['anonymous'])+1
def distribution(v):return [a+b for a,b in zip(health.distribution(v['health']),v['dependents'])]
def verify(v,initial,cycles):
    p=v['population']; d=v['demography']; a=v['dependents']
    need(type(p) is int and 1<=p<=LIMIT,'population range')
    need(type(a) is list and len(a)==5 and all(type(x) is int and x>=0 for x in a),'dependent counts')
    health.verify(v['health'],p-sum(a))
    need(set(d)==set(FIELDS),'demographic fields')
    for x in d.values():bounded(x)
    need(p==initial+d['births']-d['deaths']+d['inbound']-d['outbound'],'population ledger')
    need(cycles<=d['adult_cycles']<=d['person_cycles']<=LIMIT*cycles,'person-time ledger')

def feed(v,served,cycle):
    """Group by ordinal health; named tie parity; adult-before-dependent tie."""
    h=v['health']; a=h['anonymous']; b=v['dependents']; n=h['named_level']; left=served; fed=False; aa=[0]*5; bb=[0]*5
    need(type(served) is int and 0<=served<=v['population'],'feeding input')
    for i in range(5):
        if i==n and cycle%2==0 and left:fed=True;left-=1
        for old,new in ((a,aa),(b,bb)):
            take=min(old[i],left);left-=take
            new[min(4,i+1)]+=take;new[max(0,i-1)]+=old[i]-take
        if i==n and cycle%2==1 and left:fed=True;left-=1
    need(left==0,'feeding count')
    return {'named_level':min(4,n+1) if fed else max(0,n-1),'anonymous':aa},bb,fed

def reference_feed(v,served,cycle):
    h=v['health']; people=[(h['named_level'],0 if cycle%2==0 else 3,'named')]
    for tag,rank,counts in [('adult',1,h['anonymous']),('dependent',2,v['dependents'])]:
        people.extend((i,rank,tag) for i,c in enumerate(counts) for _ in range(c))
    aa=[0]*5;bb=[0]*5;n=None;fed=False
    for j,(i,_,tag) in enumerate(sorted(people)):
        level=min(4,i+1) if j<served else max(0,i-1)
        if tag=='named':n=level;fed=j<served
        else:(aa if tag=='adult' else bb)[level]+=1
    return {'named_level':n,'anonymous':aa},bb,fed

def _action(vs,sea,tick,actor,op,a,cycle):
    need(actor=='coordinator','C01 coordinator required')
    need(tick%cycle==0,'demography boundary required')
    fields={'village','count'}
    if op!='birth':fields|={'cohort','level'}
    if op=='migrate':fields|={'destination'}
    need(set(a)==fields,'demography fields')
    k=a['village'];q=a['count']
    need(type(k) is str and k in vs and type(q) is int and 1<=q<=LIMIT,'demography village/count')
    v=vs[k]; d=v['demography']; dest=None
    if op=='birth':
        need(v['population']+q<=LIMIT,'population capacity');v['dependents'][2]+=q;v['population']+=q;d['births']=bounded(d['births']+q)
    else:
        cohort=a['cohort'];level=a['level'];need(cohort in ('adult','dependent') and type(level) is int and 0<=level<5,'anonymous cohort/level only')
        source=v['health']['anonymous'] if cohort=='adult' else v['dependents'];need(source[level]>=q,'insufficient cohort')
        if op=='mature':
            need(cohort=='dependent','mature dependent only');source[level]-=q;v['health']['anonymous'][level]+=q
        elif op=='death':
            source[level]-=q;v['population']-=q;d['deaths']=bounded(d['deaths']+q)
        elif op=='migrate':
            dest=a['destination'];need(type(dest) is str and dest in vs and dest!=k,'migration destination');w=vs[dest]
            need(v['plot'] not in sea and w['plot'] not in sea,'migration flooded')
            need(w['population']+q<=LIMIT,'population capacity');target=w['health']['anonymous'] if cohort=='adult' else w['dependents']
            source[level]-=q;target[level]+=q;v['population']-=q;w['population']+=q;d['outbound']=bounded(d['outbound']+q);w['demography']['inbound']=bounded(w['demography']['inbound']+q)
        else:need(False,'demography operation')
    return dict(module='C01:demographic-fixture-v1',status='APPLIED',tick=tick,event=op,terms=dict(a),provenance='prescribed-fixture',population={k:v['population'] for k,v in vs.items()})


def action(s,actor,op,a,cycle):
    return _action(s['civil']['villages'],s['natural']['sea'],s['tick'],actor,op,a,cycle)


def owned_action(vs,sea,tick,actor,op,a,cycle,initial):
    """CIV staged demographic update; no writable MAP/HYD object crosses entry."""
    from copy import deepcopy
    need(type(tick) is int and tick>=0 and type(cycle) is int and cycle>0,'CIV clock')
    need(set(vs)==set(initial),'CIV village registry')
    def check(rows):
        for k,v in rows.items():verify(v,initial[k],tick//cycle)
        need(sum(v['demography']['inbound'] for v in rows.values())==sum(v['demography']['outbound'] for v in rows.values()),'migration ledger')
    check(vs)
    staged=deepcopy(vs)
    receipt=_action(staged,sea,tick,actor,op,a,cycle)
    check(staged)
    vs.update(staged)
    return receipt

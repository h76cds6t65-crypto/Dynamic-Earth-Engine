import copy,json,random,statistics,time,sys
from src.m0 import digest
from src.natural import NS
from src.staged_biomass_candidate import step,BASIS
from src.local_domain_candidate import packet
from tools.experiment_m0r163_aquifer_river import OPEN,CLOSED_RIVER,fixture as wf,forcing as wforce,check as wcheck
from tools.experiment_m0r156_biomass import oracle,P

def fixture(c=OPEN,r=None):
    s,df=wf(c,r); l=s['state']['land']; b=l['biomass']
    if r:
        b['cohorts']={k:r.randrange(4) for k in ('a','b','c')};b['carbon_pmol']=r.randrange(800000);b['other_ng']=r.randrange(20000)
        for el in ('N','P'):
            b['nutrient'][el]['sorbed']=r.randrange(30000);b['nutrient'][el]['amendment']=r.randrange(30000)
    return s,df

def forcing(c,s,df,r=None):
    w=wforce(c,s,df);b=s['state']['land']['biomass'];caps={el:dict.fromkeys(('surface','soil','lake','groundwater'),20) for el in ('N','P')}
    local={el:dict(adsorb=0,desorb=0,amend=b['nutrient'][el]['amendment']) for el in ('N','P')}
    growth={k:dict(request=5,capacity=10) for k in b['cohorts']}
    if r:
        for el in ('N','P'):
            caps[el]['soil']=r.randrange(21);local[el].update(desorb=r.randrange(30000),amend=r.randrange(30000))
        growth={k:dict(request=r.randrange(12),capacity=r.randrange(15)) for k in b['cohorts']}
    return dict(pin=digest(s),basis=BASIS,water=w,release_end=w['end']+NS,end=w['end']+2*NS,caps=caps,local=local,growth=growth)

def independent_totals(s):
    l=s['land'];b=l['biomass'];n=sum(b['cohorts'].values());return dict(C=b['carbon_pmol']+n*P['C'],N=sum(sum(x) if isinstance(x,list) else x for x in b['nutrient']['N'].values())+n*P['N'],P=sum(sum(x) if isinstance(x,list) else x for x in b['nutrient']['P'].values())+n*P['P'],other=b['other_ng']+n*P['other'],water=sum(l['water'].values())+sum(s['river'].values())+sum(x['water_ng'] for x in s['ocean'].values())+n*P['water'])

def check(c,s,f):
    original=copy.deepcopy((s,f));out=step(c,s,f);assert (s,f)==original;assert out==step(c,s,f,indexed=True)
    prior=wcheck(c,s,f['water']);assert out['water_receipt']==prior
    expected=copy.deepcopy(prior['state']['state']);l=expected['land'];terminated=False
    for i,row in enumerate(out['biomass_stages']):
        start,end,v,v2=row['interval'];assert v==l['version'] and start==l['tick'] and v2==v+1
        x=packet(c.runoff.land,l)['views']['M156'];assert row['native_pin']==digest(x)
        ff=row['forcing'];assert ff['caps']==f['caps'] and not any(ff['rates'].values()) and ff['energy']==0
        assert ff['local']==(f['local'] if i==0 else {el:dict(adsorb=0,desorb=0,amend=0) for el in ('N','P')})
        assert ff['growth']==({k:dict(request=0,capacity=n) for k,n in x['cohorts'].items()} if i==0 else f['growth'])
        a,g=oracle(x,ff);assert row['receipt']['state']==a and row['receipt']['allocation']==g
        l['water']['soil']-=sum(g.values())*P['water'];l['biomass']={k:copy.deepcopy(a[k]) for k in ('nutrient','carbon_pmol','other_ng','cohorts')};l.update(version=v2,tick=end)
        if sum(g.values()) and l['column']['event'] is not None:l['column']['event']=None;terminated=True
        assert row['after_pin']==digest(l)
    assert out['state']==dict(contact=c.identity,state=expected) and out['ponding_event_terminated']==terminated
    assert independent_totals(expected)==independent_totals(s['state'])==out['totals_before']==out['totals_after'] and not any(out['residual'].values())
    assert all(a[1]==b[0] and a[3]==b[2] for a,b in zip(out['stages'],out['stages'][1:]));return out

def science():
    r=random.Random(164);rows=[]
    def add(c,s,f,label):
        a=check(c,s,f);rows.append(dict(label=label,input=s,forcing=f,result=a));return a
    for i in range(200):
        c=CLOSED_RIVER if i%5==0 else OPEN;s,df=fixture(c,r);add(c,s,forcing(c,s,df,r),'seeded')
    s,df=fixture();a=add(OPEN,s,forcing(OPEN,s,df),'amend then growth');assert sum(a['biomass_stages'][1]['receipt']['allocation'].values())>0 and a['ponding_event_terminated']
    s,df=fixture();s['state']['land']['biomass']['nutrient']['P']['amendment']=0;a=add(OPEN,s,forcing(OPEN,s,df),'no P');assert not any(a['biomass_stages'][1]['receipt']['allocation'].values())
    s,df=fixture();l=s['state']['land'];df=l['column']['config'][2];l['water']['soil']=0;a=add(OPEN,s,forcing(OPEN,s,df),'dry');assert not any(a['biomass_stages'][1]['receipt']['allocation'].values())
    s,df=fixture();f=forcing(OPEN,s,df);f['growth']={k:dict(request=0,capacity=10) for k in f['growth']};a=add(OPEN,s,f,'release only');assert a['m160_land_np_reentry_blocked'] and not a['ponding_event_terminated']
    s,df=fixture();s['state']['land']['biomass']['nutrient']['P']['amendment']=P['P'];a=add(OPEN,s,forcing(OPEN,s,df),'competition');assert a['biomass_stages'][1]['receipt']['allocation']==dict(a=1,b=0)
    s,df=fixture();f=forcing(OPEN,s,df);f['water']=wforce(OPEN,s,df,q=100,x=50,a=100,b=-50);a=add(OPEN,s,f,'active runoff export and mixed contacts then growth');assert a['state']['state']['river']==dict(inlet=100,mouth=0) and any(a['biomass_stages'][1]['receipt']['allocation'].values())
    return dict(cases=len(rows),growth_cases=sum(any(z['result']['biomass_stages'][1]['receipt']['allocation'].values()) for z in rows),event_resets=sum(z['result']['ponding_event_terminated'] for z in rows),blocked_reentry=sum(z['result']['m160_land_np_reentry_blocked'] for z in rows),records=rows)

def cost():
    r=random.Random(6164);args=[]
    for _ in range(20):
        s,df=fixture(OPEN,r);args.append((OPEN,s,forcing(OPEN,s,df,r)))
    ref=[step(*a) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [step(*a,indexed=mode) for a in args]==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios);return dict(pairs_ns=pairs,calls_per_side=100,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

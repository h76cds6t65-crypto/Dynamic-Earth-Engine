import json,random,statistics,sys,time
from src.element_cycle_candidate import step,FIELDS

# independent fixture/oracle registry; molecular nitrogen is two N atoms.
C=('air_c','ocean_c','soil_c','plant_c','rock_c');N=('air_n','soil_n','water_n');P=('soil_p','water_p')
GROUPS=(C,N,P)
OWNERS=dict(zip(C+N+P,('CLM','HYD','GEO','ECO','GEO','CLM','GEO','HYD','GEO','HYD')))

def packet(s,i,a,b,q,unit='pmol_atom'):
    el=next(e for e,g in zip('CNP',GROUPS) if a in g)
    return dict(id=str(i),world=s['world'],version=s['version'],start=s['tick'],end=s['tick']+1,source=a,target=b,source_owner=OWNERS[a],target_owner=OWNERS[b],element=el,unit=unit,amount=q)

def fixture(rng):
    s=dict(world='synthetic',version=0,tick=0,stocks={k:rng.randrange(1000,10000) for k in C+N+P},seen=[])
    events=[]
    for i in range(30):
        a,b=rng.sample(rng.choice(GROUPS),2);events.append(packet(s,i,a,b,2*rng.randrange(10)))
    return s,events,0,1

def check(args):
    s,events,start,end=args;got=step(*args,fused=False);assert got==step(*args,fused=True)
    native=dict(s['stocks']);spent=dict.fromkeys(native,0)
    for p in events:
        a,b=p['source'],p['target'];q=p['amount']*(10**12 if p['unit']=='mol_atom' else 1)
        da=q//(2 if a=='air_n' else 1);db=q//(2 if b=='air_n' else 1)
        spent[a]+=da;native[a]-=da;native[b]+=db
    assert all(spent[k]<=s['stocks'][k] for k in native)
    assert got['state']['stocks']==native and got['state']['seen']==sorted(s['seen']+[p['id'] for p in events])
    assert got['state']['version']==s['version']+1 and got['state']['tick']==end
    for g in GROUPS:
        assert sum((native[k]-s['stocks'][k])*(2 if k=='air_n' else 1) for k in g)==0
    assert not any(got['residual_pmol_atom'].values())
    return got

def explicit():
    s=dict(world='synthetic',version=0,tick=0,stocks=dict.fromkeys(C+N+P,0),seen=[])
    s['stocks'].update(air_c=100,air_n=20,soil_p=10)
    return s,[packet(s,'a','air_c','ocean_c',40),packet(s,'b','air_n','soil_n',20),packet(s,'c','soil_p','water_p',5)],0,1

def science():
    rng=random.Random(143);rows=[]
    for _ in range(200):
        a=fixture(rng);rows.append(dict(inputs=a,result=check(a)))
    a=explicit();r=check(a);s=r['state'];b=(s,[packet(s,'d','ocean_c','rock_c',40),packet(s,'e','soil_n','water_n',20)],1,2);r2=check(b)
    assert r2['state']['stocks']['rock_c']==40 and r2['state']['stocks']['water_n']==20
    rows.extend([dict(inputs=a,result=r),dict(inputs=b,result=r2)])
    return dict(cases=len(rows),transfers=sum(len(r['inputs'][1]) for r in rows),rows=rows)

def cost():
    rng=random.Random(144);args=[fixture(rng) for _ in range(20)];ref=[step(*a,fused=False) for a in args];pairs=[]
    for i in range(5):
        p={}
        for fused in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(20):assert [step(*a,fused=fused) for a in args]==ref
            p[str(fused)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs]
    return dict(pairs_ns=pairs,calls_per_side=400,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

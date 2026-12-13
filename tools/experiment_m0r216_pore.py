import copy, gc, itertools, statistics, sys, time, tracemalloc
from fractions import Fraction as F
from src.m0 import canonical
from src.pore_water_candidate import pore, exchange_capacity
from src.mixed_grain_volume_candidate import mixed
from tools.experiment_m0r196_grain import cases
from tools.experiment_m0r124_weathering import P, oracle
from src.weathering_candidate import GEOMETRY


def independent(args,densities):
    stocks,geo,events,_,_,tags,transfers=args
    a=stocks.copy(); bins={r:list(v) for r,v in tags.items()}
    for key,route,m,n in events:
        s,t=P[route]; a[s,m]-=n; a[t,m]+=n
        if m=='mineral':
            for j,v in enumerate(transfers[key]): bins[s][j]-=v; bins[t][j]+=v
    out=[]
    for state,part in ((stocks,tags),(a,bins)):
        q={}
        for r in GEOMETRY:
            masses=[part[r][0]*60,part[r][1]*60]+[state[r,m] for m in ('carbon','nitrogen','phosphorus')]
            solid=sum(F(m,10**12*rho) for m,rho in zip(masses,densities))
            por=F(geo[r][2],10**6); pores=solid/(1-por)-solid
            q[r]=pores*10**15 # m3 -> ng at 1000 kg/m3
        out.append(q)
    return out


def fixtures():
    for i,args in enumerate(cases()):
        d=(1200+i,4200-i,800,1300,2200); c,b=independent(args,d)
        for mode in range(3):
            w={r:int(c[r]) if mode==0 else int(c[r])//2 if mode==1 else 0 for r in GEOMETRY}
            req={r:0 if mode==0 else int(b[r])//2+1 if mode==1 else int(b[r])+1 for r in GEOMETRY}
            yield args,d,w,sum(req.values())+17,req


def run(f,mode):
    a,d,w,p,q=f
    return pore(*a,densities=d,water=w,pool=p,requests=q,indexed=mode)


def check(f,result):
    a,d,w,p,q=f; c,b=independent(a,d); dry=result['dry']; ledger=result['water']
    oracle(a[:5],dry['native']['native'])
    delta=0
    for r in GEOMETRY:
        x=ledger['roles'][r]; old,new=int(c[r]),int(b[r]); kept=min(w[r],new); added=min(q[r],new-kept)
        assert 0<=c[r]-old<1 and 0<=b[r]-new<1
        assert F(*dry['before'][r]['pore_mm3'])*10**6==c[r]
        assert F(*dry['after'][r]['pore_mm3'])*10**6==b[r]
        assert x==dict(before_ng=w[r],capacity_before_ng=old,capacity_after_ng=new,displaced_ng=w[r]-kept,requested_ng=q[r],accepted_ng=added,unmet_ng=q[r]-added,after_ng=kept+added)
        delta+=w[r]-kept-added
    assert ledger['pool_after_ng']==p+delta and ledger['water_residual_ng']==0
    assert sum(w.values())+p==sum(x['after_ng'] for x in ledger['roles'].values())+ledger['pool_after_ng']
    assert all(dry['after'][r]['pore_mm3'] is None for r in result['unknown_pore_roles'])


def exhaustive():
    n=0
    for old,new,w,q in itertools.product(range(7),repeat=4):
        if w>old: continue
        maps=lambda v:dict(zip(GEOMETRY,(v,0,0)))
        r=exchange_capacity(maps(old),maps(new),maps(w),q,maps(q))['roles'][GEOMETRY[0]]
        feasible=[(disp,fill) for disp in range(w+1) for fill in range(q+1) if 0<=w-disp+fill<=new]
        disp=min(d for d,f in feasible); fill=max(f for d,f in feasible if d==disp)
        assert (r['displaced_ng'],r['accepted_ng'])==(disp,fill); n+=1
    return n


def science():
    rows=[]
    for f in fixtures():
        old=copy.deepcopy(f); r=run(f,False); assert r==run(f,True) and f==old; check(f,r); rows.append(r)
    return dict(cases=len(rows),role_checks=len(rows)*3,exhaustive=exhaustive(),displacement_roles=sum(x['displaced_ng']>0 for r in rows for x in r['water']['roles'].values()),refill_roles=sum(x['accepted_ng']>0 for r in rows for x in r['water']['roles'].values()),unmet_roles=sum(x['unmet_ng']>0 for r in rows for x in r['water']['roles'].values()),rows=rows)


def cost():
    fs=list(fixtures()); evaluate=lambda mode:[run(f,mode) for f in fs]; ref=evaluate(False); pairs=[]; peaks={}
    for i in range(5):
        p={}
        for mode in ((False,True) if i%2==0 else (True,False)):
            gc.collect(); t=time.perf_counter_ns(); r=evaluate(mode); p[str(mode)]=time.perf_counter_ns()-t; assert r==ref; del r
        pairs.append(p)
    for mode in (False,True):
        gc.collect(); tracemalloc.start(); r=evaluate(mode); peaks[str(mode)]=tracemalloc.get_traced_memory()[1]; tracemalloc.stop(); assert r==ref; del r
    ratios=[p['True']/p['False'] for p in pairs]; med=statistics.median(ratios); wins=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,peak_bytes=peaks,median_ratio=med,faster_pairs=wins,screen=med<=.95 and wins>=4 and peaks['True']<=1.05*peaks['False'])

if __name__=='__main__': print(canonical(cost() if 'cost' in sys.argv else science()))

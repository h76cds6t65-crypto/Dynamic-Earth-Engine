import json,random,statistics,sys,time
from fractions import Fraction as F
from src.soil_nutrient_candidate import step,SPECIES,LOCAL,REQUESTS
from src.solute_candidate import LAND
from src.water_cycle_candidate import STORES,LINKS
from src.natural import NS
from tools.experiment_m0r115_water_cycle import fixture as water_fixture,reference as water_reference


def fixture(rng):
    args=water_fixture(rng); w=args[0]
    caps={k:{a:rng.randrange(5) for a in LAND} for k in SPECIES}
    pools={}; requests={}
    for k in SPECIES:
        pools[k]={}
        for a in LAND:
            n=rng.randrange(10**13); d=min(n,w[a]*caps[k][a]);pools[k][a]=[d,n-d]
        pools[k].update({a:rng.randrange(10**13) for a in LOCAL})
        requests[k]={a:rng.randrange(10**13) for a in REQUESTS}
    return (*args,pools,caps,requests)


def check(args):
    w,rates,cap,energy,start,end,pools,caps,requests=args
    got=step(*args,shared=False);assert got==step(*args,shared=True)
    _,m,water_after,used=water_reference(w,rates,cap,energy,start,end)
    assert got['water']['accepted_ng']==m and got['water']['exchange']['after_ng']==water_after and got['water']['energy']['used_nj']==used
    for k in SPECIES:
        p=pools[k]; req=requests[k]; a={s:sum(p[s]) for s in LAND};a.update({s:p[s] for s in LOCAL});before=sum(a.values())
        tr={}
        for link,src,dst in [('infiltration','surface','soil'),('runoff','surface','lake'),('recharge','soil','groundwater')]:
            exact=F(p[src][0]*m[link],w[src]) if w[src] else F(0);q=int(exact);assert 0<=exact-q<1
            tr[link]=[link,src,dst,q];a[src]-=q;a[dst]+=q
        remain=p['soil'][0]-tr['recharge'][3]
        ads=min(req['adsorb'],remain);take=min(req['uptake'],remain-ads)
        for link,src,dst,q in [('adsorb','soil','sorbed',ads),('uptake','soil','plant',take),('desorb','sorbed','soil',min(req['desorb'],p['sorbed'])),('amend','amendment','soil',min(req['amend'],p['amendment']))]:
            tr[link]=[link,src,dst,q];a[src]-=q;a[dst]+=q
        assert min(a.values())>=0 and sum(a.values())==before
        expected={s:[min(a[s],water_after[s]*caps[k][s]),max(0,a[s]-water_after[s]*caps[k][s])] for s in LAND};expected.update({s:a[s] for s in LOCAL})
        r=got['elements'][k];assert r['after']==expected and r['transfers']==[tr[s] for s in sorted(tr)] and r['residual_pmol']==0
    return got


def explicit():
    w=dict.fromkeys(STORES,0);w['soil']=100;w['surface']=100
    rates={k:0 for k,_,_ in LINKS};caps={k:dict.fromkeys(LAND,10) for k in SPECIES}
    pools={k:{**{s:[0,0] for s in LAND},'soil':[100,0],'surface':[100,0],'sorbed':30,'plant':0,'amendment':40} for k in SPECIES}
    req={k:dict(adsorb=30,uptake=80,desorb=30,amend=40) for k in SPECIES}
    return (w,dict(rates,infiltration=50,recharge=50),200,0,0,NS,pools,caps,req)


def science():
    rng=random.Random(142);rows=[]
    for _ in range(200):
        a=fixture(rng);rows.append(dict(inputs=a,result=check(a)))
    a=explicit();first=check(a);assert first['elements']['N']['after']==dict(surface=[50,0],soil=[120,0],lake=[0,0],groundwater=[50,0],sorbed=30,plant=20,amendment=0)
    zero={k:0 for k,_,_ in LINKS};req={k:dict.fromkeys(REQUESTS,0) for k in SPECIES};p={k:first['elements'][k]['after'] for k in SPECIES}
    b=(first['water']['exchange']['after_ng'],zero,200,0,NS,2*NS,p,a[7],req);fallow=check(b);assert all(fallow['elements'][k]['after']==p[k] for k in SPECIES)
    c=(*b[:4],2*NS,3*NS,p,a[7],{k:dict(req[k],uptake=1000) for k in SPECIES});next_step=check(c);assert next_step['elements']['N']['after']['plant']==140
    for args,r in [(a,first),(b,fallow),(c,next_step)]:rows.append(dict(inputs=args,result=r))
    return dict(cases=len(rows),element_transfers=len(rows)*2*7,rows=rows)


def cost():
    rng=random.Random(143);args=[fixture(rng) for _ in range(20)];ref=[step(*a,shared=False) for a in args];pairs=[]
    for i in range(5):
        p={}
        for shared in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(20):assert [step(*a,shared=shared) for a in args]==ref
            p[str(shared)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs]
    return dict(pairs_ns=pairs,calls_per_side=400,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

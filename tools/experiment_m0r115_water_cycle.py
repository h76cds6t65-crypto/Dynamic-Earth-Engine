import json,random,time,statistics,sys
from fractions import Fraction as F
from src.water_cycle_candidate import step,STORES,LINKS,LATENT_NJ_PER_NG
from src.natural import NS
from src.m0 import Rejected

def fixture(rng):
    s={k:rng.randrange(0,10**13) for k in STORES};cap=s['soil']+rng.randrange(0,10**13);energy=rng.randrange(0,10**16);dt=rng.randrange(1,NS+1)
    rates={k:rng.randrange(0,s[a]//3+1) for k,a,b in LINKS}
    return s,rates,cap,energy,0,dt

def reference(s,rates,cap,energy,start,end):
    req={k:int(F(v*(end-start),NS)) for k,v in rates.items()}
    rain=min(req['rain'],s['cloud']);inf=min(req['infiltration'],s['surface'],cap-s['soil']);ev=min(req['evaporation'],s['surface'],energy//2500);run=min(req['runoff'],s['surface']);rec=min(req['recharge'],s['soil'])
    if inf+ev+run>s['surface']:raise Rejected('finite donor reference')
    after=dict(cloud=s['cloud']-rain,surface=s['surface']+rain-inf-ev-run,soil=s['soil']+inf-rec,lake=s['lake']+run,groundwater=s['groundwater']+rec,vapor=s['vapor']+ev)
    return req,dict(rain=rain,infiltration=inf,evaporation=ev,runoff=run,recharge=rec),after,ev*2500

def check(args):
    r=step(*args);req,m,after,e=reference(*args);assert (r['requested_ng'],r['accepted_ng'],r['exchange']['after_ng'],r['energy']['used_nj'])==(req,m,after,e)
    assert r['exchange']['residual_ng']==r['energy']['residual_nj']==0 and r==step(*args,fraction=True)
    return r

def science():
    rng=random.Random(115);rows=[check(fixture(rng)) for _ in range(200)];kg=10**12
    s=dict.fromkeys(STORES,0);s['cloud']=10*kg;zero={k:0 for k,_,_ in LINKS};rain=check((s,dict(zero,rain=10*kg),5*kg,0,0,NS));evap=check((rain['exchange']['after_ng'],dict(zero,evaporation=3*kg,infiltration=4*kg),5*kg,3*kg*2500,NS,2*NS));assert sum(evap['exchange']['after_ng'][k] for k in ('surface','soil','lake','groundwater'))==7*kg
    return dict(seeded=rows,closed_basin=[rain,evap],scope='water-only W13 partial fixture; no solute, actual sea connectivity or physics gate')

def cost():
    rng=random.Random(115);cases=[fixture(rng) for _ in range(1000)];rows=[]
    for i in range(5):
        r={};outputs={}
        for mode in ([True,False] if i%2==0 else [False,True]):
            t=time.perf_counter_ns();outputs[mode]=[step(*args,fraction=mode) for args in cases];r[str(mode)]=time.perf_counter_ns()-t
        assert outputs[True]==outputs[False];rows.append(r)
    ratios=[r['False']/r['True'] for r in rows];return dict(pairs_ns=rows,integer_vs_fraction_median=statistics.median(ratios),integer_faster=sum(x<1 for x in ratios))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

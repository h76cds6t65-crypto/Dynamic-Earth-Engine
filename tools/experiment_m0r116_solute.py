import json,random,time,statistics,sys
from fractions import Fraction as F
from src.solute_candidate import step,LAND,ADVECTION
from src.water_cycle_candidate import STORES,LINKS
from src.natural import NS, ocean_mask, fixture as terrain
from tools.experiment_m0r115_water_cycle import fixture as water_fixture, reference as water_reference

def fixture(rng):
    args=water_fixture(rng)
    water=args[0]; caps={k:rng.randrange(0,5) for k in LAND}
    tracer={}
    for k in LAND:
        total=rng.randrange(0,10**13)
        d=min(total,water[k]*caps[k]);tracer[k]=(d,total-d)
    return (*args,tracer,caps)

def verify(args,r):
    w,rates,sc,e,start,end,tracer,cap=args
    req,m,after,used=water_reference(w,rates,sc,e,start,end)
    assert r['water']['accepted_ng']==m and r['water']['exchange']['after_ng']==after
    assert r['water']['energy']['used_nj']==used
    totals={k:sum(tracer[k]) for k in LAND}; ref={}
    for k,a,b in ADVECTION:
        exact=F(tracer[a][0]*m[k],w[a]) if w[a] else F(0)
        q=int(exact); assert 0<=exact-q<1
        ref[k]=[k,a,b,q];totals[a]-=q;totals[b]+=q
    assert r['transport_pmol']==[ref[k] for k in sorted(ref)]
    for k in LAND:
        d=min(totals[k],after[k]*cap[k])
        assert r['after_pmol'][k]==[d,totals[k]-d]
    assert r['tracer_residual_pmol']==r['water']['exchange']['residual_ng']==r['water']['energy']['residual_nj']==0

def check(args):
    r=step(*args);verify(args,r);assert r==step(*args,fraction=True);return r

def sea_reference(e,level):
    # Independent repeated closure over grid coordinates; no natural.neighbors or BFS.
    eligible={k for k,v in e.items() if v<=level}
    sea={k for k in eligible if int(k[1]) in (0,4) or int(k[3]) in (0,4)}
    while True:
        nxt=sea|{k for k in eligible if any(abs(int(k[1])-int(j[1]))+abs(int(k[3])-int(j[3]))==1 for j in sea)}
        if nxt==sea:return sorted(sea)
        sea=nxt

def science():
    rng=random.Random(116);rows=[check(fixture(rng)) for _ in range(200)]
    kg=10**12;s=dict.fromkeys(STORES,0);s['cloud']=10*kg
    zero={k:0 for k,_,_ in LINKS}; cap=dict.fromkeys(LAND,1)
    t=dict.fromkeys(LAND,(0,0));t['surface']=(0,8*kg)
    rain=check((s,dict(zero,rain=10*kg),5*kg,0,0,NS,t,cap))
    evap=check((rain['water']['exchange']['after_ng'],dict(zero,evaporation=3*kg,infiltration=4*kg),5*kg,3*kg*2500,NS,2*NS,rain['after_pmol'],cap))
    assert evap['after_pmol']['surface']==[3*kg,1800000000000] and evap['after_pmol']['soil']==[3200000000000,0]
    # Drying and rewetting, followed by next-step runoff.
    s=dict.fromkeys(STORES,0);s['surface']=100;s['cloud']=50;t=dict.fromkeys(LAND,(0,0));t['surface']=(80,0)
    dry=check((s,dict(zero,evaporation=100),100,250000,0,NS,t,cap))
    wet=check((dry['water']['exchange']['after_ng'],dict(zero,rain=50,runoff=50),100,0,NS,2*NS,dry['after_pmol'],cap))
    flush=check((wet['water']['exchange']['after_ng'],dict(zero,runoff=50),100,0,2*NS,3*NS,wet['after_pmol'],cap))
    assert dry['after_pmol']['surface']==[0,80] and wet['after_pmol']['surface']==[50,30] and flush['after_pmol']['lake']==[50,0] and flush['after_pmol']['surface']==[0,30]
    # Two simultaneous advective branches plus evaporation; integer rounding stays donor.
    s=dict.fromkeys(STORES,0);s['surface']=7;t=dict.fromkeys(LAND,(0,0));t['surface']=(5,0)
    branch=check((s,dict(zero,infiltration=2,runoff=3,evaporation=2),10,5000,0,NS,t,cap))
    assert branch['after_pmol']['surface']==[0,2] and branch['after_pmol']['soil']==[1,0] and branch['after_pmol']['lake']==[2,0]
    e=terrain()['elevation']; masks=[]
    for level in (-2000,-1000,0,1000,2000,3000,5000):
        m=ocean_mask(e,level);assert m==sea_reference(e,level);masks.append([level,m])
    assert e['r2c2']<0 and 'r2c2' not in ocean_mask(e,0)
    return dict(seeded=rows,basin=[rain,evap],dry_rewet=[dry,wet,flush],branch=branch,masks=masks,scope='synthetic single tracer, water-only closed basin with separate coast diagnostic, no W13 admission')

def cost():
    rng=random.Random(116);cases=[fixture(rng) for _ in range(1000)];pairs=[]
    for i in range(5):
        row={};outputs={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();outputs[mode]=[step(*a,fraction=mode) for a in cases];row[str(mode)]=time.perf_counter_ns()-t
        assert outputs[True]==outputs[False];pairs.append(row)
    ratios=[r['False']/r['True'] for r in pairs]
    return dict(pairs_ns=pairs,integer_vs_fraction_median=statistics.median(ratios),integer_faster=sum(x<1 for x in ratios))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

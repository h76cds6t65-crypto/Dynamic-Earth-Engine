import json,sys,random,time,statistics
from fractions import Fraction as F
from copy import deepcopy
from src.m0 import digest,Rejected
from src.natural import NS
from src.rain_remainder_candidate import genesis,command,step,checkpoint,restore,proposal
from tools.experiment_m0r165_time import case as native_pair_case

def fixture(cloud,tau=NS,surface=0):
    return genesis(dict(support=['synthetic','local','column','ns',100],version=0,tick=0,parcel=[0,cloud,100*10**12,273.15,100000,250000.,tau],surface=[surface,0.],tracer=[0,0],cap=0))

def run(cloud,tau,dts,surface=0):
    s=fixture(cloud,tau,surface);initial=deepcopy(s);c=cloud;l=surface;r=F(0);cancelled=F(0);ideal=F(0);t=0;rows=[];split=len(dts)//2;save=None
    for i,dt in enumerate(dts):
        before=deepcopy(s);f=command(s,dt);a=step(s,f);assert a==step(s,f,integer=False)
        demand=F(c*dt,tau);x=demand+r;q=x.numerator//x.denominator;new=x-q;cancel=new if q==c else F(0);r=new-cancel;cancelled+=cancel;ideal+=demand;c-=q;l+=q;t+=dt
        assert a['state']['native']['parcel'][1]==c and a['state']['native']['surface'][0]==l and c+l==cloud+surface
        assert a['rain_ng']==q and a['carry_num']==r*tau and a['cancelled_num']==cancel*tau and a['water_residual_ng']==0 and a['state']['native']['tick']==t and a['state']['native']['version']==i+1
        assert a['start_pin']==digest(before) and a['end_pin']==digest(a['state']) and s==before
        assert ideal==(cloud-c)+r+cancelled
        rows.append([dt,q,a['baseline_rain_ng'],c,l,a['carry_num'],a['cancelled_num'],a['end_pin']]);s=a['state']
        if i+1==split:save=checkpoint(s);save_pin=digest(s)
    if save is not None:
        resumed=restore(save,save_pin)
        for i,dt in enumerate(dts[split:],split):
            a=step(resumed,command(resumed,dt));assert a['end_pin']==rows[i][-1];resumed=a['state']
        assert resumed==s
    assert initial==fixture(cloud,tau,surface)
    return dict(cloud=cloud,tau=tau,steps=len(dts),duration_ns=t,rain_ng=cloud-c,carry_num=s['carry_num'],cancelled_num=int(cancelled*tau),final=s,trace=rows,segmented_equal=save is not None,extra_steps=sum(z[1]>z[2] for z in rows))

def science():
    controls=[run(1,NS,[NS//n]*n) for n in (1,2,4,8,16,32,64)]
    assert all(a['rain_ng']==1 for a in controls)
    # Actual M160 native pair legacy comparisons, not a new global solution.
    old=[native_pair_case(1,NS,n)['rain_ng'] for n in (1,2,64)];large=[native_pair_case(10**6,NS,n)['rain_ng'] for n in (1,2)];assert old==[1,0,0] and large==[1000000,750000]
    cancellation=run(1,NS,[NS//2,NS]);assert cancellation['cancelled_num']==NS//2
    long=[run(1,16*NS,[NS//64]*2048),run(1000000,4*NS,[NS//16]*512),run(0,NS,[NS//8]*64,100),run(7,NS,[NS//8,NS//4,NS//2,NS]*8)]
    rng=random.Random(171);cases=[run(rng.randrange(0,10001),rng.choice([NS,2*NS,4*NS,16*NS]),[NS//rng.choice([1,2,4,8,16,32,64]) for _ in range(rng.randrange(2,17))],rng.randrange(20)) for _ in range(100)]
    rows=controls+[cancellation]+long+cases
    return dict(cases=len(rows),logical_steps=sum(r['steps'] for r in rows),extra_steps=sum(r['extra_steps'] for r in rows),segmented_cases=sum(r['segmented_equal'] for r in rows),native_old_1ng=old,native_old_large=large,one_ng_new=[r['rain_ng'] for r in controls],rows=rows,water_residual_ng=0)

def cost():
    rng=random.Random(171);args=[]
    for i in range(1000):
        c=rng.randrange(1,10**9);tau=rng.choice([NS,2*NS,4*NS]);dt=NS//rng.choice([1,2,4,8,16,32,64]);args.append((c,dt,tau,rng.randrange(tau)))
    expected=[proposal(*a,integer=False) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [proposal(*a,integer=mode) for a in args]==expected
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);f=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=5000,median_ratio=m,faster_pairs=f,adopted=m<=.95 and f>=4,scope='single-channel arithmetic only; actual native step unchanged')

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

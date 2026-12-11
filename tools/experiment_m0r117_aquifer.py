import json,sys,random,time,statistics,math
from fractions import Fraction as F
from src.natural import NS
from src.aquifer_candidate import step

def fixture(rng):
    sa,sb=[rng.randrange(10000,100000) for _ in range(2)]
    a,b=[rng.randrange(10**7,10**8) for _ in range(2)]
    dat=(rng.randrange(-1,2),rng.randrange(-1,2));g=(rng.randrange(0,100),100,100)
    return (dict(A=a,B=b,surface=100000,pumped=0),(sa,sb),dat,g,rng.randrange(1000),rng.randrange(1000),0,NS)

def verify(args,r):
    s,(sa,sb),(ha,hb),(k,area,l),recharge,pump,t0,t1=args
    a,b=F(ha)+F(s['A'],sa),F(hb)+F(s['B'],sb)
    transfer=F(k)*area/l*(a-b)*F(t1-t0,NS)
    q=int(transfer)
    out=dict(A=s['A']-q+recharge-pump,B=s['B']+q,surface=s['surface']-recharge,pumped=s['pumped']+pump)
    assert r['exchange']['after_ng']==out
    assert r['signed_exact_ng']==[transfer.numerator,transfer.denominator]
    assert r['accepted_darcy_ng']==abs(q)
    assert sum(out.values())==sum(s.values()) and r['exchange']['residual_ng']==0
    return r

def check(args):
    r=verify(args,step(*args));assert r==step(*args,integer=True);return r

def science():
    rng=random.Random(117);seeded=[check(fixture(rng)) for _ in range(200)]
    kg=10**12
    fixture_w06=check((dict(A=100*kg,B=0,surface=10*kg,pumped=0),(kg,kg),(0,0),(0,1,1),10*kg,30*kg,0,NS))
    assert fixture_w06['exchange']['after_ng']['A']==80*kg
    runs=[]
    for dt in [NS,NS//2,NS//4]:
        s=dict(A=80*kg,B=20*kg,surface=0,pumped=0);trace=[]
        for t in range(0,10*NS,dt):
            r=check((s,(10**10,10**10),(0,0),(10**6,1000,1),0,0,t,t+dt))
            s=r['exchange']['after_ng']; assert s['A']>=s['B'];trace.append(r)
        exact_a=50*kg+30*kg*math.exp(-2)
        err=abs(s['A']-exact_a)/(30*kg)
        runs.append(dict(dt_ns=dt,normalized_error=err,trace=trace))
    assert runs[0]['normalized_error']>runs[1]['normalized_error']>runs[2]['normalized_error']
    return dict(seeded=seeded,fixture_w06=fixture_w06,convergence=runs,scope='lumped saturated fixed geometry, partial W06 only')

def cost():
    rng=random.Random(117);cases=[fixture(rng) for _ in range(1000)];pairs=[]
    for i in range(5):
        row={};out={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();out[mode]=[step(*a,integer=mode) for a in cases];row[str(mode)]=time.perf_counter_ns()-t
        assert out[False]==out[True];pairs.append(row)
    ratios=[r['True']/r['False'] for r in pairs]
    return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster_pairs=sum(x<1 for x in ratios))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

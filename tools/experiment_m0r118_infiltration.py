import random,json,statistics,time,sys
from decimal import Decimal as D,localcontext
from src.infiltration_candidate import step
from src.natural import NS

def fixture(rng):
    area=rng.randrange(1,10**6+1); depth=rng.randrange(1,10**9+1); deficit=rng.randrange(0,10**6+1); suction=rng.randrange(0,10**9+1); k=rng.randrange(0,10**6+1); cap=area*depth*deficit//10**6
    f=rng.randrange(cap+1); surface=rng.randrange(0,10**15); dt=rng.randrange(1,10**12+1)
    return dict(surface=surface,soil=f),area,depth,deficit,suction,k,0,dt

def check(args):
    r=step(*args); assert r==step(*args,bracket=True)
    s,area,depth,df,suction,k,start,end=args; q=r['accepted_ng']; cap=area*depth*df//10**6; lim=min(s['surface'],cap-s['soil']); assert 0<=q<=lim
    assert r['exchange']['after_ng']==dict(surface=s['surface']-q,soil=s['soil']+q) and r['exchange']['residual_ng']==0
    with localcontext() as c:
        c.prec=90; a=D(suction)*df/10**6; f=D(s['soil'])/area; t=D(k)*(end-start)/NS
        def integral(m):
            x=D(m)/area
            return x if not a else x-a*((f+x+a).ln()-(f+a).ln())
        if k:
            assert integral(q)<=t
            if q<lim:assert integral(q+1)>t
        else:assert q==0
    return r

def science():
    rng=random.Random(118); cases=[check(fixture(rng)) for _ in range(200)]
    s=dict(surface=10**12,soil=0); p=(10**5,10**8,300000,10**7,10000)
    whole=check((s,*p,0,10*NS)); trace=[]; st=s
    for i in range(10):
        r=check((st,*p,i*NS,(i+1)*NS));trace.append(r);st=r['exchange']['after_ng']
    assert 0<=whole['accepted_ng']-st['soil']<=100 # quantization amplified by wetting-front dependence; bounded fixture only
    low=check((s,*p,0,NS)); high=check((s,*p[:4],p[4]*2,0,NS)); assert high['accepted_ng']>low['accepted_ng']
    return dict(seeded=cases,whole=whole,split=trace,split_difference_ng=whole['accepted_ng']-st['soil'],conductivity=[low,high])

def cost():
    rng=random.Random(118); cases=[fixture(rng) for _ in range(200)]; pairs=[]
    for i in range(5):
        row={}; outputs={}
        for b in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();outputs[b]=[step(*a,bracket=b) for a in cases];row[str(b)]=time.perf_counter_ns()-t
        assert outputs[True]==outputs[False];pairs.append(row)
    ratios=[r['True']/r['False'] for r in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster_pairs=sum(x<1 for x in ratios))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

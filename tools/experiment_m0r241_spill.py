import json, random, sys, time, tracemalloc, statistics
from fractions import Fraction as F
from src import coastal_spill_candidate as m


def science():
    rng=random.Random(241); records=[]; nqueries=ngaps=0
    for i in range(120):
        r,c=rng.randint(1,7),rng.randint(1,7); n=r*c
        beds=tuple(rng.randint(-6,9) for _ in range(n)); areas=tuple(rng.randint(1,9) for _ in range(n)); seeds=tuple(sorted(rng.sample(range(n),rng.randint(0,min(3,n)))))
        args=(r,c,beds,areas,seeds); d=m.thresholds(*args)
        stages=sorted({F(b)+off for b in beds for off in (F(-1,2),F(0),F(1,2))}|{F(-10),F(12)})
        ref=m.query(*args,stages); fast=m.query(*args,stages,fast=True); assert ref==fast
        assert all(set(a[0])<=set(b[0]) and a[1]<=b[1] for a,b in zip(ref,ref[1:])); nqueries+=len(stages)
        g=m.gaps(beds,areas,d); ngaps+=len(g)
        for t,lo,hi in g:
            assert m.flood(*args,t)[1]==lo
            ids,half=m.flood(*args,F(t)+F(1,2)); right=half-F(1,2)*sum(areas[k] for k in ids)
            assert right==hi and hi>lo
            budget=(lo+hi)/2
            assert all(v!=budget for _,v in ref)
        stocks=tuple(rng.randint(0,100) for _ in range(n))
        ledgers=[]
        for s,(ids,vol) in zip(stages,ref):
            aft,inc,out=m.reconcile(*args,s,stocks)
            assert sum(aft[k] for k in ids)==vol and all(aft[k]==stocks[k] for k in range(n) if k not in ids)
            assert sum(aft)==sum(stocks)+inc-out
            ledgers.append([str(inc),str(out)])
        records.append(dict(rows=r,cols=c,beds=beds,areas=areas,seeds=seeds,thresholds=d,stages=list(map(str,stages)),capacity=[(ids,str(v)) for ids,v in ref],gaps=[(t,str(a),str(b)) for t,a,b in g],stocks=stocks,ledgers=ledgers))
    return dict(grids=120,queries=nqueries,gaps=ngaps,records=records)


def cost():
    rng=random.Random(241); n=48*48; args=(48,48,tuple(rng.randint(-10,20) for _ in range(n)),tuple(rng.randint(1,9) for _ in range(n)),tuple(range(48)))
    stages=tuple(F(-8+i%30) for i in range(60)); ref=m.query(*args,stages); assert ref==m.query(*args,stages,fast=True)
    pairs=[]
    for i in range(5):
        times={}
        for fast in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter(); x=m.query(*args,stages,fast=fast); elapsed=time.perf_counter()-start; assert x==ref; times[str(fast)]=elapsed
        pairs.append(times)
    peaks=[]
    for fast in (False,True):
        tracemalloc.start(); x=m.query(*args,stages,fast=fast); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop(); assert x==ref
    ratios=[p['True']/p['False'] for p in pairs]; median=statistics.median(ratios); wins=sum(r<1 for r in ratios)
    return dict(pairs=pairs,median_ratio=median,wins=wins,peaks=peaks,adopt=median<=.8 and wins>=4 and peaks[1]<=1.25*peaks[0])

if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

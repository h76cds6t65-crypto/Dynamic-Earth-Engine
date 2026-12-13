import json
import random
import tracemalloc
from fractions import Fraction as F
from statistics import median
from time import perf_counter
from src.dry_pocket_candidate import pockets,ledger,query


def reference(bed,widths,s):
    pieces=[]
    x=F(0)
    for a,b,w in zip(bed,bed[1:],widths):
        a,b=F(s)-a,F(s)-b
        cuts=[F(0),F(w)]
        if a*b<0:
            cuts.insert(1,w*a/(a-b))
        for l,r in zip(cuts,cuts[1:]):
            mid=a+(b-a)*(l+r)/(2*w)
            if mid>0:
                pieces.append((x+l,x+r,(r-l)*mid,a+(b-a)*l/w>0))
        x+=w
    out=[]
    for l,r,v,join in pieces:
        if out and out[-1][1]==l and join:
            a,_,old=out.pop()
            out.append((a,r,old+v))
        else:
            out.append((l,r,v))
    return tuple((r-l,v) for l,r,v in out)


def science():
    rng=random.Random(231)
    cases=[((0,2,0),(1,1),F(2)),((0,2,0),(1,1),F(2)+F(1,100)),
           ((0,2,0),(1,1),F(1,1000000)),((0,2,0),(1,1),F(0)),
           ((0,0,0),(1,2),F(1)),((2,0,3),(3,2),F(1)),
           ((0,2,0),(1,1),F(1)),((0,0),(2,),F(1,4))]
    for _ in range(200):
        n=rng.randrange(1,17)
        z=tuple(rng.randrange(-5,6) for _ in range(n+1))
        w=tuple(rng.randrange(1,7) for _ in range(n))
        for s in (F(-6),F(6),F(rng.randrange(-12,13),2),F(rng.choice(z)),F(min(z))+F(1,10**6)):
            cases.append((z,w,s))
    zero_pockets=0; loss_cases=0; disconnected=0; total_pockets=0; max_gap=0
    for z,w,s in cases:
        p=pockets(z,w,s); r=reference(z,w,s)
        assert p==r,(z,w,s,p,r)
        q,m,t,rem,gap,tiny=ledger(p)
        assert m==sum((v*10**6 for _,v in r),F(0))
        assert m==sum(q)+gap+rem and 0<=rem<1 and 0<=gap<=max(0,len(p)-1)
        assert all(l>0 and v>0 for l,v in p)
        zero_pockets+=tiny;loss_cases+=gap>0;disconnected+=len(p)>1;total_pockets+=len(p);max_gap=max(max_gap,gap)
    a,b=pockets(*cases[6]),pockets(*cases[7])
    assert sum(v for _,v in a)==sum(v for _,v in b) and len(a)==2 and len(b)==1
    assert len(pockets(*cases[0]))==2 and len(pockets(*cases[1]))==1
    assert ledger(pockets(*cases[2]))[-1]==2
    return dict(cases=len(cases),pockets=total_pockets,disconnected_cases=disconnected,sub_ng_pockets=zero_pockets,
                aggregation_gap_cases=loss_cases,max_integer_gap_ng=max_gap,exact_geometry_matches=len(cases),exact_ledger_matches=len(cases),
                same_volume_topology=[len(a),len(b)],same_volume_mm3=str(sum(v for _,v in a)),crest_equal_above=[2,1])


def cost():
    rng=random.Random(231)
    z=tuple(rng.randrange(-8,9) for _ in range(129)); w=(1,)*128
    levels=tuple(F(i%8-4,2) for i in range(160))
    def work(c):return query(z,w,levels,cached=c)
    assert work(False)==work(True)
    pairs=[]
    for i in range(5):
        t={}
        for c in ((False,True) if i%2==0 else (True,False)):
            start=perf_counter();work(c);t[c]=perf_counter()-start
        pairs.append([t[False],t[True]])
    peaks=[]
    for c in (False,True):
        tracemalloc.start();work(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[b/a for a,b in pairs]
    return dict(pairs=pairs,median_ratio=median(ratios),wins=sum(x<1 for x in ratios),peaks=peaks,adopt=median(ratios)<=.95 and sum(x<1 for x in ratios)>=4)


if __name__=='__main__':
    import sys
    print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,allow_nan=False))

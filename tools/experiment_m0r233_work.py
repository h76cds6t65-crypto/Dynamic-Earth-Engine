import json,random,tracemalloc
from fractions import Fraction as F
from statistics import median
from time import perf_counter
from src.column_work_candidate import exchange,batch

def endpoint(g,stock):
    a,z,r=g;s,w=stock
    mid=F(z)+F(s,r*a);top=mid+F(w,1000*a)
    # independent integral of rho*g*z over each layer
    return F(981,200)*a*(r*(mid*mid-z*z)+1000*(top*top-mid*mid))

def fixtures():
    rng=random.Random(233)
    geoms=(((1,0,2500),(1,0,2500)),((2,-3,2700),(3,4,2300)),((1,5,2000),(4,-1,3000)),((4,2,2600),(2,2,1800)))
    cases=[(geoms[0],((1000,500),(0,0)),(1000,500)),(geoms[1],((0,0),(7,11)),(-7,-11)),(geoms[2],((5,0),(4,0)),(1,0)),(geoms[3],((3,4),(5,6)),(0,0))]
    for i in range(500):
        s=tuple(tuple(rng.randrange(0,10001) for _ in range(2)) for _ in range(2))
        t=tuple(rng.randint(-s[1][j],s[0][j]) for j in range(2))
        cases.append((geoms[i%4],s,t))
    return tuple(cases)

def science():
    counters=dict(cases=0,nonzero_displacement=0,omitted_work_counterexamples=0,order_attribution_diff=0,exhausted_endpoints=0,positive_delta=0,negative_delta=0)
    max_omitted=F(0)
    for g,s,t in fixtures():
        end,rows,e=exchange(g,s,t)
        ref=tuple(endpoint(a,b)-endpoint(a,c) for a,b,c in zip(g,end,s))
        assert tuple(sum(r) for r in rows)==ref and sum(ref)==e
        assert tuple(map(sum,zip(*s)))==tuple(map(sum,zip(*end)))
        assert exchange(tuple((a,z+17,r) for a,z,r in g),s,t)[2]==e
        assert exchange(g,end,tuple(-v for v in t))[2]==-e
        a,ar,ae=exchange(g,s,(t[0],0));ab,abr,abe=exchange(g,a,(0,t[1]))
        b,br,be=exchange(g,s,(0,t[1]));ba,bar,bae=exchange(g,b,(t[0],0))
        assert ab==ba==end and ae+abe==be+bae==e
        counters['order_attribution_diff']+=ae!=bae
        omitted=sum(row[1] for row in rows)
        counters['nonzero_displacement']+=sum(row[1]!=0 for row in rows)
        counters['omitted_work_counterexamples']+=omitted!=0
        max_omitted=max(max_omitted,abs(omitted))
        counters['exhausted_endpoints']+=sum(x==0 for row in end for x in row)
        counters['positive_delta']+=e>0;counters['negative_delta']+=e<0;counters['cases']+=1
    g,s,t=fixtures()[0]; rejects=0
    for args in ((g,s,(1001,0)),(g,s,(True,0)),(((0,0,2500),g[1]),s,t),(((1,0,1000),g[1]),s,t)):
        try:exchange(*args)
        except ValueError:rejects+=1
        else:raise AssertionError('invalid accepted')
    return dict(**counters,exact_column_checks=2*counters['cases'],exact_total_checks=counters['cases'],datum_checks=counters['cases'],reversal_checks=counters['cases'],split_path_checks=counters['cases'],invalid_rejected=rejects,max_omitted_j=str(max_omitted),max_omitted_j_float=float(max_omitted))

def cost():
    cases=fixtures(); assert batch(cases)==batch(cases,cached=True)
    pairs=[]
    for i in range(5):
        t={}
        for c in (False,True) if i%2==0 else (True,False):
            start=perf_counter();batch(cases,cached=c);t[c]=perf_counter()-start
        pairs.append([t[False],t[True]])
    peaks=[]
    for c in (False,True):
        tracemalloc.start();batch(cases,cached=c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[b/a for a,b in pairs];m=median(ratios);wins=sum(x<1 for x in ratios)
    return dict(pairs=pairs,median_ratio=m,wins=wins,peaks=peaks,adopt=m<=.95 and wins>=4)
if __name__=='__main__':
    import sys
    print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,allow_nan=False))

"""Matched gather-only benchmark; thread identity not part of pure proposal contract."""
import json,statistics,time,tracemalloc
from src.partition_reference import gather as original
from src.e049_sparse_gather import gather as candidate
CASES=((2,64,1),(1,64,4),(128,7,4))
def run(n,p,w):
    items=tuple(range(n));fn=lambda batch:[(x,x*x) for x in batch];expected=fn(items)
    def measure(f):
        t=time.perf_counter_ns()
        for _ in range(100):assert sorted(f(items,p,w,fn))==expected
        return time.perf_counter_ns()-t
    for f in (original,candidate):measure(f)
    pairs=[]
    for i in range(5):
        if i%2:a=measure(candidate);b=measure(original)
        else:b=measure(original);a=measure(candidate)
        pairs.append([b,a])
    peaks=[]
    for f in (original,candidate):
        tracemalloc.start();assert sorted(f(items,p,w,fn))==expected;peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratio=statistics.median(a/b for b,a in pairs);wins=sum(a<b for b,a in pairs)
    return dict(n=n,partitions=p,workers=w,pairs_ns=pairs,median_ratio=ratio,wins=wins,peaks=peaks,opt_in=ratio<1 and wins>=4)
if __name__=='__main__':print(json.dumps([run(*c) for c in CASES],indent=2))

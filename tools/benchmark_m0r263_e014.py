"""Matched direct versus precomputed matrix repeated queries; compilation included."""
import json, statistics, time, tracemalloc
from src import e014_seam_vector as v
from tools.experiment_m0r263_e014 import cases, VECTORS

# Same ordered query output including repeated endpoints.
Q=tuple((a,b,p,x) for a,b,p in cases(16)[1] for x in VECTORS)

def direct(): return tuple(v.convert(a,b,p,x) for a,b,p,x in Q)

def compiled():
    cache={}
    out=[]
    for a,b,p,x in Q:
        key=(a,b,p)
        if key not in cache: cache[key]=v.matrix(*key)
        out.append(v.apply(cache[key],x))
    return tuple(out)

def timed(fn):
    t=time.perf_counter_ns(); result=fn(); return time.perf_counter_ns()-t,result

def peak(fn):
    tracemalloc.start(); result=fn(); _,p=tracemalloc.get_traced_memory(); tracemalloc.stop(); return p,result

def main():
    assert direct()==compiled()
    rows=[]
    for i in range(5):
        order=(direct,compiled) if i%2==0 else (compiled,direct)
        times={f.__name__:timed(f) for f in order}
        a,x=times['direct']; b,y=times['compiled']; assert x==y; rows.append([a,b])
    p,x=peak(direct); q,y=peak(compiled); assert x==y
    ratios=[b/a for a,b in rows]; med=statistics.median(ratios); wins=sum(b<a for a,b in rows)
    print(json.dumps(dict(queries=len(Q),distinct=len({(a,b,p) for a,b,p,x in Q}),timings_ns=rows,median_ratio=med,wins=wins,peaks=[p,q],optional_screen=med<=.90 and wins>=4),sort_keys=True))

if __name__=='__main__':main()

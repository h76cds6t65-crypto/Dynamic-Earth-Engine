"""Paired cache benchmark over actual opening states; includes full subcycle."""
import json,statistics,time,tracemalloc
from tools.experiment_r02_open_ledger import fixtures,DT
from src.e018_subcycle import subcycle_open


def benchmark():
    data=[]
    for _,_,m,x,z,maps in fixtures():
        for b in maps:
            data.append((m,x,DT,2,z,b));x,_=subcycle_open(*data[-1])
    def run(cached):return tuple(subcycle_open(*a,cached_boundary=cached) for a in data)
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for c in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[c]=run(c);t[c]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for c in (False,True):
        tracemalloc.start();run(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='20 two-step open hydraulic windows only',windows=len(data),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

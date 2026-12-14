import json,statistics,time,tracemalloc
from fractions import Fraction as F
from src.r02_exner_volume import inspect
from tools.experiment_r02_exner_volume import snapshots


def benchmark():
    data=tuple(snapshots())
    def run(cached):
        return tuple(inspect(r,w,F(1,2),cached=cached) for _,r,w in data)
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for c in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[c]=run(c);t[c]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for c in (False,True):
        tracemalloc.start();run(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='volume and pore diagnostics only',receipts=sum(len(r) for _,r,_ in data),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

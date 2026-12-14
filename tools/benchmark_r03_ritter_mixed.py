import json,statistics,time,tracemalloc
from tools.experiment_r03_ritter_mixed import trial,project,membership


def benchmark():
    result,state=trial(500,256);assert state is not None
    m,x,n=state;groups=membership(m,n)
    def run(indexed):
        return tuple(project(m,x,n,indexed=indexed,groups=groups if indexed else None) for _ in range(20))
    pairs=[];peaks=[]
    for k in range(7):
        t={};out={}
        for i in ((False,True) if k%2==0 else (True,False)):
            start=time.perf_counter_ns();out[i]=run(i);t[i]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for i in (False,True):
        tracemalloc.start();run(i);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='column projection only; prebuilt membership not timed',cells=len(x),columns=n,projections_per_pair=20,pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

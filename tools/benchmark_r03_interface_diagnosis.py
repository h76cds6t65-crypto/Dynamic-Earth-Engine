import json,statistics,time,tracemalloc
from tools.experiment_r03_interface_diagnosis import trial,projection
from tools.experiment_r03_ritter_mixed import project,membership


def benchmark():
    _,(m,x,n,pg)=trial(500,'fan_exact');groups=membership(m,n)
    def run(cached):
        return tuple(projection(x,pg) if cached else project(m,x,n,groups=groups) for _ in range(20))
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for flag in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[flag]=run(flag);t[flag]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for flag in (False,True):
        tracemalloc.start();run(flag);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='projection only; preparation excluded',cells=len(x),projections_per_pair_side=20,pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

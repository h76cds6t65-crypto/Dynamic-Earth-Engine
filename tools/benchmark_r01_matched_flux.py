import json,statistics,time,tracemalloc
from src.r01_matched_flux import prepare


def benchmark():
    mask={(r,c) for r in range(12) for c in range(12) if (r+c)%2==0}
    def run(indexed):return prepare(12,12,501,mask,indexed=indexed)
    pairs=[];peaks=[]
    for k in range(7):
        times={};out={}
        for i in ((False,True) if k%2==0 else (True,False)):
            start=time.perf_counter_ns();out[i]=run(i);times[i]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([times[False],times[True]])
    for i in (False,True):
        tracemalloc.start();run(i);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    s=run(True)
    return dict(cells=len(s.mesh.keys),strips=len(s.strips),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks,scope='support preparation only')
if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

import json,statistics,time,tracemalloc
from src.mixed_mesh_candidate import multistrip_cells


def benchmark():
    mask={(r,c) for r in range(12) for c in range(12) if (r+c)%2==0}
    def build(indexed):return multistrip_cells(12,12,501,mask,indexed=indexed)
    pairs=[]
    for k in range(7):
        t={};out={}
        for i in ((False,True) if k%2==0 else (True,False)):
            start=time.perf_counter_ns();out[i]=build(i);t[i]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    peaks=[]
    for i in (False,True):
        tracemalloc.start();build(i);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks,cells=len(build(True)),scope='T01 multistrip construction only')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

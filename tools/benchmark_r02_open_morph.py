import json,statistics,time,tracemalloc
from tools.experiment_r02_open_morph import fixtures,DT
from src.r02_nonflat_feedback import advance_open


def benchmark():
    data=[]
    for _,_,m,x,b,p,d,_,maps in fixtures():
        for bd in maps:
            args=(m,x,b,p,d,DT,bd);r=advance_open(*args);data.append(args);x,b,p=r[:3]
    def run(c):return tuple(advance_open(*a,cached_boundary=c) for a in data)
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for c in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[c]=run(c);t[c]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for c in (False,True):
        tracemalloc.start();run(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='16 short coupled open windows',windows=len(data),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

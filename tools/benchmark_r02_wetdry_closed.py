import json,statistics,time,tracemalloc
from tools.experiment_r02_wetdry_closed import fixtures,DT
from src.r02_nonflat_feedback import advance_wetdry


def benchmark():
    cases=tuple(fixtures());data=[]
    for _,_,m,x,b,p,d,_ in cases:
        for k in range(2):
            args=(m,x,b,p,d,DT);r=advance_wetdry(*args);data.append(args);x,b,p=r[:3]
    def run(reuse):return tuple(advance_wetdry(*a,reuse_geometry=reuse) for a in data)
    pairs=[];peaks=[]
    for k in range(7):
        t={};out={}
        for flag in ((False,True) if k%2==0 else (True,False)):
            start=time.perf_counter_ns();out[flag]=run(flag);t[flag]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for flag in (False,True):
        tracemalloc.start();run(flag);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='12 short wetdry windows only',windows=len(data),skipped_geometry_rebuilds=sum(not any(advance_wetdry(*a)[-2]) for a in data),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

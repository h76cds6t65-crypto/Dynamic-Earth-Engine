import json,statistics,time,tracemalloc
from src.r02_nonflat_feedback import advance,bed_geometry
from tools.experiment_r02_nonflat_feedback import fixtures,DT


def benchmark():
    data=[];equiv=0
    for _,_,m,x,b,p,datum in fixtures():
        for _ in range(2):
            a=advance(m,x,b,p,datum,DT);assert a==advance(m,x,b,p,datum,DT,cached=False);equiv+=1
            data.append((m,b,datum));x,b,p=a[:3];data.append((m,b,datum))
    def run(cached):
        return tuple(bed_geometry(m,b,d,cached=cached) for m,b,d in data)
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for c in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[c]=run(c);t[c]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for c in (False,True):
        tracemalloc.start();run(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='bed geometry only',geometry_snapshots=len(data),cells=sum(len(b) for _,b,_ in data),full_window_equivalence=equiv,pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

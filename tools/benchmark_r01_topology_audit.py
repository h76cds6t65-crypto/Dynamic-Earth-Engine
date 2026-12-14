import json,time,statistics,tracemalloc
from fractions import Fraction as F
from src.mixed_exchange_candidate import geometry
from src.e018_subcycle import subcycle
from src.r01_topology_continuation import audit_scan,audit_index
from tools.experiment_m0r267_e018 import MASKS,init

def benchmark():
    m=geometry(2,3,500,MASKS[1]);u,s=init(m,'moving')
    _,log=subcycle(m,u,s,F(1,4000),16)
    pairs=[];peaks=[]
    for k in range(7):
        times={}
        for f in ((audit_scan,audit_index) if k%2==0 else (audit_index,audit_scan)):
            t=time.perf_counter_ns();assert f(log);times[f]=time.perf_counter_ns()-t
        pairs.append([times[audit_scan],times[audit_index]])
    for f in (audit_scan,audit_index):
        tracemalloc.start();assert f(log);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    # both must reject an altered momentum receipt
    a,b,rs,p,c=log[0];i,j,v=rs[0];bad=((a,b,((i,j,(v[0],v[1]+1,v[2],v[3])),)+rs[1:],p,c),)+log[1:]
    for f in (audit_scan,audit_index):
        try:f(bad)
        except ValueError:pass
        else:raise AssertionError('tamper accepted')
    return dict(pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks,steps=len(log),scope='local audit only')
if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

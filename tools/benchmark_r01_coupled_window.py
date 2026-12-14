import json,statistics,time,tracemalloc
from fractions import Fraction as F
from src.r01_coupled_window import aggregate,aggregate_fused
from src.r01_matched_flux import prepare,Run
from src.e018_subcycle import extensive,subcycle_exact
from tools.experiment_m0r267_e018 import init


def benchmark():
    s=prepare(8,8,501,{(r,c) for r in range(8) for c in range(8) if (r+c)%2==0});m=s.mesh
    u,z=init(m,'moving');x=extensive(m,u,z)
    _,log=subcycle_exact(m,x,F(1,16000),8);r=Run(s.topology,1,0,62500,x,log)
    pairs=[];peaks=[]
    for n in range(9):
        t={};o={}
        for f in ((aggregate,aggregate_fused) if n%2==0 else (aggregate_fused,aggregate)):
            start=time.perf_counter_ns();o[f]=f(m,r);t[f]=time.perf_counter_ns()-start
        assert o[aggregate]==o[aggregate_fused];pairs.append([t[aggregate],t[aggregate_fused]])
    for f in (aggregate,aggregate_fused):
        tracemalloc.start();f(m,r);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(cells=len(m.keys),faces=len(m.faces),steps=len(log),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks,scope='receipt aggregation only')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

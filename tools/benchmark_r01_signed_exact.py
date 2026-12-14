import json,time,statistics,tracemalloc
from fractions import Fraction as F
from src.r01_matched_flux import prepare,Run,compare
from src.r01_signed_exact import build_faces
from src.e018_subcycle import extensive,subcycle_exact
from tools.experiment_m0r267_e018 import init


def benchmark():
    s=prepare(8,8,501,{(r,c) for r in range(8) for c in range(8) if (r+c)%2==0});m=s.mesh
    u,z=init(m,'moving');x=extensive(m,u,z)
    _,al=subcycle_exact(m,x,F(1,4000),2);_,bl=subcycle_exact(m,x,F(1,16000),8)
    l=Run(s.topology,1,0,250000,x,al);r=Run(s.topology,1,0,62500,x,bl);rows=compare(s,l,r,500000)
    def build(i):return build_faces(s,l,rows,indexed=i)
    pairs=[];peaks=[]
    for n in range(9):
        t={};o={}
        for i in ((False,True) if n%2==0 else (True,False)):
            t0=time.perf_counter_ns();o[i]=build(i);t[i]=time.perf_counter_ns()-t0
        assert o[False]==o[True];pairs.append([t[False],t[True]])
    for i in (False,True):
        tracemalloc.start();build(i);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='directed face adapter only',cells=len(m.keys),channels=len(build(True)),strips=len(rows),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)
if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

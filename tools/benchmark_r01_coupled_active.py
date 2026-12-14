import json,time,statistics,tracemalloc
from fractions import Fraction as F
import src.r01_coupled_window as c
from tools.experiment_r01_coupled_active import manufactured
from src.r01_matched_flux import prepare,Run
from src.e018_subcycle import extensive,subcycle_exact
from tools.experiment_m0r267_e018 import MASKS,init


def benchmark():
    # Record actual calls from the native and manufactured paths, including rejection.
    calls=[];old=c.cap
    def capture(a,b):
        if a>=0:calls.append((a,b))
        return old(a,b)
    c.cap=capture
    try:
        manufactured()
        s=prepare(2,3,500,MASKS[1]);m=s.mesh;u,z=init(m,'moving');x=extensive(m,u,z)
        _,al=subcycle_exact(m,x,F(1,4000),2);_,bl=subcycle_exact(m,x,F(1,16000),8)
        lo=Run(s.topology,1,0,250000,x,al);hi=Run(s.topology,1,0,62500,x,bl)
        c.coupled(s,lo,hi,500000)
    finally:c.cap=old
    calls=tuple(calls)*20
    def run(f):return tuple(f(a,b) for a,b in calls)
    pairs=[];peaks=[]
    for i in range(9):
        t={};out={}
        for f in ((c.cap_division,c.cap) if i%2==0 else (c.cap,c.cap_division)):
            start=time.perf_counter_ns();out[f]=run(f);t[f]=time.perf_counter_ns()-start
        assert out[c.cap_division]==out[c.cap];pairs.append([t[c.cap_division],t[c.cap]])
    for f in (c.cap_division,c.cap):
        tracemalloc.start();run(f);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    for f in (c.cap_division,c.cap):
        try:f(F(-1),F(0))
        except ValueError:pass
        else:raise AssertionError('bad slack accepted')
    return dict(scope='cap arithmetic on captured constraints, not solver',calls=len(calls),active=sum(c.cap(a,b)<1 for a,b in calls),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)
if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

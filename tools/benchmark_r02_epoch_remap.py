"""Measure parent grouping only, not full remap or solver."""
import json,time,tracemalloc,statistics
from src.r02_independent_support import Patch,stitch
from src.r02_epoch_remap import groups


def benchmark():
    a=Patch('A',16,16,500,(0,0),frozenset((r,c) for r in range(16) for c in range(16) if (r+c)%2))
    b=Patch('B',16,16,500,(16000,0),a.mask)
    p=stitch(a,b)[0]; reference=groups(p,False)
    pairs=[];peaks=[]
    for i in range(7):
        times={}
        for mode in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();out=groups(p,mode);times[mode]=time.perf_counter_ns()-t
            assert out==reference
        pairs.append([times[False],times[True]])
    for mode in (False,True):
        tracemalloc.start();out=groups(p,mode);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
        assert out==reference
    return dict(cells=len(p),parents=len(reference),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),traced_peak_bytes=peaks,scope='parent grouping only; excludes geometry, physics, journal replay and remap')


if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

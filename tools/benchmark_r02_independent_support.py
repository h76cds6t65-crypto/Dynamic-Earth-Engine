import json,statistics,time,tracemalloc
from src.r02_independent_support import Patch,intervals,intersect


def benchmark():
    a=Patch('A',40,2,300,(0,0),frozenset((r,1) for r in range(40)))
    b=Patch('B',60,2,200,(1200,0),frozenset((r,0) for r in range(60)))
    u=intervals(a.polygons(),0,1200,-24000,0,1)
    v=intervals(b.polygons(),0,1200,-24000,0,-1)
    def run(sweep):return tuple(intersect(u,v,sweep=sweep) for _ in range(10))
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for flag in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[flag]=run(flag);t[flag]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for flag in (False,True):
        tracemalloc.start();run(flag);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='interval intersection only; extraction and stitching excluded',input_intervals=[len(u),len(v)],output_strips=len(intersect(u,v)),repetitions=10,pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

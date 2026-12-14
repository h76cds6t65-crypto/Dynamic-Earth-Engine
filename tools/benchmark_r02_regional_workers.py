import json,statistics,time,tracemalloc
from fractions import Fraction as F
from src.e018_subcycle import subcycle_bed
from src.r02_regional_workers import layout,route,apply
from tools.experiment_r02_joint_checkpoint import scenarios


def benchmark():
    data=[]
    for _,_,_,_,c,x in scenarios():
        _,log=subcycle_bed(c.mesh,x,F(1,4000),4,c.bed,ratio=1)
        for a,_,rs,*_ in log:
            for o,cells,_,ids in layout(c):
                data.append((o,tuple((i,a[i]) for i in cells),ids,rs))
    def run(indexed):
        out=[]
        for o,stock,ids,rs in data:
            if indexed:rows=route(rs,ids)
            else:
                owned={i for i,_ in stock}
                rows=tuple((k,r) for k,r in enumerate(rs) if r[0] in owned or r[1] in owned)
            out.append(apply(('benchmark',),o,stock,ids,rows)[2])
        return tuple(out)
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for flag in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[flag]=run(flag);t[flag]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for flag in (False,True):
        tracemalloc.start();run(flag);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='receipt routing and local apply only; layout setup excluded',regional_updates=len(data),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

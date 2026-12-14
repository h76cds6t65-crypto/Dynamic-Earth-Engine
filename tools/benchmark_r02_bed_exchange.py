import json,time,statistics,tracemalloc
from fractions import Fraction as F
from src.r02_bed_exchange import source
from src.r01_matched_flux import prepare
from src.e018_subcycle import extensive,subcycle_exact
from tools.experiment_m0r267_e018 import init


def benchmark():
    m=prepare(8,8,500,{(r,c) for r in range(8) for c in range(8) if (r+c)%2==0}).mesh
    rows=[]
    for kind in ('rest','strong'):
        u,s=init(m,'rest')
        if kind=='strong':
            u=tuple((.2+.02*(i%3),.08,.03*(-1)**i) for i in range(len(m.keys)))
            s=tuple(F(w[0])*F(a)*(i%3+1) for i,(w,a) in enumerate(zip(u,m.areas)))
        x=extensive(m,u,s);x,_=subcycle_exact(m,x,F(1,4000),2)
        b=tuple(F(a)*2 for a in m.areas)
        def run(c):return source(m,x,b,F(1,2000),cached=c)
        pairs=[];peaks=[]
        for n in range(7):
            t={};out={}
            for c in ((False,True) if n%2==0 else (True,False)):
                start=time.perf_counter_ns();out[c]=run(c);t[c]=time.perf_counter_ns()-start
            assert out[False][:4]+out[False][5:]==out[True][:4]+out[True][5:]
            pairs.append([t[False],t[True]])
        for c in (False,True):
            tracemalloc.start();run(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
        rows.append(dict(kind=kind,cells=len(m.keys),counts_uncached=out[False][4],counts_cached=out[True][4],pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks))
    return dict(scope='T06 local source only, same outputs excluding computation counts',cases=rows)
if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

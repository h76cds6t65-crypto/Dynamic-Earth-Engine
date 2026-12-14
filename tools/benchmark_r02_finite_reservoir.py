import json,statistics,time,tracemalloc
from tools.experiment_r02_finite_reservoir import fixture,DT
from src.r02_finite_reservoir import advance_pool,totals,reaudit


def benchmark():
    data=[]
    for kind in ('opposite','import','export','empty'):
        p,ds=fixture(kind)
        for _ in range(2):
            result=advance_pool(p,ds,DT);data.append((p,ds,result[2]));p,ds=result[:2]
    def run(cached):
        return tuple(totals(rs) if cached else reaudit(p,ds,rs) for p,ds,rs in data)
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for c in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[c]=run(c);t[c]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for c in (False,True):
        tracemalloc.start();run(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='aggregate already audited ledgers only; first audit retained',batches=len(data),domain_windows=2*len(data),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

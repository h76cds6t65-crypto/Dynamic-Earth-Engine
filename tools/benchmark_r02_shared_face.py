import json,statistics,time,tracemalloc
from src.r02_shared_face import prepare,schedule,partition_rates
from src.e018_subcycle import hydro,subcycle_bed
from tools.experiment_r02_shared_face import fixtures,DT


def benchmark():
    data=[]
    for _,kind,m,x,z,rc in fixtures():
        if kind!='moving':continue
        _,log=subcycle_bed(m,x,DT,8,z,ratio=1)
        plan=prepare(m,tuple('A' if c==0 else 'B' for r,c in rc))
        data.extend((m,hydro(m,a),tuple(map(float,z)),plan) for a,*_ in log)
    def run(cached):
        return tuple(partition_rates(m,u,z,9.81,p.groups if cached else schedule(m,p.owners)) for m,u,z,p in data)
    pairs=[];peaks=[]
    for i in range(7):
        t={};out={}
        for c in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out[c]=run(c);t[c]=time.perf_counter_ns()-start
        assert out[False]==out[True];pairs.append([t[False],t[True]])
    for c in (False,True):
        tracemalloc.start();run(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(scope='partition rates only; cached plan setup excluded',snapshots=len(data),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)


if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

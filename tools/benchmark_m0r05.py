"""Paired same-host project staging microbenchmark, not a solver benchmark."""
from copy import deepcopy
from time import perf_counter_ns
from statistics import median
import json
from src import m0_v19 as r, road_land as l
from src.m0 import digest

def run():
    s=r.genesis()
    for i,(a,k,p) in enumerate([('alice','A','r3c2'),('bob','B','r3c3'),('alice','A','r3c4'),('bob','B','r3c5')]):
        l.action(s,a,'build',dict(project_id=str(i),village=k,plot=p,kind='farm'))
    rows=s['land']['projects'];l.verify(s['land'],s['natural'],0)
    funcs=(lambda:deepcopy(rows),lambda:{k:dict(v) for k,v in rows.items()})
    results=[[],[]];digests=[]
    for i in range(5):
        for j in ([0,1] if i%2==0 else [1,0]):
            start=perf_counter_ns()
            for _ in range(10000): x=funcs[j]()
            results[j].append((perf_counter_ns()-start)/1e6)
            assert x==rows and all(x[k] is not rows[k] for k in x)
            digests.append(digest(x))
    assert len(set(digests))==1
    return dict(rows=len(rows),iterations=10000,paired_trials=5,deepcopy_ms=results[0],scalar_rows_ms=results[1],median_deepcopy_ms=median(results[0]),median_scalar_ms=median(results[1]),reduction_percent=(1-median(results[1])/median(results[0]))*100,digest=digests[0],scope='same-host copy only; not engine speed')
if __name__=='__main__':print(json.dumps(run(),indent=2))

"""Paired full local coupled windows; remove only duplicate preparation and identical partition audit."""
import json,tracemalloc
from statistics import median
from time import perf_counter_ns
from tools.experiment_r02_stitched_morph import fixtures,DT
from src.r02_stitched_morph import advance


def benchmark():
    f=list(fixtures())[4]
    def run(reuse,trace=False):
        pair,m,x,b,p,d=f
        rows=[]
        if trace:tracemalloc.start()
        start=perf_counter_ns()
        for k in range(2):
            r,a,_=advance(pair,m,x,b,p,d,DT,tick=k*500000,repeat_preparation=not reuse)
            rows.append((r,a));x,b,p=r[:3]
        elapsed=perf_counter_ns()-start
        peak=tracemalloc.get_traced_memory()[1] if trace else None
        if trace:tracemalloc.stop()
        return elapsed,peak,rows
    reference=run(False)[2];pairs=[]
    for i in range(7):
        out={mode:run(mode) for mode in ((False,True) if i%2==0 else (True,False))}
        assert out[False][2]==out[True][2]==reference
        pairs.append([out[False][0],out[True][0]])
    traced=[run(mode,True) for mode in (False,True)]
    assert all(r[2]==reference for r in traced)
    ratios=[b/a for a,b in pairs]
    return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(r<1 for r in ratios),traced_peak_bytes=[r[1] for r in traced],windows=2,scope='one wet 3:2 case; full in-process regional morphodynamics, duplicate opening geometry preparation and identical partition audit removed; no process startup or persistence')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

"""Exact tag advection benchmark; original physical logs fixed, no solver timing."""
import json,tracemalloc
from time import perf_counter_ns
from statistics import median
from fractions import Fraction as F
from src.r02_epoch_morph import encode
from src.r02_nonflat_feedback import advance_wetdry
from src.r02_carbon_carriers import advect
from tools.experiment_r02_carbon_carriers import tags
from tools.experiment_r02_epoch_morph import fixtures


def benchmark():
    samples=[]
    for i,(pair,m,x,b,p,d) in enumerate(fixtures()):
        if i not in (4,5):continue
        r=advance_wetdry(m,x,b,p,d,F(1,4000));samples.append((tags(x,b,p),encode(r)[3],b,p))
    ref=tuple(advect(*s,cached=False) for s in samples)
    def run(cached,trace=False):
        if trace:tracemalloc.start()
        t=perf_counter_ns()
        for _ in range(2):assert tuple(advect(*s,cached=cached) for s in samples)==ref
        elapsed=perf_counter_ns()-t
        peak=tracemalloc.get_traced_memory()[1] if trace else None
        if trace:tracemalloc.stop()
        return elapsed,peak
    pairs=[]
    for i in range(7):
        out={v:run(v)[0] for v in ((False,True) if i%2==0 else (True,False))}
        pairs.append([out[False],out[True]])
    ratios=[b/a for a,b in pairs]
    return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(v<1 for v in ratios),traced_peak_bytes=[run(v,True)[1] for v in (False,True)],scope='two actual 3:2 closed hydraulic histories, two tag passes per side; no source, solver, remap or persistence')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

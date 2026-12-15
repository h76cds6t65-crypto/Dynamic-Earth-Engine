"""Paired candidate screening; no accepted remap or solver acceleration claim."""
import json,tracemalloc
from statistics import median
from time import perf_counter_ns
from src.r02_epoch_morph import MorphModel,state_for
from src.r02_coarsen_screen import screen
from tools.experiment_r02_epoch_morph import fixtures,request
from tools.experiment_r02_coarsen_screen import compatible,BUDGET


def benchmark():
    states=[];model=MorphModel()
    for pair,m,x,b,p,d in (list(fixtures())[4],list(compatible())[2]):
        s=state_for(pair,0,0,x,b,p,d);states.append(model(s,'advance',request(s,'advance'))[0])
    reference=tuple(screen(s,BUDGET,fast=False) for s in states)
    def run(fast,trace=False):
        if trace:tracemalloc.start()
        t=perf_counter_ns()
        for _ in range(3):assert tuple(screen(s,BUDGET,fast=fast) for s in states)==reference
        elapsed=perf_counter_ns()-t
        peak=tracemalloc.get_traced_memory()[1] if trace else None
        if trace:tracemalloc.stop()
        return elapsed,peak
    pairs=[]
    for i in range(7):
        out={v:run(v)[0] for v in ((False,True) if i%2==0 else (True,False))}
        pairs.append([out[False],out[True]])
    peaks=[run(v,True)[1] for v in (False,True)]
    ratios=[b/a for a,b in pairs]
    return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(v<1 for v in ratios),traced_peak_bytes=peaks,scope='two evolved 3:2 states, 4 independent candidates, 3 screens per side; no persistence or solver timing')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

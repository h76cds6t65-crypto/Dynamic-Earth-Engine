"""Compare exact depth-jump scoring only, on six evolved physical meshes."""
import json,tracemalloc
from time import perf_counter_ns
from statistics import median
from src.r02_amr_policy import scores
from src.r02_epoch_morph import MorphModel,state_for,unpack,support
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_epoch_morph import request


def benchmark():
    states=[]
    for pair,m,x,b,p,d in compatible():
        s=state_for(pair,0,0,x,b,p,d);s=MorphModel()(s,'advance',request(s,'advance'))[0]
        pair,m,x,*_=unpack(s);states.append((m,support(pair)[0],x))
    ref=tuple(scores(*s,indexed=False) for s in states)
    def run(indexed,trace=False):
        if trace:tracemalloc.start()
        start=perf_counter_ns()
        for _ in range(10):assert tuple(scores(*s,indexed=indexed) for s in states)==ref
        elapsed=perf_counter_ns()-start
        peak=tracemalloc.get_traced_memory()[1] if trace else None
        if trace:tracemalloc.stop()
        return elapsed,peak
    pairs=[]
    for i in range(7):
        out={v:run(v)[0] for v in ((False,True) if i%2==0 else (True,False))}
        pairs.append([out[False],out[True]])
    ratios=[b/a for a,b in pairs]
    return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(v<1 for v in ratios),traced_peak_bytes=[run(v,True)[1] for v in (False,True)],scope='six evolved meshes, ten score passes per side; excludes geometry construction, remap and persistence')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

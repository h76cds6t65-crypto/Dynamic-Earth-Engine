"""Full physical replay with one redundant support construction removed."""
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import json,tempfile,tracemalloc
from src.r02_epoch_ledger import Ledger,token
from src.r02_epoch_morph import MorphModel,state_for
from tools.experiment_r02_epoch_morph import fixtures,refine,request


def benchmark():
    pair,m,x,b,p,d=list(fixtures())[4];dest=refine(pair)
    init=state_for(pair,0,0,x,b,p,d)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'bench.db';l=Ledger(path,init,MorphModel());head=token(l.genesis())
        for kind in ('advance','remap','advance'):
            head=l.commit(head,kind,request(l.verify(head)['state'],kind,dest))
        ref=l.verify(head);l.close()
        def run(reuse,trace=False):
            l=Ledger(path,init,MorphModel(reuse_support=reuse))
            if trace:tracemalloc.start()
            start=perf_counter_ns()
            for _ in range(3):assert l.verify(head)==ref
            elapsed=perf_counter_ns()-start
            peak=tracemalloc.get_traced_memory()[1] if trace else None
            if trace:tracemalloc.stop()
            l.close();return elapsed,peak
        pairs=[]
        for i in range(7):
            out={k:run(k)[0] for k in ((False,True) if i%2==0 else (True,False))}
            pairs.append([out[False],out[True]])
        ratios=[b/a for a,b in pairs]
        return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(r<1 for r in ratios),traced_peak_bytes=[run(k,True)[1] for k in (False,True)],events=3,replays_per_side=3,scope='one wet 3:2 case; full morphodynamic replay, redundant support rebuild removed')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

"""Paired actual multi-epoch physical replay; immutable context cache only."""
import json,tempfile,time,tracemalloc
from pathlib import Path
from statistics import median
from src.r02_epoch_ledger import Ledger,token,canonical
from src.r02_epoch_physics import PhysicalModel,initial
from tools.experiment_r02_epoch_physics import fixtures,request


def benchmark():
    pair,dest,c,x=list(fixtures())[4]
    init=initial(pair,c,x)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'physical.db';l=Ledger(path,init,PhysicalModel());head=token(l.genesis())
        for k,kind in enumerate(('advance','remap','advance','remap','advance')):
            body=l.verify(head);head=l.commit(head,kind,request(body,kind,dest if k==1 else pair))
        reference=l.verify(head);l.close()
        def run(cached,trace=False):
            l=Ledger(path,init,PhysicalModel(cached=cached))
            if trace:tracemalloc.start()
            start=time.perf_counter_ns()
            for _ in range(3):assert l.verify(head)==reference
            elapsed=time.perf_counter_ns()-start
            peak=tracemalloc.get_traced_memory()[1] if trace else None
            if trace:tracemalloc.stop()
            l.close();return elapsed,peak
        pairs=[]
        for i in range(7):
            times={flag:run(flag)[0] for flag in ((False,True) if i%2==0 else (True,False))}
            pairs.append([times[False],times[True]])
        peaks=[run(flag,True)[1] for flag in (False,True)]
        ratios=[b/a for a,b in pairs]
        return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(v<1 for v in ratios),traced_peak_bytes=peaks,events=5,replays_per_side=3,scope='one 3:2 wet fixture, full physical replay; bounded context cache only; excludes setup')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

"""Compare warm regional pools to restarting per physical proposal."""
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import json,tempfile
from src.r02_epoch_ledger import Ledger,token
from src.r02_epoch_physics import PhysicalModel,initial
from src.r02_epoch_workers import propose,commit_proposal
from tools.experiment_r02_epoch_physics import fixtures,request,DT
from tools.experiment_r02_epoch_workers import pools


def benchmark():
    pair,dest,c,x=list(fixtures())[4]
    init=initial(pair,c,x)
    with tempfile.TemporaryDirectory() as tmp:
        def run(reuse,name):
            l=Ledger(Path(tmp)/name,init,PhysicalModel());head=token(l.genesis())
            def step(workers,k):
                nonlocal head
                p,pids=propose(l,head,DT,workers);assert len(pids)==2
                head=commit_proposal(l,head,p)
                if k<2:head=l.commit(head,'remap',request(l.verify(head),'remap',dest if k==0 else pair))
            start=perf_counter_ns()
            if reuse:
                with pools() as workers:
                    for k in range(3):step(workers,k)
            else:
                for k in range(3):
                    with pools() as workers:step(workers,k)
            elapsed=perf_counter_ns()-start
            l.verify(head);l.close()
            return elapsed,head
        pairs=[];reference=None
        for i in range(3):
            results={flag:run(flag,f'{i}-{flag}.db') for flag in ((False,True) if i%2==0 else (True,False))}
            assert results[False][1]==results[True][1]
            if reference is None:reference=results[False][1]
            assert results[True][1]==reference
            pairs.append([results[False][0],results[True][0]])
        ratios=[b/a for a,b in pairs]
        return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(r<1 for r in ratios),head=reference,scope='one wet 3:2 case, 3 physical proposals and 2 remaps; includes pool startup/shutdown, full replay and commit; excludes initial database construction and final verify')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

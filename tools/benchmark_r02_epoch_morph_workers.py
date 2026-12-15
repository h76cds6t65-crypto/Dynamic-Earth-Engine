"""Measure rejecting inconsistent caller/proposal heads; no accepted-path speed claim."""
import json,tempfile,tracemalloc
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from src.r02_epoch_ledger import Ledger,token
from src.r02_epoch_morph import MorphModel,state_for
from src.r02_epoch_morph_workers import propose,commit_proposal
from tools.experiment_r02_epoch_morph import fixtures,refine,request,DT,reject
from tools.experiment_r02_epoch_workers import pools


def benchmark():
    pair,m,x,b,p,d=list(fixtures())[4];init=state_for(pair,0,0,x,b,p,d)
    with tempfile.TemporaryDirectory() as tmp, pools() as workers:
        path=Path(tmp)/'test.db';l=Ledger(path,init,MorphModel());h=token(l.genesis())
        p,_=propose(l,h,DT,workers);h=commit_proposal(l,h,p)
        stale,_=propose(l,h,DT,workers)
        h=l.commit(h,'remap',request(l.verify(h)['state'],'remap',refine(pair)))
        ref=l.verify(h);before=path.read_bytes()
        def run(early,trace=False):
            if trace:tracemalloc.start()
            t=perf_counter_ns()
            for _ in range(3):assert reject(lambda:commit_proposal(l,h,stale,early=early))==1
            elapsed=perf_counter_ns()-t
            peak=tracemalloc.get_traced_memory()[1] if trace else None
            if trace:tracemalloc.stop()
            assert l.verify(h)==ref and path.read_bytes()==before
            return elapsed,peak
        pairs=[]
        for i in range(7):
            out={v:run(v)[0] for v in ((False,True) if i%2==0 else (True,False))}
            pairs.append([out[False],out[True]])
        peaks=[run(v,True)[1] for v in (False,True)]
        # Positive control: same proposal with fast check enabled/disabled on two identical copies.
        current,_=propose(l,h,DT,workers);l.close()
        outcomes=[]
        for flag in (False,True):
            copy=Path(tmp)/f'copy-{flag}.db';copy.write_bytes(before)
            c=Ledger(copy,init,MorphModel());new=commit_proposal(c,h,current,early=flag);outcomes.append((new,c.verify(new)));c.close()
        assert outcomes[0]==outcomes[1]
        ratios=[b/a for a,b in pairs]
        return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(r<1 for r in ratios),traced_peak_bytes=peaks,rejections_per_side=3,scope='one wet 3:2 case; stale head disagreement only, 3 rejects per side; accepted path full replay unchanged')

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

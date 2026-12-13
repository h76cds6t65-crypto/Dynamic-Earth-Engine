"""E049 native integrated partition replay; concurrency observation is test-only."""
import json, random, tempfile, threading
from pathlib import Path
from unittest.mock import patch
from src import m0_v19 as r, partition_reference as pr, civil_partition as cp, core_recovery_audit as audit
from src.m0 import digest
from tools.experiment_m0r251_e047 import sequence, check, raw, C
SEED=253049
POLICIES=(None,(64,1),(2,2),(7,4))

def commands():
    levels=[0,5000]; random.Random(SEED).shuffle(levels)
    seq=sequence()
    for i,level in enumerate(levels,4):
        seq.extend([('coordinator','sea_level',dict(level_mm=level)),('coordinator','step',dict(to=i*C))])
    return seq

class Observation:
    def __init__(self):self.observed=set(); self.real=pr.gather
    def wrapper(self,domain):
        def gather(items,p,w,fn):
            if domain in self.observed or min(len(items),p,w)<2:return self.real(items,p,w,fn)
            barrier=threading.Barrier(2,timeout=5);lock=threading.Lock();ids=[]
            def observed(batch):
                with lock:
                    first=len(ids)<2
                    if first:ids.append(threading.get_native_id())
                if first:barrier.wait()
                return fn(batch)
            out=self.real(items,p,w,observed)
            assert len(ids)==2 and len(set(ids))==2,domain
            self.observed.add(domain)
            return out
        return gather

def execute(root,policy):
    path=Path(root)/'world.db'; w=r.World(path,partition=policy); obs=Observation(); events=[]; faults=[]; residuals=0
    threaded=policy is not None and policy[1]>1
    try:
        for i,(actor,op,args) in enumerate(commands()):
            p=r.command('e049-'+str(i),i,op,**args); before=w.snapshot()
            if i==1 and threaded:
                for domain,module in [('HYD',pr),('CIV',cp)]:
                    prior=raw(w); hits=[]
                    def broken(items,partitions,workers,fn):
                        def fail(batch):
                            fn(batch); hits.append(True);raise RuntimeError('injected '+domain)
                        return obs.real(items,partitions,workers,fail)
                    with patch.object(module,'gather',side_effect=broken):
                        try:w.execute(actor,p,1)
                        except RuntimeError as e:assert str(e)=='injected '+domain
                        else:raise AssertionError('expected worker failure')
                    assert hits and raw(w)==prior;faults.append(domain)
            with patch.object(pr,'gather',side_effect=obs.wrapper('HYD')),patch.object(cp,'gather',side_effect=obs.wrapper('CIV')):
                rec=w.execute(actor,p,1)
            after=w.snapshot(); prior=raw(w);assert w.execute(actor,p,1)==rec and raw(w)==prior
            if i<11:residuals+=len(check(before,after,op,args,rec)['residual'])
            events.append(dict(op=op,state=digest(after),receipt=digest(rec)))
        assert obs.observed==({'HYD','CIV'} if threaded else set())
        checkpoint=w.checkpoint(); final=raw(w); fp={k:digest(v) for k,v in final.items()}
    finally:w.close()
    w=r.World(path)
    try:assert raw(w)==final and w.checkpoint()==checkpoint
    finally:w.close()
    dest=Path(root)/'copy.db';r.recover_copy(path,dest);w=r.World(dest)
    try:assert raw(w)==final
    finally:w.close()
    return dict(events=events,checkpoint=checkpoint,final=fp,residuals=residuals,observed=sorted(obs.observed),faults=faults)

def main():
    rows=[];reference=None
    for policy in POLICIES:
        with tempfile.TemporaryDirectory() as tmp:got=execute(tmp,policy)
        compare={k:got[k] for k in ('events','checkpoint','final','residuals')}
        if reference is None:reference=compare
        else:assert compare==reference,policy
        rows.append(dict(policy=policy,**got))
    return dict(seed=SEED,worlds=rows,commits=sum(len(x['events']) for x in rows),residual_checks=sum(x['residuals'] for x in rows),worker_faults=sum(len(x['faults']) for x in rows),overlap_observations=sum(len(x['observed']) for x in rows))
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))

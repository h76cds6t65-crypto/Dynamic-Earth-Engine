"""Actual spawn workers across two mask changes; deterministic science output."""
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from contextlib import contextmanager
from dataclasses import replace
import json,multiprocessing as mp,os,tempfile
from pathlib import Path
from src.r02_epoch_ledger import Ledger,token
from src.r02_epoch_physics import PhysicalModel,initial
from src.r02_epoch_workers import propose,commit_proposal
from tools.experiment_r02_epoch_physics import fixtures,request,DT


@contextmanager
def pools():
    a=ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))
    b=ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))
    try:yield {'A':a,'B':b}
    finally:
        a.shutdown(cancel_futures=True);b.shutdown(cancel_futures=True)


class FailOnce:
    def __init__(self,pool,stage):self.pool=pool;self.stage=stage
    def submit(self,fn,*args):
        if fn.__name__==self.stage:return self.pool.submit(os._exit,73)
        return self.pool.submit(fn,*args)


def reject(fn):
    try:fn()
    except ValueError:return 1
    raise AssertionError('unexpected acceptance')


def science():
    counts=dict(cases=0,commits=0,remaps=0,stale=0,forgeries=0,worker_exits=0,replacements=0,reopens=0)
    heads=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,(pair,dest,c,x) in enumerate(fixtures()):
            init=initial(pair,c,x);path=Path(tmp)/f'{i}.db';l=Ledger(path,init,PhysicalModel());head=token(l.genesis())
            with pools() as workers:
                for k in range(3):
                    old=l.verify(head)
                    p,pids=propose(l,head,DT,workers)
                    assert len(pids)==2 and os.getpid() not in pids
                    if i==0 and k==0:
                        for field in ('stocks','physical','seams'):
                            counts['forgeries']+=reject(lambda:commit_proposal(l,head,replace(p,**{field:'[]'})))
                        counts['forgeries']+=reject(lambda:commit_proposal(l,head,replace(p,head=head[:2]+(float(head[2]),)+head[3:])))
                        assert l.verify(head)==old
                    target=token(l.next(old,'advance',request(old,'advance')))
                    if i==0 and k in (1,2):
                        with pools() as broken:
                            bad=dict(broken);bad['A']=FailOnce(broken['A'],'evaluate' if k==1 else 'apply')
                            try:propose(l,head,DT,bad)
                            except BrokenProcessPool:counts['worker_exits']+=1
                            else:raise AssertionError('worker exit not detected')
                        assert l.verify(head)==old
                        with pools() as fresh:
                            again,newpids=propose(l,head,DT,fresh)
                            assert again==p and len(newpids)==2 and not (newpids&pids)
                            head=commit_proposal(l,head,again);counts['replacements']+=1
                    else:head=commit_proposal(l,head,p)
                    assert head==target;counts['commits']+=1
                    counts['stale']+=reject(lambda:commit_proposal(l,head,p))
                    if k<2:
                        now=l.verify(head);stale,_=propose(l,head,DT,workers)
                        head=l.commit(head,'remap',request(now,'remap',dest if k==0 else pair))
                        counts['remaps']+=1
                        counts['stale']+=reject(lambda:commit_proposal(l,head,stale))
                        counts['stale']+=reject(lambda:commit_proposal(l,head,replace(stale,head=head)))
            assert head[1:3]==(2,3*DT)
            l.close();l=Ledger(path,init,PhysicalModel(cached=True));assert l.verify(head);l.close()
            counts['reopens']+=1;counts['cases']+=1;heads.append(head[-1])
    return dict(counts=counts,heads=heads,tick_ns=3*DT,scope='actual trusted-local spawn proposals, same R02-18 event format; no distributed authority')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

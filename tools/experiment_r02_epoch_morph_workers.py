"""Real workers on both sides of a persisted dynamic-bed refinement."""
from dataclasses import replace
from pathlib import Path
import json,os,tempfile,multiprocessing as mp
from concurrent.futures.process import BrokenProcessPool
from src.r02_epoch_ledger import Ledger,token
from src.r02_epoch_morph import MorphModel,state_for
from src.r02_epoch_morph_workers import propose,commit_proposal
from tools.experiment_r02_epoch_morph import fixtures,refine,request,DT,reject
from tools.experiment_r02_epoch_workers import pools,FailOnce


def child(path,init,h,p,mode):
    l=Ledger(path,init,MorphModel());commit_proposal(l,h,p,crash=mode)


def science():
    counts=dict(cases=0,commits=0,remaps=0,stale=0,forgeries=0,reopens=0,worker_exits=0,replacements=0,crash_before=0,crash_after=0)
    heads=[]
    with tempfile.TemporaryDirectory() as tmp, pools() as workers:
        for i,(pair,m,x,b,p,d) in enumerate(fixtures()):
            init=state_for(pair,0,0,x,b,p,d);path=Path(tmp)/f'{i}.db';l=Ledger(path,init,MorphModel());h=token(l.genesis())
            for k in range(2):
                old=l.verify(h);q,pids=propose(l,h,DT,workers);assert len(pids)==2 and os.getpid() not in pids
                target=token(l.next(old,'advance',request(old['state'],'advance')))
                if i==0:
                    for field in ('state','receipt','opening','context'):
                        counts['forgeries']+=reject(lambda:commit_proposal(l,h,replace(q,**{field:'{}'})))
                    counts['forgeries']+=reject(lambda:commit_proposal(l,h,replace(q,head=h[:2]+(float(h[2]),)+h[3:])))
                    with pools() as broken:
                        bad=dict(broken);bad['A']=FailOnce(broken['A'],'evaluate' if k==0 else 'apply')
                        try:propose(l,h,DT,bad)
                        except BrokenProcessPool:counts['worker_exits']+=1
                        else:raise AssertionError('worker exit not detected')
                    assert l.verify(h)==old
                    with pools() as fresh:
                        again,newpids=propose(l,h,DT,fresh);assert again==q and len(newpids)==2 and not newpids&pids
                        counts['replacements']+=1
                    mode='before' if k==0 else 'after';proc=mp.get_context('spawn').Process(target=child,args=(path,init,h,q,mode));proc.start();proc.join(15)
                    if proc.is_alive():proc.terminate();proc.join();raise RuntimeError('commit crash timeout')
                    assert proc.exitcode==(81 if k==0 else 82)
                    l.close();l=Ledger(path,init,MorphModel())
                    if k==0:
                        assert l.verify(h)==old;counts['crash_before']+=1;h=commit_proposal(l,h,q)
                    else:
                        h=target;assert l.verify(h)['state']['epoch']==1;counts['crash_after']+=1
                else:h=commit_proposal(l,h,q)
                assert h==target;counts['commits']+=1
                counts['stale']+=reject(lambda:commit_proposal(l,h,q))
                if k==0:
                    now=l.verify(h);stale,_=propose(l,h,DT,workers)
                    h=l.commit(h,'remap',request(now['state'],'remap',refine(pair)));counts['remaps']+=1
                    counts['stale']+=reject(lambda:commit_proposal(l,h,stale))
                    counts['stale']+=reject(lambda:commit_proposal(l,h,replace(stale,head=h)))
            assert h[1:3]==(1,2*DT)
            l.close();l=Ledger(path,init,MorphModel(indexed=False));assert l.verify(h);l.close()
            counts['reopens']+=1;counts['cases']+=1;heads.append(h[-1])
    return dict(counts=counts,heads=heads,tick_ns=2*DT,microsteps=2*counts['commits'],scope='actual local dynamic-bed worker proposals; reference event format unchanged')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

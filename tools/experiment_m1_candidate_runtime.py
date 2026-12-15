"""Actual worker + carbon + AMR ledger integration, original bounded fixtures."""
from dataclasses import replace
from pathlib import Path
from concurrent.futures.process import BrokenProcessPool
import json, os, tempfile, multiprocessing as mp
from src.r02_epoch_ledger import Ledger, canonical, pin, token
from src.r02_epoch_morph import state_for
from src.r02_carbon_carriers import CarbonModel, initial, decode, physical
from src.r02_amr_policy import initial as amr_initial
from src.m1_candidate_runtime import propose, commit_proposal, remap
from tools.experiment_r02_epoch_morph import fixtures, refine, request, DT, reject
from tools.experiment_r02_epoch_workers import pools, FailOnce
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_amr_policy import config, req as amr_req
from tools.experiment_r02_carbon_carriers import tags


def child(path,init,head,q,mode):
    l=Ledger(path,init,CarbonModel())
    commit_proposal(l,head,q,crash=mode)


def science():
    counts=dict(cases=0,worker_commits=0,remaps=0,coarsens=0,refines=0,
                reference=0,forgeries=0,stale=0,reopens=0,worker_exits=0,
                replacements=0,crash_before=0,crash_after=0)
    heads=[]
    with tempfile.TemporaryDirectory() as tmp, pools() as workers:
        for mode,fs in (('morph',fixtures()),('amr',compatible())):
            pair,m,x,b,p,d=next(iter(fs))
            phys=state_for(pair,0,0,x,b,p,d)
            base=phys if mode=='morph' else amr_initial(phys,config(pair,m))
            c=tags(x,b,p);total=sum(map(sum,c));init=initial(base,c,mode=mode)
            path=Path(tmp)/f'{mode}.db';l=Ledger(path,init,CarbonModel());h=token(l.genesis())
            kinds=('advance','remap','advance') if mode=='morph' else ('advance','remap','advance','remap')
            for kind in kinds:
                old=l.verify(h);s=old['state'];base=s['base']
                req=request(base,kind,refine(pair)) if mode=='morph' else amr_req(base,kind)
                req['opening']=pin(s);want=l.next(old,kind,req);target=token(want)
                if kind=='advance':
                    q,pids=propose(l,h,DT,workers)
                    assert len(pids)==2 and os.getpid() not in pids
                    assert (q.state,q.receipt)==(canonical(want['state']),canonical(want['receipt']))
                    before=path.read_bytes()
                    for field in ('state','receipt','opening','context'):
                        counts['forgeries']+=reject(lambda:commit_proposal(l,h,replace(q,**{field:'{}'})))
                    assert path.read_bytes()==before
                    if mode=='morph':
                        phase='before' if old['seq']==0 else 'after'
                        if phase=='before':
                            with pools() as broken:
                                bad=dict(broken);bad['A']=FailOnce(broken['A'],'evaluate')
                                try:propose(l,h,DT,bad)
                                except BrokenProcessPool:counts['worker_exits']+=1
                                else:raise AssertionError('worker exit not detected')
                            assert l.verify(h)==old and path.read_bytes()==before
                            with pools() as fresh:
                                again,newpids=propose(l,h,DT,fresh)
                                assert again==q and len(newpids)==2 and not newpids&pids
                                counts['replacements']+=1
                        proc=mp.get_context('spawn').Process(target=child,args=(path,init,h,q,phase))
                        proc.start();proc.join(30)
                        if proc.is_alive():proc.terminate();proc.join();raise RuntimeError('commit exit timeout')
                        assert proc.exitcode==(81 if phase=='before' else 82)
                        l.close();l=Ledger(path,init,CarbonModel())
                        if phase=='before':
                            assert l.verify(h)==old
                            counts['crash_before']+=1;h=commit_proposal(l,h,q)
                        else:
                            h=target;assert l.verify(h)==want;counts['crash_after']+=1
                    else:h=commit_proposal(l,h,q)
                    counts['worker_commits']+=1
                    before=path.read_bytes()
                    counts['stale']+=reject(lambda:commit_proposal(l,h,q))
                    assert path.read_bytes()==before
                else:
                    stale,_=propose(l,h,DT,workers)
                    h=remap(l,h,req);counts['remaps']+=1
                    counts['coarsens' if mode=='amr' and want['receipt']['base']['mode']=='coarsen' else 'refines']+=1
                    before=path.read_bytes()
                    counts['stale']+=reject(lambda:commit_proposal(l,h,stale))
                    counts['stale']+=reject(lambda:commit_proposal(l,h,replace(stale,head=h)))
                    assert path.read_bytes()==before
                body=l.verify(h)
                assert h==target and body==want
                assert sum(map(sum,decode(body['state']['carbon'])))==total
                ps=physical(body['state']['base'],mode)
                assert (ps['epoch'],ps['tick'])==h[1:3]
                counts['reference']+=1
            l.close();l=Ledger(path,init,CarbonModel(cached=True));assert l.verify(h)==body;l.close()
            heads.append(h[-1]);counts['reopens']+=1;counts['cases']+=1
    ref=json.loads(Path('validation/r02_carbon_carriers_bounded.json').read_text())
    assert heads==ref['heads']
    return dict(counts=counts,heads=heads,scope='shared closed candidate worker commits and passive carbon AMR epoch ledger')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

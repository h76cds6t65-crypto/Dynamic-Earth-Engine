"""Real Node coast + real spawn workers, one clock and one event transaction."""
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import json, os, tempfile
from src import m1_coast_durable as coast
from src.m1_joint_authority import JointModel,initial,propose,commit_proposal,remap
from src.r02_epoch_ledger import Ledger,canonical,pin,token
from src.r02_epoch_morph import state_for
from src.r02_amr_policy import initial as amr_initial
from src.r02_carbon_carriers import initial as carbon_initial,CarbonModel
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_amr_policy import config
from tools.experiment_r02_epoch_morph import DT,reject
from tools.experiment_r02_epoch_workers import pools
from tools.experiment_r02_carbon_carriers import tags


def science():
    counts=dict(cases=0,advances=0,remaps=0,coarsens=0,refines=0,reference=0,
                stale=0,forged=0,rollback=0,reopens=0,clock_guards=0)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp,pools() as workers:
        for factor in (1,2):
            pair,m,x,b,p,d=next(iter(compatible()))
            phys=state_for(pair,0,0,x,b,p,d)
            closed=carbon_initial(amr_initial(phys,config(pair,m)),tags(x,b,p),mode='amr')
            init=initial(factor,closed)
            path=Path(tmp)/f'joint{factor}.db';l=Ledger(path,init,JointModel());h=token(l.genesis())
            w=coast.World(Path(tmp)/f'coast{factor}.db',factor)
            for level in (5000,0):
                v=w.snapshot()['version']
                w.execute('coordinator',coast.command(factor,'joint-setup-'+str(v),v,'sea_level',level_mm=level),1)
            ref=Ledger(Path(tmp)/f'closed{factor}.db',closed,CarbonModel());rh=token(ref.genesis())
            assert w.snapshot()==init['coast']
            for kind in ('advance','remap','advance','remap'):
                old=l.verify(h);s=old['state'];req=dict(opening=pin(s))
                if kind=='advance':
                    req['dt_ns']=DT;q,pids=propose(l,h,DT,workers)
                    assert len(pids)==2 and os.getpid() not in pids
                    before=path.read_bytes()
                    for field in ('state','receipt','opening','context'):
                        counts['forged']+=reject(lambda:commit_proposal(l,h,replace(q,**{field:'{}'})))
                    assert path.read_bytes()==before
                    if factor==1 and old['seq']==0:
                        with patch.object(coast,'apply',side_effect=ValueError('injected coast failure')):
                            counts['rollback']+=reject(lambda:commit_proposal(l,h,q),'injected coast failure')
                        assert path.read_bytes()==before and l.verify(h)==old
                        for dt in (0,1,coast.MAX_COMMAND+2):
                            counts['clock_guards']+=reject(lambda:propose(l,h,dt,workers))
                        bad=dict(s,boundary='exchange')
                        counts['clock_guards']+=reject(lambda:l.model(bad,'advance',dict(req,opening=pin(bad))))
                    h=commit_proposal(l,h,q);counts['advances']+=1
                    v=w.snapshot()['version']
                    w.execute('coordinator',coast.command(factor,'joint-step-'+str(v),v,'step',to=old['tick']+DT),1)
                    before=path.read_bytes();counts['stale']+=reject(lambda:commit_proposal(l,h,q));assert path.read_bytes()==before
                else:
                    q,_=propose(l,h,DT,workers);h=remap(l,h);counts['remaps']+=1
                    before=path.read_bytes()
                    counts['stale']+=reject(lambda:commit_proposal(l,h,q))
                    counts['stale']+=reject(lambda:commit_proposal(l,h,replace(q,head=h)))
                    assert path.read_bytes()==before
                rr=dict(req,opening=pin(ref.verify(rh)['state']));rh=ref.commit(rh,kind,rr)
                body=l.verify(h);a=body['state']
                assert a['coast']==w.snapshot() and a['closed']==ref.verify(rh)['state']
                assert a['coast']['tick']==a['closed']['base']['physical']['tick']==h[2]
                if kind=='remap':
                    mode=body['receipt']['closed']['base']['mode'];counts[mode+'s']+=1
                    assert a['coast']==s['coast'] and h[2]==old['tick']
                counts['reference']+=1
            assert h[1:3]==(2,2*DT) and w.verify()==body['state']['coast']
            w.close();ref.close();l.close()
            l=Ledger(path,init,JointModel(cached=True));assert l.verify(h)==body;l.close()
            counts['reopens']+=1;counts['cases']+=1;rows.append(dict(factor=factor,head=h[-1],tick=h[2]))
    return dict(counts=counts,rows=rows,scope='disjoint coastal and closed AMR-carbon domains, atomic shared clock; no inter-domain exchange')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

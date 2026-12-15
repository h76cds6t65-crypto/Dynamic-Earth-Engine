"""Actual morphodynamics with bounded deterministic policy and replay controls."""
from fractions import Fraction as F
from pathlib import Path
import json,tempfile
from src.r02_amr_policy import AMRModel,initial,policy,choose
from src.r02_epoch_ledger import Ledger,pin,token
from src.r02_epoch_morph import state_for,unpack
from src.r02_epoch_physics import fraction
from tools.experiment_r02_coarsen_screen import compatible
from tools.experiment_r02_epoch_morph import DT,reject,totals


def config(pair,m,**overrides):
    args=dict(low=F(1,1000),high=F(1,10),budget=F(1,10**12),max_cells=len(m.keys),min_fine=1,cooldown_ns=DT,protected=('B:r0c0',))
    args.update(overrides);return policy(pair,**args)


def req(s,kind):return dict(opening=pin(s),**({'dt_ns':DT} if kind=='advance' else {}))


def science():
    counts=dict(cases=0,advances=0,coarsens=0,refines=0,cooldown=0,controls=0,reopens=0,stale=0,score_equivalence=0)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,(pair,m,x,b,p,d) in enumerate(compatible()):
            phys=state_for(pair,0,0,x,b,p,d);init=initial(phys,config(pair,m));path=Path(tmp)/f'{i}.db';l=Ledger(path,init,AMRModel());h=token(l.genesis())
            if i==0:
                for j,over in enumerate((dict(budget=F(0)),dict(protected=('A:r0c0','B:r0c0')),dict(min_fine=2),dict(low=F(0),high=F(1)))):
                    ci=initial(phys,config(pair,m,**over));cp=Path(tmp)/f'control{j}.db';c=Ledger(cp,ci,AMRModel());ch=c.commit(token(c.genesis()),'advance',req(ci,'advance'));cs=c.verify(ch)['state'];before=cp.read_bytes()
                    selected,blocked=choose(cs);assert selected is None
                    if j==0:assert ('A:r0c0','surface energy budget') in blocked
                    if j in (1,2):assert ('A:r0c0','resolution floor') in blocked
                    if j<3:assert any(v[1]=='resolution cap' for v in blocked)
                    counts['controls']+=reject(lambda:c.commit(ch,'remap',req(cs,'remap')),'no eligible')
                    assert c.verify(ch)['state']==cs and cp.read_bytes()==before;c.close()
            for mode in ('coarsen','refine'):
                s=l.verify(h)['state'];h=l.commit(h,'advance',req(s,'advance'));counts['advances']+=1;s=l.verify(h)['state']
                selected,blocked=choose(s);assert (selected,blocked)==choose(s,indexed=False);counts['score_equivalence']+=1
                assert selected and selected[3]==mode,(mode,selected and selected[3],blocked)
                _,_,xx,bb,pp,_=unpack(s['physical']);old_req=req(s,'remap');h=l.commit(h,'remap',old_req);body=l.verify(h);t=body['state'];_,n,y,bn,pn,_=unpack(t['physical'])
                assert totals(xx,bb,pp)==totals(y,bn,pn) and len(n.keys)<=len(m.keys)
                assert fraction(t['spent'])==fraction(s['spent'])+fraction(body['receipt']['remap']['loss'])<=F(1,10**12)
                assert body['receipt']['mode']==mode and body['receipt']['parent']!='B:r0c0'
                counts[mode+'s']+=1
                before=path.read_bytes();counts['cooldown']+=reject(lambda:l.commit(h,'remap',req(t,'remap')),'no eligible')
                counts['stale']+=reject(lambda:l.commit(h,'remap',old_req),'stale policy opening')
                assert path.read_bytes()==before and l.verify(h)==body
            assert h[1:3]==(2,2*DT)
            l.close();l=Ledger(path,init,AMRModel(indexed=False));assert l.verify(h)==body;l.close();counts['reopens']+=1;counts['cases']+=1
            rows.append(dict(head=h[-1],spent=float(fraction(t['spent'])),cells=len(n.keys)))
    return dict(counts=counts,rows=rows,scope='bounded deterministic persisted mask selection, diagnostic thresholds')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

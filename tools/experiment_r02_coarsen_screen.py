"""Persisted post-evolution coarsening, including heterogeneous and budget refusal."""
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import json,tempfile
from src.r02_epoch_ledger import Ledger,token
from src.r02_epoch_morph import MorphModel,state_for,support,unpack
from src.r02_epoch_physics import fraction
from src.r02_nonflat_feedback import bed_geometry
from src.e018_subcycle import extensive
from src.r02_coarsen_screen import screen
from tools.experiment_r02_epoch_morph import fixtures,request,DT,reject,totals

BUDGET=F(1,10**12) # diagnostic per-density surface energy, not calibrated


def compatible():
    for i,(pair,*_) in enumerate(fixtures()):
        if i%2:continue
        pair=(replace(pair[0],mask=frozenset({(0,0)})),pair[1]);_,m=support(pair)
        areas=tuple(map(F,m.areas));b=tuple(2*a for a in areas)
        d=tuple(-v/(1600*a) for v,a in zip(b,areas));p=tuple(g[1] for g in bed_geometry(m,b,d))
        u=tuple((0.,0.,0.) if k.startswith('A:') else (.25,.08,0.) for k in m.keys)
        x=extensive(m,u,(F(0),)*len(u))
        yield pair,m,x,b,p,d


def science():
    counts=dict(heterogeneous=0,budget_rejects=0,merges=0,advances=0,reopens=0,screen_equal=0,removed_cells=0,changed_bed_rows=0)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,(pair,m,x,b,p,d) in enumerate(fixtures()):
            init=state_for(pair,0,0,x,b,p,d);l=Ledger(Path(tmp)/f'h{i}.db',init,MorphModel());h=token(l.genesis())
            h=l.commit(h,'advance',request(init,'advance'));s=l.verify(h)['state'];counts['advances']+=1
            a=screen(s,BUDGET);assert a==screen(s,BUDGET,fast=False);counts['screen_equal']+=1
            for j,patch in enumerate(pair):
                for k in sorted(patch.mask):
                    dest=tuple(replace(v,mask=v.mask-{k}) if z==j else v for z,v in enumerate(pair))
                    before=Path(tmp,f'h{i}.db').read_bytes()
                    counts['heterogeneous']+=reject(lambda:l.commit(h,'remap',request(s,'remap',dest,BUDGET)),'heterogeneous')
                    assert l.verify(h)['state']==s and Path(tmp,f'h{i}.db').read_bytes()==before
            assert all(v[1]=='heterogeneous bed/datum merge' for v in a);l.close()
        for i,(pair,m,x,b,p,d) in enumerate(compatible()):
            init=state_for(pair,0,0,x,b,p,d);path=Path(tmp)/f'c{i}.db';l=Ledger(path,init,MorphModel());h=token(l.genesis())
            h=l.commit(h,'advance',request(init,'advance'));s=l.verify(h)['state'];counts['advances']+=1
            _,_,xx,bb,pp,dd=unpack(s);changed=sum(u!=v for u,v in zip(b,bb));assert changed>0;counts['changed_bed_rows']+=changed
            a=screen(s,BUDGET);assert a==screen(s,BUDGET,fast=False);counts['screen_equal']+=1
            assert a[0][0]=='A:r0c0' and a[0][1]=='eligible'
            dest=(replace(pair[0],mask=frozenset()),pair[1]);before=path.read_bytes()
            counts['budget_rejects']+=reject(lambda:l.commit(h,'remap',request(s,'remap',dest,F(0))),'energy budget')
            assert l.verify(h)['state']==s and path.read_bytes()==before
            h=l.commit(h,'remap',request(s,'remap',dest,BUDGET));body=l.verify(h);t=body['state'];_,n,y,bn,pn,dn=unpack(t)
            assert totals(xx,bb,pp)==totals(y,bn,pn) and (h[1],h[2])==(1,DT)
            loss=fraction(body['receipt']['remap']['loss']);assert 0<loss<=BUDGET and body['receipt']['remap']['loss']==a[0][2]
            assert len(m.keys)-len(n.keys)==7;counts['removed_cells']+=7;counts['merges']+=1
            h=l.commit(h,'advance',request(t,'advance'));final=l.verify(h);counts['advances']+=1
            assert h[1:3]==(1,2*DT);l.close();l=Ledger(path,init,MorphModel(indexed=False));assert l.verify(h)==final;l.close();counts['reopens']+=1
            rows.append(dict(loss=float(loss),before_cells=len(m.keys),after_cells=len(n.keys),changed_bed_rows=changed,head=h[-1]))
    return dict(counts=counts,rows=rows,budget=float(BUDGET),scope='compatible evolved closed dynamic-bed coarsening; individual candidate screen, not automatic AMR')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

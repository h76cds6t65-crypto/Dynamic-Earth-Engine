"""Actual two-window morphodynamics across compatible fan8 remap, local ledger."""
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import tempfile,json
from src.r02_epoch_ledger import Ledger,canonical,pin,token
from src.r02_epoch_morph import MorphModel,state_for,unpack,remap,encode
from src.r02_epoch_physics import patch_wire
from src.r02_joint_checkpoint import wire
from src.r02_stitched_morph import advance
from tools.experiment_r02_stitched_morph import fixtures

DT=500000


def refine(pair):
    a,b=pair
    k=next((r,c) for r in range(a.rows) for c in range(a.cols) if (r,c) not in a.mask)
    return replace(a,mask=a.mask|{k}),b


def request(s,kind,dest=None,budget=F(0)):
    if kind=='advance':return dict(opening=pin(s),dt_ns=DT)
    return dict(opening=pin(s),patches=[patch_wire(v) for v in dest],budget=wire(budget))


def reject(fn,reason=None):
    try:fn()
    except ValueError as e:
        if reason is not None:assert reason in str(e),str(e)
        return 1
    raise AssertionError('unexpected acceptance')


def totals(x,b,p):return tuple(map(sum,zip(*(r+(s,t) for r,s,t in zip(x,b,p)))))


def science():
    counts=dict(cases=0,advances=0,remaps=0,reopens=0,roundtrips=0,rejections=0,heterogeneous=0,energy=0,reference=0,forgeries=0)
    heads=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,(pair,m,x,b,p,d) in enumerate(fixtures()):
            dest=refine(pair);init=state_for(pair,0,0,x,b,p,d)
            path=Path(tmp)/f'{i}.db';l=Ledger(path,init,MorphModel());head=token(l.genesis())
            n,y,bn,pn,dn,r=remap(pair,dest,x,b,p,d,F(0))
            assert (n,y,bn,pn,dn,r)==remap(pair,dest,x,b,p,d,F(0),indexed=False)
            m2,xx,bb,pp,dd,rr=remap(dest,pair,y,bn,pn,dn,F(0))
            assert (m2,xx,bb,pp,dd)==(m,x,b,p,d);counts['roundtrips']+=1
            if i==0:
                before=set(m.keys);k=next(j for j,v in enumerate(n.keys) if v not in before)
                bad=list(bn);bad[k]+=F(1,1000)
                counts['heterogeneous']+=reject(lambda:remap(dest,pair,y,tuple(bad),pn,dn,F(100)),'heterogeneous')
                bad=list(dn);bad[k]+=F(1,1000)
                counts['heterogeneous']+=reject(lambda:remap(dest,pair,y,bn,pn,tuple(bad),F(100)),'heterogeneous')
                v=list(y);row=v[k];assert row[0]>0
                v[k]=(row[0],row[1]+F(1,100),row[2],row[3]);v=tuple(v)
                counts['energy']+=reject(lambda:remap(dest,pair,v,bn,pn,dn,F(0)),'energy budget')
                _,z,zb,zp,zd,rec=remap(dest,pair,v,bn,pn,dn,F(100))
                assert totals(v,bn,pn)==totals(z,zb,zp) and rec['loss']!=wire(F(0))
            for kind in ('advance','remap','advance'):
                old=l.verify(head);s=old['state'];pair0,m0,x0,b0,p0,d0=unpack(s)
                req=request(s,kind,dest)
                if kind=='advance':
                    ref,a,_=advance(pair0,m0,x0,b0,p0,d0,F(DT,2*10**9),tick=s['tick'])
                head=l.commit(head,kind,req);new=l.verify(head);t=new['state'];_,_,x1,b1,p1,d1=unpack(t)
                assert (new['epoch'],new['tick'])==(t['epoch'],t['tick'])
                v,w=totals(x0,b0,p0),totals(x1,b1,p1)
                assert v[0]+v[5]==w[0]+w[5] and v[3]+v[4]==w[3]+w[4]
                if kind=='advance':
                    assert (x1,b1,p1)==ref[:3] and new['receipt']['physical']==encode(ref) and new['receipt']['audit']==a
                    counts['reference']+=1;counts['advances']+=1
                else:
                    assert v==w and new['tick']==old['tick'] and new['epoch']==old['epoch']+1
                    counts['remaps']+=1
                counts['rejections']+=reject(lambda:l.commit(head,kind,req),'stale morph opening')
            assert head[1:3]==(1,2*DT)
            if i==0:
                original=l.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq').fetchall()
                for field in ('pore','bed'):
                    prior=None
                    for seq,h,raw in original:
                        v=json.loads(raw)
                        if seq==2:v['state'][field][0]=wire(F(123))
                        v['prior']=prior;prior=pin(v)
                        l.db.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',(prior,canonical(v),seq))
                    counts['forgeries']+=reject(lambda:l.verify(head[:-1]+(prior,)),'event replay mismatch')
                    l.db.executemany('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',[(h,r,s) for s,h,r in original])
                    assert l.verify(head)
            l.close();l=Ledger(path,init,MorphModel(indexed=False));assert l.verify(head);l.close()
            counts['reopens']+=1;counts['cases']+=1;heads.append(head[-1])
    return dict(counts=counts,heads=heads,tick_ns=2*DT,microsteps=2*counts['advances'],scope='actual local closed dynamic-bed epoch ledger; evolved refinement only, compatible coarsening controls')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

"""Trusted local regional processes; coordinator owns the synchronous barrier."""
from fractions import Fraction as F
from math import fsum,isfinite
import os
from src.m0 import canonical,digest
from src.r02_joint_checkpoint import wire,Proposal
from src.e018_subcycle import exact_receipt,finish_exact,hydro,validate_boundary,ghost_states
from src.mixed_flux_candidate import _state
from src.mixed_exchange_candidate import ghost
from src.mixed_hydrostatic_candidate import face_flux
from src.r02_shared_face import validate,audit_partitions
from src.m1_quantized_payments import face as quantize_face


def layout(c):
    m=c.mesh;validate(m,c.plan);owners=c.plan.owners
    return tuple((o,tuple(i for i,k in enumerate(owners) if k==o),ids,
                  tuple(k for k,(i,j,_,_) in enumerate(m.faces) if owners[i]==o or (j is not None and owners[j]==o))) for o,ids in c.plan.groups)


def evaluate(token,owner,faces,stocks,areas,bed,dt,primitives=None,exterior=None):
    p={i:tuple(_state(tuple(float(v/F(areas[i])) for v in x[:3]))) for i,x in stocks.items()}
    if primitives is not None:
        if set(primitives)!=set(stocks):raise ValueError('primitive coverage')
        p={i:tuple(_state(v)) for i,v in primitives.items()}
    exterior={} if exterior is None else exterior
    if set(exterior)-{k for k,(_,j,_,_) in faces if j is None}:raise ValueError('worker exterior coverage')
    out=[]
    for k,(i,j,L,f) in faces:
        l=p[i];r=p[j] if j is not None else (exterior[k][0] if k in exterior else ghost(l,f))
        left,right,s=face_flux(l,r,bed[i],bed[j] if j is not None else bed[i],f,9.81)
        a,b,_=exact_receipt(stocks,i,j,L,left,right,dt,exterior[k][1] if k in exterior else None)
        out.append((k,(i,j,a,b),L*s))
    return token,owner,tuple(out),os.getpid()


def route(receipts,indices):
    return tuple((k,receipts[k]) for k in indices)


def apply(token,owner,stock,indices,rows):
    if tuple(k for k,_ in rows)!=indices:raise ValueError('receipt route')
    ix={i:k for k,(i,_) in enumerate(stock)};x=tuple(v for _,v in stock)
    delta=[[F(0)]*4 for _ in x];out=[F(0)]*len(x)
    for _,(i,j,l,r) in rows:
        if i not in ix and j not in ix:raise ValueError('foreign receipt')
        if l[0]!=r[0] or l[3]!=r[3]:raise ValueError('shared receipt')
        if i in ix:
            for d,v in enumerate(l):delta[ix[i]][d]-=v
            if l[0]>0:out[ix[i]]+=l[0]
        if j in ix:
            for d,v in enumerate(r):delta[ix[j]][d]+=v
            if l[0]<0:out[ix[j]]-=l[0]
    return token,owner,tuple(zip(ix,finish_exact(x,delta,out))),os.getpid()


def accept(result,token,owner):
    if result[:2]!=(token,owner):raise ValueError('stale worker identity')
    return result[2]


def advance(c,x,dt_ns,steps,*,start=0,workers=None,opening=None,ratio=1,boundary=None,quantization=None):
    if type(start) is not int or start<0 or type(dt_ns) is not int or dt_ns<=0 or type(steps) is not int or steps<=0:raise ValueError('clock')
    if opening is not None and (type(opening) is not tuple or len(opening)!=5 or opening[:2]!=(c.identity,c.epoch) or opening[3]!=start):raise ValueError('opening identity')
    m=c.mesh;groups=layout(c);dt=F(dt_ns,10**9);log=[];pids=set()
    if len(x)!=len(m.keys) or any(len(v)!=4 or any(type(q) is not F for q in v) or v[0]<0 or v[3]<0 or (not v[0] and any(v[1:])) for v in x):raise ValueError('stock')
    if type(ratio) is not int or ratio not in (1,2) or steps%ratio:raise ValueError('regional ratio')
    fine=tuple('/t' in k for k in m.keys)
    if ratio==2 and (not any(fine) or all(fine) or any(not row[0] for row in x)):raise ValueError('multirate fully wet mixed support')
    exterior={}
    if boundary is not None:
        if ratio!=1:raise ValueError('open regional ratio')
        validate_boundary(m,boundary)
        ghosts=ghost_states(m,c.bed,boundary)
        exterior={k:(ghosts[k],v[1]) for k,v in boundary.items()}
    p=hydro(m,x) if ratio==2 else None
    def tasks(fn,args):
        if workers is None:return [fn(*a) for a in args]
        fs=[workers[a[1]].submit(fn,*a) for a in args]
        return [f.result(timeout=15) for f in fs]
    for step in range(steps):
        t=start+step*dt_ns;token=(c.identity,c.epoch,t,t+dt_ns,opening,digest(wire(x)),'flux');args=[]
        if boundary is not None:token=token[:-1]+(digest(wire(tuple(sorted(boundary.items())))),token[-1])
        for o,cells,ids,_ in groups:
            faces=tuple((k,m.faces[k]) for k in ids)
            needed=set(cells)|{j for _,(_,j,_,_) in faces if j is not None}
            args.append((token,o,faces,{i:x[i] for i in needed},{i:m.areas[i] for i in needed},{i:float(c.bed[i]) for i in needed},dt)+(({i:p[i] for i in needed},) if ratio==2 else ((None,{k:exterior[k] for k in ids if k in exterior}) if boundary is not None else ())))
        receipts=[None]*len(m.faces);speeds=[[] for _ in x]
        for (o,_,ids,_),result in zip(groups,tasks(evaluate,args),strict=True):
            rows=accept(result,token,o);pids.add(result[3])
            if tuple(k for k,_,_ in rows)!=ids:raise ValueError('face coverage')
            for k,r,s in rows:
                if receipts[k] is not None or r[:2]!=m.faces[k][:2] or not isfinite(s) or s<0:raise ValueError('face receipt')
                receipts[k]=r;i,j=r[:2];speeds[i].append(s)
                if j is not None:speeds[j].append(s)
        if any(r is None for r in receipts):raise ValueError('missing face')
        rate=max(fsum(s)/a for s,a in zip(speeds,m.areas));cfl=float(dt)*rate
        if not isfinite(cfl) or cfl>.4:raise ValueError('CFL')
        if quantization is not None:
            corrected=[];corrections=[]
            for i,j,l,r in receipts:
                a,b,q=quantize_face(i,j,l,r);corrected.append((i,j,a,b));corrections.append(q)
            receipts=corrected;quantization.append(tuple(corrections))
        token=token[:-1]+('apply',)
        receipts=tuple(receipts);args=[(token,o,tuple((i,x[i]) for i in cells),ids,route(receipts,ids)) for o,cells,_,ids in groups]
        new=[None]*len(x)
        for (o,cells,_,_),result in zip(groups,tasks(apply,args),strict=True):
            rows=accept(result,token,o);pids.add(result[3])
            if tuple(i for i,_ in rows)!=cells:raise ValueError('cell coverage')
            for i,v in rows:new[i]=v
        new=tuple(new);q=hydro(m,new)
        if ratio==2:
            if any(not row[0] for row in new):raise ValueError('multirate fully wet transition')
            p=tuple(v if f or (step+1)%ratio==0 else old for f,v,old in zip(fine,q,p))
        else:p=q
        log.append((x,new,receipts,p,cfl));x=new
    log=tuple(log);audit_partitions(m,log,c.plan,boundary=boundary)
    return (x,log),pids


def propose(journal,expected,dt_ns,steps,*,workers):
    token,x=journal.head()
    if token!=expected:raise ValueError('stale proposal opening')
    if type(dt_ns) is not int or type(steps) is not int or dt_ns<=0 or not 1<=steps<=128 or token[3]+dt_ns*steps>=2**63:raise ValueError('clock/window')
    (y,log),pids=advance(journal.c,x,dt_ns,steps,start=token[3],workers=workers,opening=token)
    return Proposal(token,dt_ns,steps,canonical(wire(y)),canonical(wire(log))),pids

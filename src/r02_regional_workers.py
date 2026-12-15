"""Trusted local regional processes; coordinator owns the synchronous barrier."""
from fractions import Fraction as F
from math import fsum,isfinite
import os
from src.e018_subcycle import exact_receipt,finish_exact,hydro,hydro_cell
from src.mixed_exchange_candidate import ghost
from src.mixed_hydrostatic_candidate import face_flux
from src.r02_shared_face import validate,audit_partitions


def layout(c):
    m=c.mesh;validate(m,c.plan);owners=c.plan.owners
    return tuple((o,tuple(i for i,k in enumerate(owners) if k==o),ids,
                  tuple(k for k,(i,j,_,_) in enumerate(m.faces) if owners[i]==o or (j is not None and owners[j]==o))) for o,ids in c.plan.groups)


def evaluate(token,owner,faces,stocks,areas,bed,dt):
    p={i:hydro_cell(x,areas[i]) for i,x in stocks.items()}
    out=[]
    for k,(i,j,L,f) in faces:
        l=p[i];r=p[j] if j is not None else ghost(l,f)
        left,right,s=face_flux(l,r,bed[i],bed[j] if j is not None else bed[i],f,9.81)
        a,b,_=exact_receipt(stocks,i,j,L,left,right,dt)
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


def assemble_faces(mesh, groups, rows, dt):
    """Same canonical global barrier for both worker transports."""
    receipts = [None]*len(mesh.faces)
    speeds = [[] for _ in mesh.keys]
    for (_, _, ids, _), region in zip(groups, rows, strict=True):
        if tuple(k for k, _, _ in region) != ids:
            raise ValueError('face coverage')
        for k, receipt, speed in region:
            i, j = mesh.faces[k][:2]
            if (type(k) is not int or receipts[k] is not None or receipt[:2] != (i, j)
                    or not isfinite(speed) or speed < 0):
                raise ValueError('face receipt')
            receipts[k] = receipt
            speeds[i].append(speed)
            if j is not None:
                speeds[j].append(speed)
    if any(r is None for r in receipts):
        raise ValueError('missing face')
    cfl = float(dt)*max(fsum(s)/a for s, a in zip(speeds, mesh.areas, strict=True))
    if not isfinite(cfl) or cfl > .4:
        raise ValueError('CFL')
    return tuple(receipts), cfl


def check_stock(mesh, stock):
    if len(stock) != len(mesh.keys) or any(
            len(v) != 4 or any(type(q) is not F for q in v) or
            v[0] < 0 or v[3] < 0 or (not v[0] and any(v[1:])) for v in stock):
        raise ValueError('stock')


def assemble_cells(mesh, groups, rows):
    new = [None]*len(mesh.keys)
    for (_, cells, _, _), region in zip(groups, rows, strict=True):
        if tuple(i for i,_ in region) != cells:
            raise ValueError('cell coverage')
        for i, v in region:
            if type(i) is not int or new[i] is not None or type(v) is not tuple:
                raise ValueError('cell identity')
            new[i] = v
    check_stock(mesh, new)
    return tuple(new)


def advance(c,x,dt_ns,steps,*,start=0,workers=None):
    if type(start) is not int or start<0 or type(dt_ns) is not int or dt_ns<=0 or type(steps) is not int or steps<=0:raise ValueError('clock')
    m=c.mesh;groups=layout(c);dt=F(dt_ns,10**9);log=[];pids=set()
    check_stock(m, x)
    def tasks(fn, args):
        if workers is None:
            results = [fn(*a) for a in args]
        else:
            jobs = [workers[a[1]].submit(fn, *a) for a in args]
            results = [job.result(timeout=15) for job in jobs]
        pids.update(result[3] for result in results)
        return [accept(result, a[0], a[1]) for result, a in zip(results,args,strict=True)]
    for step in range(steps):
        t=start+step*dt_ns;token=(c.identity,c.epoch,t,t+dt_ns);args=[]
        for o,cells,ids,_ in groups:
            faces=tuple((k,m.faces[k]) for k in ids)
            needed=set(cells)|{j for _,(_,j,_,_) in faces if j is not None}
            args.append((token,o,faces,{i:x[i] for i in needed},{i:m.areas[i] for i in needed},{i:float(c.bed[i]) for i in needed},dt))
        receipts, cfl = assemble_faces(m, groups, tasks(evaluate, args), dt)
        args=[(token,o,tuple((i,x[i]) for i in cells),ids,route(receipts,ids)) for o,cells,_,ids in groups]
        new = assemble_cells(m, groups, tasks(apply, args))
        log.append((x,new,receipts,hydro(m,new),cfl))
        x=new
    log=tuple(log);audit_partitions(m,log,c.plan)
    return (x,log),pids

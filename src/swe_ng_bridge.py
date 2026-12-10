"""Offline bounded mass exchange adapter; never a schema19 authority."""
from fractions import Fraction as F
from math import fsum, hypot
from src import natural as n
from src.coastal_reference import tracer
from src.swe_2d_candidate import step
from src.swe_stage_retry import retry_pair
from src.swe_wetdry_limits import diagnostics

DENSITY_NG=10**15


def faces(nx,ny):
    return tuple((str(i),str(j)) for axis in (0,1) for i in range(nx*ny) for j in (((i//nx)*nx+(i+1)%nx) if axis==0 else (i+nx)%(nx*ny),))


def quantize(stock,edges,requested,debt):
    n.need(len(edges)==len(requested)==len(debt),'bridge face shape')
    n.need(len(set(tuple(sorted(e)) for e in edges))==len(edges),'bridge duplicate face')
    delta=dict.fromkeys(stock,0); outgoing=dict(delta); moves=[]; remainder=[]
    for (a,b),v,r in zip(edges,requested,debt):
        n.need(a in stock and b in stock and a!=b and type(v) is F and type(r) is F and abs(r)<1,'bridge face input')
        want=v+r; amount=int(want); rest=want-amount
        n.need(abs(rest)<1 and F(amount)+rest==v+r,'bridge debt closure')
        remainder.append(rest)
        if not amount: continue
        source,dest=(a,b) if amount>0 else (b,a); amount=abs(amount)
        outgoing[source]+=amount; delta[source]-=amount; delta[dest]+=amount
        moves.append(dict(source=source,destination=dest,amount_ng=amount,mode='internal'))
    n.need(all(outgoing[k]<=n.bounded(stock[k]) for k in stock),'bridge donor overdraw')
    result={k:n.bounded(v+delta[k]) for k,v in stock.items()}
    n.need(sum(stock.values())==sum(result.values()),'bridge mass ledger')
    tracer(stock,result,dict.fromkeys(stock,0),moves,(),tuple(tuple(sorted(e)) for e in edges))
    return result,tuple(remainder),moves


def genesis(nx,ny,side_mm,water,discharge,bed):
    n.need(type(nx) is int and type(ny) is int and 3<=nx<=8 and 3<=ny<=8 and type(side_mm) is int and side_mm in (250,500,1000),'bridge geometry')
    n.need(len(water)==len(discharge)==len(bed)==nx*ny,'bridge state shape')
    stock={str(i):n.bounded(v) for i,v in enumerate(water)}
    scale=side_mm**2*10**9
    u=tuple((stock[str(i)]/scale,*q) for i,q in enumerate(discharge)); diagnostics(u)
    return dict(nx=nx,ny=ny,side_mm=side_mm,bed=list(bed),water_ng=stock,q=[list(q) for q in discharge],debt=[[0,1] for _ in faces(nx,ny)],tick=0,version=0)


def advance(s,dt_ns):
    n.need(type(dt_ns) is int and 0<dt_ns<=10**8,'bridge time interval')
    nx,ny,mm=(s[k] for k in ('nx','ny','side_mm')); edges=faces(nx,ny); stock=s['water_ng']; scale=mm**2*10**9; dx=mm/1000
    u=tuple((stock[str(i)]/scale,*q) for i,q in enumerate(s['q'])); diagnostics(u)
    traces=[]; log=[]
    def stage(v,dt,a,cs):
        return step(nx,ny,s['bed'],v,dx,dx,dt,9.81,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=cs,face_log=traces)
    dt=dt_ns/n.NS; raw,imp,used,audit,low=retry_pair(u,dt,stage,log)
    n.need(used==dt and len(traces)==2,'bridge fixed interval rejected')
    flat=[tuple(row for block in trace for row in block) for trace in traces]
    n.need(all(tuple((str(i),str(j)) for i,j,_ in t)==edges for t in flat),'bridge face identity')
    factor=F(dt_ns*mm*DENSITY_NG,2*n.NS*1000)
    requested=tuple((F(a[2])+F(b[2]))*factor for a,b in zip(*flat))
    prior=tuple(F(*r) for r in s['debt']); after,debt,moves=quantize(stock,edges,requested,prior)
    corrected=tuple((after[str(i)]/scale,*v[1:]) for i,v in enumerate(raw)); diagnostics(corrected)
    err=max(abs(F(v[0])*scale-after[str(i)]) for i,v in enumerate(raw))
    n.need(err<=10,'bridge depth error budget')
    n.need(all(not (v[1] or v[2]) or abs(v[0]-w[0])<=1e-6*v[0] for v,w in zip(raw,corrected)),'bridge relative depth perturbation')
    momentum=tuple(dx*dx*fsum(v[k]-w[k] for v,w in zip(corrected,u))-imp[k-1] for k in (1,2))
    n.need(max(map(abs,momentum))<=1e-10,'bridge momentum ledger')
    speed=lambda v:hypot(*v[1:])/v[0] if v[0] else 0.
    energy=lambda a:.5*dx*dx*fsum(v[0]*speed(v)**2 for v in a)
    result=dict(s,water_ng=after,q=[list(v[1:]) for v in corrected],debt=[[v.numerator,v.denominator] for v in debt],tick=n.bounded(s['tick']+dt_ns),version=n.bounded(s['version']+1))
    receipt=dict(start=s['tick'],end=result['tick'],version=result['version'],transfers=moves,volume_residual_ng=sum(after.values())-sum(stock.values()),max_depth_error_ng=float(err),max_debt_ng=float(max(map(abs,debt))),momentum_residual=momentum,bed_impulse=imp,energy_delta=energy(corrected)-energy(raw),max_speed_delta=max(abs(speed(v)-speed(w)) for v,w in zip(raw,corrected)),max_c=max(log[-1][2]),limited_faces=sum(x[1] for x in audit))
    return result,receipt

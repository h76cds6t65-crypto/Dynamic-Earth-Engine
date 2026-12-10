"""Offline T06 fixed water trajectory + passive transport + local bed source."""
from dataclasses import replace
from fractions import Fraction as F
from src.mixed_bed_candidate import Column, exchange, rational
from src.mixed_sediment_candidate import transport


def local_source(columns, dt, *, cached=True):
    """Old-stock IMEX settling, using the existing exact local exchange kernel.

    Returned columns keep the physical settling speed, not the effective one.
    No change to the original explicit kernel's unsafe-step rejection.
    """
    dt=rational(dt)
    if dt<=0 or not columns or type(cached) is not bool: raise ValueError('source step')
    if any(type(k) is not str or not k or type(c) is not Column for k,c in columns.items()): raise ValueError('columns')
    temp={}; cache={}; builds=0; unsafe=[]
    for k,c in sorted(columns.items()):
        if not c.depth:
            temp[k]=c; continue
        key=(c.depth,c.settling)
        if not cached or key not in cache:
            r=c.settling*dt/c.depth
            w=c.settling/(1+r)
            builds+=1
            if cached:cache[key]=(r,w)
        else:r,w=cache[key]
        if r>1:unsafe.append(k)
        temp[k]=replace(c,settling=w)
    rec,n=exchange(temp,dt,cached=cached)
    return {k:replace(v,before=columns[k],after=replace(v.after,settling=columns[k].settling)) for k,v in rec.items()},(builds,n),tuple(unsafe)


def step(mesh,old,new,transfers,columns,dt,*,cached=True):
    if set(columns)!=set(mesh.keys) or type(cached) is not bool:raise ValueError('columns/mesh')
    if any(type(columns[k]) is not Column or columns[k].depth!=F(old[i][0]) for i,k in enumerate(mesh.keys)):raise ValueError('old depth')
    if any(abs(float(columns[k].area)-mesh.areas[i])>1e-15 for i,k in enumerate(mesh.keys)):raise ValueError('area mismatch')
    stock=tuple(columns[k].suspended for k in mesh.keys)
    moved,face,divisions,water=transport(mesh,old,new,transfers,stock,shortcut=cached)
    intermediate={k:replace(columns[k],depth=F(new[i][0]),suspended=moved[i]) for i,k in enumerate(mesh.keys)}
    rec,counts,unsafe=local_source(intermediate,dt,cached=cached)
    out={k:v.after for k,v in rec.items()}
    if sum(c.bed+c.suspended for c in out.values())!=sum(c.bed+c.suspended for c in columns.values()):raise ArithmeticError('global solid ledger')
    if any(c.suspended and not c.depth for c in out.values()):raise ArithmeticError('dry suspension')
    return out,face,rec,(divisions,*counts),water,unsafe

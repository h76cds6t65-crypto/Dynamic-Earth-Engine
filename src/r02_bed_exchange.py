"""Isolated R02: exact T06 local exchange after an E018 sync window.
Fixed fully wet flat hydraulic geometry; computed bed heights are diagnostic.
"""
from dataclasses import replace
from fractions import Fraction as F
from src.e018_subcycle import subcycle_exact
from src.mixed_bed_candidate import Column
from src.mixed_shear_candidate import Material, stress
from src.mixed_morph_candidate import local_source
from src.r01_topology_continuation import audit_scan


def source(mesh, x, bed, dt, *, material=Material(), cached=True, wetdry=False):
    if (type(dt) is not F or dt<=0 or type(cached) is not bool or
        type(wetdry) is not bool or len(x)!=len(mesh.keys) or len(bed)!=len(x) or
        any(type(b) is not F or b<0 for b in bed) or
        any(len(v)!=4 or any(type(a) is not F for a in v) or v[0]<0 or (not wetdry and not v[0]) or (not v[0] and any(v[1:])) or v[3]<0 for v in x)):
        raise ValueError('source domain')
    cols={}; decisions={}; cache={}; evals=0
    for k,a,v,b in zip(mesh.keys,mesh.areas,x,bed,strict=True):
        a=F(a); h,qx,qy=(v[d]/a for d in range(3))
        key=(h,qx,qy)
        if not cached or key not in cache:
            decision=stress(key,material);evals+=1
            if cached:cache[key]=decision
        else:decision=cache[key]
        if decision.status!='SUPPORTED' and not (wetdry and decision.status in ('DRY','UNSUPPORTED_SHALLOW')):raise ValueError(decision.status)
        if wetdry and h and qx*qx+qy*qy>(material.max_speed*h)**2:raise ValueError('UNSUPPORTED_SPEED')
        decisions[k]=decision
        cols[k]=Column(a,h,b,v[3],F(0),F(1600),decision.erosion)
    rec,counts,unsafe=local_source(cols,dt,cached=cached)
    out=[];newbed=[]
    for k,v,b in zip(mesh.keys,x,bed,strict=True):
        r=rec[k]; s=r.after.suspended; t=r.after.bed
        if (min(s,t)<0 or t!=b-r.eroded+r.deposited or s!=v[3]+r.eroded-r.deposited
            or r.eroded>b or r.deposited>v[3] or r.after.depth!=r.before.depth):
            raise ArithmeticError('local stock closure')
        out.append(v[:3]+(s,));newbed.append(t)
    return tuple(out),tuple(newbed),rec,decisions,(evals,*counts),unsafe


def advance(mesh,x,bed,dt,*,material=Material(),cached=True):
    """Two existing microsteps, then source exchange over 2*dt once."""
    moved,log=subcycle_exact(mesh,x,dt,2,ratio=2)
    audit_scan(log)
    y,b,rec,decisions,counts,unsafe=source(mesh,moved,bed,2*dt,material=material,cached=cached)
    if sum(v[3] for v in y)+sum(b)!=sum(v[3] for v in x)+sum(bed):
        raise ArithmeticError('global solid closure')
    for d in range(3):
        if sum(v[d] for v in y)-sum(v[d] for v in x)+sum(v[d] for _,_,rs,_,_ in log for i,j,v in rs if j is None):
            raise ArithmeticError('hydraulic closure')
    return y,b,log,rec,decisions,counts,unsafe

"""R02 local partition scheduling on one authoritative mesh/snapshot, not MPI."""
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
from math import fsum,isfinite
from src.mixed_hydrostatic_candidate import face_flux
from src.mixed_exchange_candidate import ghost
from src.mixed_flux_candidate import _state
from src.e018_subcycle import _subcycle
from src.r02_nonflat_feedback import audit_sided


@dataclass(frozen=True)
class Plan:
    topology: str
    owners: tuple
    groups: tuple


def topology(mesh):
    return sha256(repr((mesh.keys,mesh.areas,mesh.faces)).encode()).hexdigest()


def schedule(mesh,owners):
    if type(owners) is not tuple or len(owners)!=len(mesh.keys) or any(type(v) is not str or not v for v in owners) or len(set(owners))<2:
        raise ValueError('partition owners')
    groups={k:[] for k in sorted(set(owners))}
    for k,(i,j,_,_) in enumerate(mesh.faces):
        groups[owners[i]].append(k)
    return tuple((k,tuple(v)) for k,v in groups.items())


def prepare(mesh,owners):
    return Plan(topology(mesh),owners,schedule(mesh,owners))


def validate(mesh,plan):
    if type(plan) is not Plan or plan.topology!=topology(mesh) or plan.groups!=schedule(mesh,plan.owners):
        raise ValueError('partition topology/schedule')


def partition_rates(mesh,u,z,g,groups):
    if len(u)!=len(mesh.keys) or len(z)!=len(u) or not all(isfinite(v) for v in z) or not isfinite(g) or g<=0:
        raise ValueError('shape/bed/gravity')
    u=tuple(tuple(_state(v)) for v in u)
    speeds=[[] for _ in u];faces=[None]*len(mesh.faces)
    for _,ids in groups:
        for k in ids:
            if faces[k] is not None:raise ValueError('duplicate face')
            i,j,L,f=mesh.faces[k];l=u[i];r=u[j] if j is not None else ghost(l,f)
            left,right,s=face_flux(l,r,z[i],z[j] if j is not None else z[i],f,g)
            if j is None and left[0]!=0:raise ArithmeticError('wall mass')
            faces[k]=(i,j,L,left,right);speeds[i].append(L*s)
            if j is not None:speeds[j].append(L*s)
    if any(v is None for v in faces):raise ValueError('missing face')
    rate=max(fsum(s)/a for s,a in zip(speeds,mesh.areas))
    if not isfinite(rate):raise ArithmeticError('CFL')
    return rate,tuple(faces)


def advance_partitioned(mesh,x,dt,steps,bed,plan,*,indexed=True):
    validate(mesh,plan)
    if len(bed)!=len(mesh.keys) or any(type(v) is not F for v in bed) or type(indexed) is not bool:
        raise ValueError('bed/flag')
    def provider(m,u,z,g,*,ghosts=None):
        if ghosts:raise ValueError('closed partition only')
        return partition_rates(m,u,z,g,plan.groups if indexed else schedule(m,plan.owners))
    return _subcycle(mesh,x,dt,steps,1,tuple(map(float,bed)),bed_rate_fn=provider)


def audit_partitions(mesh,log,plan,*,boundary=None):
    validate(mesh,plan)
    wall,bed,local,*_=audit_sided(mesh,log,boundary=boundary)
    owners=plan.owners;keys=tuple(sorted(set(owners)));checks=seams=positive=negative=mixed=0
    for a,b,rs,_,_ in log:
        actual={k:[F(0)]*4 for k in keys};expected={k:[F(0)]*4 for k in keys}
        for k,u,v in zip(owners,a,b,strict=True):
            for d in range(4):actual[k][d]+=v[d]-u[d]
        for i,j,l,r in rs:
            k=owners[i]
            if j is None:
                for d in range(4):expected[k][d]-=l[d]
            elif owners[j]==k:
                for d in (1,2):expected[k][d]+=r[d]-l[d]
            else:
                seams+=1;mixed+=('/t' in mesh.keys[i])!=('/t' in mesh.keys[j])
                positive+=l[0]>0;negative+=l[0]<0
                for d in range(4):expected[k][d]-=l[d];expected[owners[j]][d]+=r[d]
        if actual!=expected:raise ArithmeticError('partition closure')
        for d in range(4):
            if sum(v[d] for v in actual.values()) != (sum(r[d]-l[d] if j is not None else -l[d] for i,j,l,r in rs) if d in (1,2) else sum(-l[d] for k,(i,j,l,r) in enumerate(rs) if j is None and boundary is not None and k in boundary)):raise ArithmeticError('global closure')
        checks+=4*len(keys)+4
    return dict(local=local,partition_global=checks,seams=seams,mixed=mixed,positive=positive,negative=negative)

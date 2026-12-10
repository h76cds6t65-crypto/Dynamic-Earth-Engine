"""M101 fixed-topology incidence cache; trusted T03 stage only, not runtime."""
from dataclasses import dataclass
from math import fsum,isfinite
from src.mixed_flux_candidate import _state

@dataclass(frozen=True)
class Incidence:
    mesh: object
    rows: tuple

def compile_incidence(mesh):
    rows=[[] for _ in mesh.keys]
    for k,(i,j,_,_) in enumerate(mesh.faces):
        rows[i].append((k,-1))
        if j is not None: rows[j].append((k,1))
    return Incidence(mesh,tuple(tuple(r) for r in rows))

def advance_indexed(cache,u,dt,rate,fluxes):
    mesh=cache.mesh
    if not isfinite(rate) or rate<0 or not isfinite(dt) or dt<=0 or dt*rate>.4: raise ValueError('unsafe time step')
    if len(u)!=len(cache.rows) or len(fluxes)!=len(mesh.faces): raise ValueError('shape')
    tr=[]
    for (i,j,L,f),(a,b,M,_) in zip(fluxes,mesh.faces):
        if (i,j,L)!=(a,b,M): raise ValueError('face order')
        tr.append((i,j,tuple(dt*L*x for x in f)))
    out=tuple(tuple(v[k]+fsum(-tr[e][2][k] if sign<0 else tr[e][2][k] for e,sign in cache.rows[i])/mesh.areas[i] for k in range(3)) for i,v in enumerate(u))
    for v in out: _state(v)
    return out,tuple(tr)

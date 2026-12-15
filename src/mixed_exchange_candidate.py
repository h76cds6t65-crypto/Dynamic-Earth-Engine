"""T03 offline first-order finite-volume mixed planar flat-bed exchange."""
from dataclasses import dataclass
from math import fsum, hypot, isfinite, sqrt
from src.mixed_mesh_candidate import cells, multistrip_cells, edge_index, _area2
from src.mixed_flux_candidate import Frame, rotated, _state

@dataclass(frozen=True)
class Geometry:
    keys: tuple
    areas: tuple
    faces: tuple


def geometry(rows, cols, side_mm, refined):
    return geometry_from_cells(cells(rows,cols,side_mm,refined))


def multistrip_geometry(rows,cols,side_mm,refined):
    return geometry_from_cells(multistrip_cells(rows,cols,side_mm,refined))


def geometry_from_cells(p):
    """Shared T03 face construction for trusted T01 polygon builders."""
    keys=tuple(p); ix={k:i for i,k in enumerate(keys)}
    areas=tuple(_area2(p[k][1])/8_000_000 for k in keys)
    faces=[]
    for owners in edge_index(p).values():
        k,a,b=owners[0]; j=ix[owners[1][0]] if len(owners)==2 else None
        faces.append((ix[k],j,hypot(b[0]-a[0],b[1]-a[1])/2000,Frame.from_edge(a,b)))
    return Geometry(keys,areas,tuple(faces))


def ghost(u, f):
    h,x,y=u; q=x*f.nx+y*f.ny
    return h,x-2*q*f.nx,y-2*q*f.ny


def signal(u,f,g):
    h,x,y=u
    return abs((x*f.nx+y*f.ny)/h)+sqrt(g*h) if h else 0.


def rates(mesh,u,g):
    if len(u)!=len(mesh.keys) or not isfinite(g) or g<=0: raise ValueError('shape/gravity')
    u=tuple(tuple(_state(v)) for v in u)
    speeds=[[] for _ in u]; fluxes=[]
    for i,j,L,f in mesh.faces:
        l=u[i]; r=u[j] if j is not None else ghost(l,f)
        a=max(signal(l,f,g),signal(r,f,g))
        v=rotated(l,r,f,g)
        # Axis-aligned outer walls, reflected normal q gives exact zero mass.
        if j is None and v[0]!=0: raise ArithmeticError('wall mass flux')
        fluxes.append((i,j,L,v)); speeds[i].append(L*a)
        if j is not None: speeds[j].append(L*a)
    rate=max(fsum(s)/a for s,a in zip(speeds,mesh.areas))
    if not isfinite(rate): raise ArithmeticError('nonfinite CFL')
    return rate,tuple(fluxes)


def advance(mesh,u,dt,rate,fluxes):
    if not isfinite(rate) or rate<0 or not isfinite(dt) or dt<=0 or dt*rate>.4: raise ValueError('unsafe time step')
    delta=[[] for _ in u]; transfers=[]
    for i,j,L,f in fluxes:
        v=tuple(dt*L*x for x in f)
        delta[i].append(tuple(-x for x in v))
        if j is not None: delta[j].append(v)
        transfers.append((i,j,v))
    out=tuple(tuple(v[k]+fsum(d[k] for d in delta[i])/mesh.areas[i] for k in range(3)) for i,v in enumerate(u))
    for v in out: _state(v)
    return out,tuple(transfers)


def run(rows,cols,side_mm,refined,initial,duration,*,g=9.81,cfl=.35,cached=True):
    if not isfinite(duration) or duration<=0 or not isfinite(cfl) or not 0<cfl<=.4: raise ValueError('duration/CFL')
    mesh=geometry(rows,cols,side_mm,refined); builds=1
    u=tuple(tuple(_state(v)) for v in initial); t=0.; history=[]
    while t<duration:
        if not cached and history: mesh=geometry(rows,cols,side_mm,refined); builds+=1
        rate,fluxes=rates(mesh,u,g)
        dt=min(duration-t,cfl/rate) if rate else duration-t
        if dt<=0 or t+dt==t or len(history)>=10000: raise ArithmeticError('step budget')
        out,tr=advance(mesh,u,dt,rate,fluxes)
        history.append((t,dt,dt*rate,u,out,tr)); u=out; t+=dt
    return mesh,u,t,tuple(history),builds

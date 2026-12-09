"""Bounded periodic Cartesian SWE; offline, fixed bed, binary64."""
from dataclasses import dataclass
from math import fsum, isfinite
from src.swe_reference_candidate import physical
from src.swe_topography_candidate import face, reconstruct


def normal_face(left, right, zl, zr, g):
    """Local (h, normal q, tangent q); shared mass/tangent and sided normal flux."""
    mass, ml, mr = face(left[:2], right[:2], zl, zr, g)
    top = max(zl, zr)
    hl, nl, tl = reconstruct(left, zl, top)
    hr, nr, tr = reconstruct(right, zr, top)
    a = max(physical(hl,nl,g)[2], physical(hr,nr,g)[2])
    tang = .5*((nl*tl/hl if hl else 0.)+(nr*tr/hr if hr else 0.)-a*(tr-tl))
    return (mass,ml,tang),(mass,mr,tang)


def axis_face(left, right, zl, zr, g, axis):
    if axis == 0:
        return normal_face(left,right,zl,zr,g)
    swap = lambda v:(v[0],v[2],v[1])
    a,b = normal_face(swap(left),swap(right),zl,zr,g)
    return swap(a),swap(b)


def speeds(state,g):
    h,x,y=state
    return physical(h,x,g)[2],physical(h,y,g)[2]


def step(nx,ny,bed,u,dx,dy,dt,g):
    """Trusted validated grid and CFL-limited dt; return immutable states and bed impulse."""
    east=tuple((i//nx)*nx+(i+1)%nx for i in range(nx*ny))
    north=tuple((i+nx)%(nx*ny) for i in range(nx*ny))
    west=tuple((i//nx)*nx+(i-1)%nx for i in range(nx*ny))
    south=tuple((i-nx)%(nx*ny) for i in range(nx*ny))
    fx=tuple(axis_face(u[i],u[j],bed[i],bed[j],g,0) for i,j in enumerate(east))
    fy=tuple(axis_face(u[i],u[j],bed[i],bed[j],g,1) for i,j in enumerate(north))
    rx,ry=dt/dx,dt/dy
    out=tuple(tuple(v[k]+rx*(fx[west[i]][1][k]-fx[i][0][k])+ry*(fy[south[i]][1][k]-fy[i][0][k]) for k in range(3)) for i,v in enumerate(u))
    impulse=(dt*dy*fsum(b[1]-a[1] for a,b in fx),dt*dx*fsum(b[2]-a[2] for a,b in fy))
    return out,impulse


@dataclass(frozen=True)
class Result:
    states: tuple
    steps: int
    elapsed_s: float
    min_h: float
    residual: tuple
    bed_impulse: tuple


def run(nx,ny,bed,states,dx,dy,duration,g=9.81,cfl=.4):
    if type(nx) is not int or type(ny) is not int or min(nx,ny)<2 or nx*ny>4096 or len(bed)!=nx*ny or len(states)!=nx*ny:
        raise ValueError('grid shape')
    if not all(isfinite(v) and v>0 for v in (dx,dy,duration,g,cfl)) or cfl>.4 or not all(isfinite(z) for z in bed):
        raise ValueError('grid parameters')
    u=tuple(tuple(v) for v in states); bed=tuple(bed)
    if any(len(v)!=3 for v in u): raise ValueError('state shape')
    initial=u; t=0.; count=0; low=min(v[0] for v in u); impulses=[]
    while t<duration:
        a=tuple(speeds(v,g) for v in u)
        rate=max(v[0] for v in a)/dx+max(v[1] for v in a)/dy
        dt=min(duration-t,cfl/rate) if rate else duration-t
        if dt<=0 or t+dt==t or count>=10000: raise ArithmeticError('step budget')
        u,impulse=step(nx,ny,bed,u,dx,dy,dt,g)
        for v in u: speeds(v,g)
        low=min(low,min(v[0] for v in u)); impulses.append(impulse); t+=dt; count+=1
    b=tuple(fsum(v[k] for v in impulses) for k in range(2))
    d=tuple((fsum(v[k] for v in u)-fsum(v[k] for v in initial))*dx*dy for k in range(3))
    return Result(u,count,t,low,(d[0],d[1]-b[0],d[2]-b[1]),b)

"""W02 fixed-bed extension of existing M0R36 numerical flux; offline only."""
from dataclasses import dataclass
from math import fsum, isfinite
from src.swe_reference_candidate import physical, flux


def reconstruct(state, z, top):
    h, *q = state
    a = max(0., h-(top-z))
    return (a, *(v if a == h else v*a/h for v in q))


def face(left, right, zl, zr, g):
    """Shared mass flux, two momentum fluxes including bed pressure correction."""
    top = max(zl, zr)
    l, r = reconstruct(left, zl, top), reconstruct(right, zr, top)
    mass, momentum = flux(l, r, g)
    def pressure(h): return .5*g*h*h
    return mass, momentum+(pressure(left[0])-pressure(l[0])), momentum+(pressure(right[0])-pressure(r[0]))


@dataclass(frozen=True)
class Result:
    h: tuple
    q: tuple
    elapsed_s: float
    steps: int
    min_h: float
    volume_residual: float
    momentum_residual: float
    boundary_impulse: float
    bed_impulse: float
    max_depth_change: float
    max_abs_q: float


def run(bed, depth, discharge, dx, duration, g=9.81, cfl=.4, *, boundary_kind="wall"):
    if boundary_kind not in ("wall", "periodic"):
        raise ValueError("boundary kind")
    n = len(bed)
    if not 2 <= n <= 2000 or len(depth)!=n or len(discharge)!=n:
        raise ValueError('grid shape')
    if not all(isfinite(v) and v>0 for v in (dx,duration,g,cfl)) or cfl>.4 or not all(isfinite(z) for z in bed):
        raise ValueError('grid/parameters')
    h, q = tuple(depth), tuple(discharge)
    initial_h, initial_q = h, q
    t=0.; steps=0; low=min(h); drift=0.; peak=max(map(abs,q)); boundary=[]; bed_force=[]
    while t<duration:
        u=tuple(zip(h,q)); a=max(physical(*v,g)[2] for v in u)
        dt=min(duration-t,cfl*dx/a) if a else duration-t
        if dt<=0 or t+dt==t or steps>=100000:
            raise ArithmeticError('step budget')
        periodic = boundary_kind == "periodic"
        seam = face(u[-1],u[0],bed[-1],bed[0],g) if periodic else None
        faces=[seam if periodic else face((h[0],-q[0]),u[0],bed[0],bed[0],g)]
        faces.extend(face(u[i],u[i+1],bed[i],bed[i+1],g) for i in range(n-1))
        faces.append(seam if periodic else face(u[-1],(h[-1],-q[-1]),bed[-1],bed[-1],g))
        if not periodic and (faces[0][0]!=0 or faces[-1][0]!=0):
            raise ArithmeticError('wall mass flux')
        ratio=dt/dx
        h=tuple(h[i]+ratio*(faces[i][0]-faces[i+1][0]) for i in range(n))
        q=tuple(q[i]+ratio*(faces[i][2]-faces[i+1][1]) for i in range(n))
        for v in zip(h,q): physical(*v,g)
        boundary.append(0. if periodic else dt*(faces[0][2]-faces[-1][1]))
        bed_force.append(dt*fsum(f[2]-f[1] for f in (faces[:-1] if periodic else faces[1:-1])))
        low=min(low,min(h)); drift=max(drift,max(abs(a-b) for a,b in zip(h,initial_h))); peak=max(peak,max(map(abs,q)))
        t+=dt; steps+=1
    b, z = fsum(boundary), fsum(bed_force)
    return Result(h,q,t,steps,low,(fsum(h)-fsum(initial_h))*dx,
                  (fsum(q)-fsum(initial_q))*dx-b-z,b,z,drift,peak)

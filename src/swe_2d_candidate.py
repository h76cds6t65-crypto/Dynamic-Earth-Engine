"""Bounded periodic Cartesian SWE; offline, fixed bed, binary64."""
from dataclasses import dataclass
from math import fsum, isfinite
from src.swe_reference_candidate import physical
from src.swe_topography_candidate import face, reconstruct
from src.swe_wetdry_limits import pressure_pair, drain, diagnostics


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


def mc(a,b):
    if a*b <= 0: return 0.
    return (1. if a>0 else -1.)*min(2*abs(a),2*abs(b),.5*abs(a+b))


def step(nx,ny,bed,u,dx,dy,dt,g,*,muscl=False,strict=False,terrain=False,adaptive=False,audit=None,courant_log=None,face_log=None,skip_dry=False):
    """Trusted validated grid and CFL-limited dt; return immutable states and bed impulse."""
    east=tuple((i//nx)*nx+(i+1)%nx for i in range(nx*ny))
    north=tuple((i+nx)%(nx*ny) for i in range(nx*ny))
    west=tuple((i//nx)*nx+(i-1)%nx for i in range(nx*ny))
    south=tuple((i-nx)%(nx*ny) for i in range(nx*ny))
    if terrain and not (muscl and strict): raise ValueError("terrain requires strict MUSCL")
    if adaptive and not terrain: raise ValueError("adaptive requires terrain")
    if skip_dry and not adaptive: raise ValueError("skip_dry requires adaptive")
    rates=[]
    sources=[]
    pressures=[]
    fallbacks=[]
    def faces(plus,minus,axis):
        if terrain:
            fields=tuple((v[0]+z,v[1],v[2],z) for v,z in zip(u,bed))
            known=tuple(min(u[i][0],u[plus[i]][0],u[minus[i]][0])<=0 for i in range(len(u))) if skip_dry else None
            slope=tuple((0.,)*4 if known is not None and known[i] else tuple(mc(v[k]-fields[minus[i]][k],fields[plus[i]][k]-v[k]) for k in range(4)) for i,v in enumerate(fields))
            a=tuple(tuple(v[k]+.5*slope[i][k] for k in range(4)) for i,v in enumerate(fields))
            b=tuple(tuple(v[k]-.5*slope[i][k] for k in range(4)) for i,v in enumerate(fields))
            left=tuple((e-z,x,y) for e,x,y,z in a)
            right=tuple((e-z,x,y) for e,x,y,z in b)
            if adaptive:
                fallback=tuple((known[i] if known is not None else min(u[i][0],u[plus[i]][0],u[minus[i]][0])<=0) or min(left[i][0],right[i][0])<.5*u[i][0] for i in range(len(u)))
                a=tuple(fields[i] if f else a[i] for i,f in enumerate(fallback))
                b=tuple(fields[i] if f else b[i] for i,f in enumerate(fallback))
                left=tuple(u[i] if f else left[i] for i,f in enumerate(fallback))
                right=tuple(u[i] if f else right[i] for i,f in enumerate(fallback))
                fallbacks.append(sum(fallback))
                pressures.append(tuple(pressure_pair(left[i],right[j],a[i][3],b[j][3],g) for i,j in enumerate(plus)))
            elif min(v[0] for v in left+right)<=0: raise ArithmeticError("nonpositive reconstructed depth")
            rates.append(max(speeds(v,g)[axis] for v in left+right))
            sources.append(tuple(-g*v[0]*(a[i][3]-b[i][3]) for i,v in enumerate(u)))
            return tuple(axis_face(left[i],right[j],a[i][3],b[j][3],g,axis) for i,j in enumerate(plus))
        if not muscl:
            if strict: rates.append(max(speeds(v,g)[axis] for v in u))
            return tuple(axis_face(u[i],u[j],bed[i],bed[j],g,axis) for i,j in enumerate(plus))
        slope=tuple(tuple(mc(v[k]-u[minus[i]][k],u[plus[i]][k]-v[k]) for k in range(3)) for i,v in enumerate(u))
        left=tuple(tuple(v[k]+.5*slope[i][k] for k in range(3)) for i,v in enumerate(u))
        right=tuple(tuple(v[k]-.5*slope[i][k] for k in range(3)) for i,v in enumerate(u))
        if min(v[0] for v in left+right)<=0: raise ArithmeticError('nonpositive reconstructed depth')
        rates.append(max(speeds(v,g)[axis] for v in left+right))
        return tuple(axis_face(left[i],right[j],bed[i],bed[j],g,axis) for i,j in enumerate(plus))
    fx=faces(east,west,0)
    fy=faces(north,south,1)
    if strict:
        courant=dt*(rates[0]/dx+rates[1]/dy)
        if courant_log is not None: courant_log.append(courant)
        if courant>.5: raise ArithmeticError("stage Courant bound")
    rx,ry=dt/dx,dt/dy
    active=0
    if adaptive:
        (fx,fy),active=drain(u,(fx,fy),(east,north),(rx,ry),pressures)
    out=tuple(tuple(v[k]+rx*(fx[west[i]][1][k]-fx[i][0][k])+ry*(fy[south[i]][1][k]-fy[i][0][k]) for k in range(3)) for i,v in enumerate(u))
    impulse=(dt*dy*fsum(b[1]-a[1] for a,b in fx),dt*dx*fsum(b[2]-a[2] for a,b in fy))
    if terrain:
        out=tuple((h,x+rx*sources[0][i],y+ry*sources[1][i]) for i,(h,x,y) in enumerate(out))
        impulse=(impulse[0]+dt*dy*fsum(sources[0]),impulse[1]+dt*dx*fsum(sources[1]))
    if adaptive:
        speed,energy=diagnostics(out)
        if audit is not None: audit.append((sum(fallbacks),active,speed,energy))
    if face_log is not None: face_log.append(tuple(tuple((i,j,a[0]) for i,(j,(a,b)) in enumerate(zip(plus,block))) for plus,block in ((east,fx),(north,fy))))
    return out,impulse


@dataclass(frozen=True)
class Result:
    states: tuple
    steps: int
    elapsed_s: float
    min_h: float
    residual: tuple
    bed_impulse: tuple


def run(nx,ny,bed,states,dx,dy,duration,g=9.81,cfl=.4,*,scheme="first",audit=None,retry_log=None):
    if type(nx) is not int or type(ny) is not int or min(nx,ny)<2 or nx*ny>4096 or len(bed)!=nx*ny or len(states)!=nx*ny:
        raise ValueError('grid shape')
    if not all(isfinite(v) and v>0 for v in (dx,dy,duration,g,cfl)) or cfl>.4 or not all(isfinite(z) for z in bed):
        raise ValueError('grid parameters')
    u=tuple(tuple(v) for v in states); bed=tuple(bed)
    if any(len(v)!=3 for v in u): raise ValueError('state shape')
    if scheme not in ("first","rk2","muscl","muscl_rk2","terrain_rk2","adaptive_rk2"): raise ValueError("scheme")
    strict=scheme!="first"
    adaptive=scheme=="adaptive_rk2"
    terrain=scheme in ("terrain_rk2","adaptive_rk2")
    if retry_log is not None and not adaptive: raise ValueError("retry requires adaptive_rk2")
    if adaptive: diagnostics(u)
    if strict and not adaptive and (min(v[0] for v in u)<=0 or (not terrain and len(set(bed))!=1)): raise ValueError("new schemes require fully wet flat bed")
    initial=u; t=0.; count=0; low=min(v[0] for v in u); impulses=[]
    while t<duration:
        a=tuple(speeds(v,g) for v in u)
        rate=max(v[0] for v in a)/dx+max(v[1] for v in a)/dy
        dt=min(duration-t,cfl/rate) if rate else duration-t
        if dt<=0 or t+dt==t or count>=10000: raise ArithmeticError('step budget')
        old=u
        if retry_log is not None:
            from src.swe_stage_retry import retry_pair
            def stage(state,delta,local,cs):
                return step(nx,ny,bed,state,dx,dy,delta,g,muscl=True,strict=True,terrain=True,adaptive=True,audit=local,courant_log=cs)
            u,impulse,dt,local,low_step=retry_pair(old,dt,stage,retry_log)
            if t+dt==t: raise ArithmeticError('retry clock stalled')
            if audit is not None: audit.extend(local)
            low=min(low,low_step); impulses.append(impulse); t+=dt; count+=1
            continue
        u,impulse=step(nx,ny,bed,u,dx,dy,dt,g,muscl=scheme in ("muscl","muscl_rk2","terrain_rk2","adaptive_rk2"),strict=strict,terrain=terrain,adaptive=adaptive,audit=audit)
        for v in u: speeds(v,g)
        if strict and not adaptive and min(v[0] for v in u)<=0: raise ArithmeticError("nonpositive stage depth")
        low=min(low,min(v[0] for v in u))
        if scheme in ("rk2","muscl_rk2","terrain_rk2","adaptive_rk2"):
            v,imp2=step(nx,ny,bed,u,dx,dy,dt,g,muscl=scheme in ("muscl_rk2","terrain_rk2","adaptive_rk2"),strict=True,terrain=terrain,adaptive=adaptive,audit=audit)
            for a in v: speeds(a,g)
            if not adaptive and min(a[0] for a in v)<=0: raise ArithmeticError("nonpositive stage depth")
            low=min(low,min(a[0] for a in v))
            u=tuple(tuple(.5*(a+b) for a,b in zip(x,y)) for x,y in zip(old,v))
            impulse=tuple(.5*(a+b) for a,b in zip(impulse,imp2))
            if adaptive: diagnostics(u)
        low=min(low,min(v[0] for v in u)); impulses.append(impulse); t+=dt; count+=1
    b=tuple(fsum(v[k] for v in impulses) for k in range(2))
    d=tuple((fsum(v[k] for v in u)-fsum(v[k] for v in initial))*dx*dy for k in range(3))
    return Result(u,count,t,low,(d[0],d[1]-b[0],d[2]-b[1]),b)

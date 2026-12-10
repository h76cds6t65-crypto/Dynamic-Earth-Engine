"""Offline local film closure; not an integrated transport solver."""
from math import exp, expm1, hypot, isfinite, sqrt, fsum
from src.swe_wetdry_limits import diagnostics


def regime(state, slope, nu, length, *, smooth=False, front=True, g=9.81):
    diagnostics((state,))
    h,x,y=state
    if len(slope)!=2 or not all(isfinite(v) for v in (*slope,nu,length,g)) or min(nu,length,g)<=0:
        raise ValueError('film parameters')
    if h==0: return 'dry'
    if not smooth or front or not .0001<=h<=.001 or h/length>.01 or hypot(*slope)>.01:
        return 'swe'
    speed=hypot(x,y)/h; terminal=g*h*h*hypot(*slope)/(3*nu)
    if max(speed,terminal)*h/nu>1 or max(speed,terminal)/sqrt(g*h)>.1:
        return 'swe'
    return 'near_rest' if max(speed,terminal)<=1e-5 else 'laminar'


def advance(state,slope,nu,length,dt,*,smooth=False,front=True,g=9.81):
    kind=regime(state,slope,nu,length,smooth=smooth,front=front,g=g)
    if not isfinite(dt) or dt<=0: raise ValueError('dt')
    if kind=='swe': raise ValueError('outside film scope')
    h,*q=state
    if kind=='dry': return state,dict(kind=kind,drive=(0.,0.),drag=(0.,0.),work=0.,loss=0.,momentum_residual=(0.,0.),energy_residual=0.)
    k=3*nu/(h*h); a=tuple(h*g*s for s in slope); eq=tuple(v/k for v in a)
    if not isfinite(k*dt) or k*dt<1e-6 or k*dt>1e6: raise ValueError('bounded source interval')
    f=-expm1(-k*dt); f2=-expm1(-2*k*dt)
    d=tuple(v-w for v,w in zip(q,eq)); end=tuple(v+f*(w-v) for v,w in zip(q,eq))
    integral=tuple(w*dt+v*f/k for w,v in zip(eq,d))
    drive=tuple(v*dt for v in a); drag=tuple(-k*v for v in integral)
    work=fsum(v*w for v,w in zip(a,integral))/h
    loss=k/h*fsum(w*w*dt+2*w*v*f/k+v*v*f2/(2*k) for w,v in zip(eq,d))
    change=(fsum(v*v for v in end)-fsum(v*v for v in q))/(2*h)
    out=(h,*end); diagnostics((out,))
    mr=tuple(v-u-b-c for v,u,b,c in zip(end,q,drive,drag)); er=change-work+loss
    if not all(isfinite(v) for v in (*drive,*drag,work,loss,*mr,er)) or loss<0 or max(map(abs,(*mr,er)))>1e-12:
        raise ArithmeticError('film ledger')
    return out,dict(kind=kind,drive=drive,drag=drag,work=work,loss=loss,momentum_residual=mr,energy_residual=er)

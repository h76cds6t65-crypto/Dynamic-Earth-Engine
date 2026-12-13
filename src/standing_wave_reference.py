"""Offline linearized gravity wave about rest. Not nonlinear exact SWE."""
from math import pi, sin, cos, sqrt, exp, hypot
from cmath import exp as cexp
from functools import lru_cache
L=8.; H=1.; G=9.81; C=sqrt(G*H)

def sinc(x): return sin(x)/x if x else 1.

def phases(n,k):
    return tuple((cos(2*pi*(k[0]*(i+.5)+k[1]*(j+.5))/n),sin(2*pi*(k[0]*(i+.5)+k[1]*(j+.5))/n)) for j in range(n) for i in range(n))

@lru_cache(maxsize=8)
def cached_phases(n,k): return phases(n,k)

def reference(n,k,t,eps,kind='continuum',steps=None,scheme='rk2',cached=False):
    if n<2 or k not in ((1,0),(1,1)) or eps<=0 or t<0: raise ValueError('bounded reference')
    dx=L/n; theta=tuple(2*pi*v/n for v in k); amp=eps*sinc(theta[0]/2)*sinc(theta[1]/2)
    if kind=='continuum': w=tuple(2*pi*v/L for v in k); damp=0.
    elif kind in ('semi','discrete'): w=tuple(sin(v)/dx for v in theta); damp=C*sum(1-cos(v) for v in theta)/dx
    else: raise ValueError('reference kind')
    length=hypot(*w); omega=C*length
    if kind=='discrete':
        if not steps or scheme not in ('first','rk2'): raise ValueError('time discretization')
        z=complex(-damp,omega)*t/steps; p=(1+z if scheme=='first' else 1+z+z*z/2)**steps
    else: p=cexp(complex(-damp,omega)*t)
    return tuple((H+amp*p.real*a,amp*C*p.imag*w[0]/length*b,amp*C*p.imag*w[1]/length*b) for a,b in (cached_phases(n,k) if cached else phases(n,k)))

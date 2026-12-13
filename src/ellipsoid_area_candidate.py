"""Read-only nominal WGS84 geodetic rectangles, not physical terrain area."""
from math import sin, cos, sqrt, atanh, pi, isfinite, fsum
A=6378137.0
F=1/298.257223563
E2=F*(2-F)
RAD=pi/180_000_000
POLE=90_000_000
TURN=360_000_000

def bounds(s,n,w,span):
    if any(type(x) is not int for x in (s,n,w,span)) or not (-POLE<=s<n<=POLE and -2*POLE<=w<2*POLE and 0<span<=TURN):
        raise ValueError('invalid integer geodetic bounds')

def band(s,n,a=A,e2=E2):
    # Integral in t=sin(phi), stable even for very narrow polar bands.
    lo=sin(s*RAD); hi=sin(n*RAD)
    dt=2*sin((n-s)*RAD/2)*sin((2*POLE-abs(s+n))*RAD/2)
    e=sqrt(e2)
    den=(1-e2*lo*lo)*(1-e2*hi*hi)
    q=dt*(1+e2*lo*hi)/den
    r=atanh(e*dt/(1-e2*lo*hi))/e if e else dt
    return a*a*(1-e2)*(q+r)/2

def area(s,n,w,span):
    bounds(s,n,w,span)
    return band(s,n)*(span*RAD)

def batch(rectangles, *, cached=False):
    cache={}; out=[]
    for s,n,w,span in rectangles:
        bounds(s,n,w,span)
        if cached:
            key=(s,n)
            if key not in cache: cache[key]=band(s,n)
            value=cache[key]
        else: value=band(s,n)
        out.append(value*(span*RAD))
    return out

def seam_parts(s,n,w,span):
    bounds(s,n,w,span)
    first=min(span,2*POLE-w)
    return ((s,n,w,first),) if first==span else ((s,n,w,first),(s,n,-2*POLE,span-first))

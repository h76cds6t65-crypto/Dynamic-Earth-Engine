"""Nominal radial cube-to-reference-ellipsoid cell area; no runtime authority."""
from math import sqrt, fsum
from src import cube_topology_candidate as cube
from src.ellipsoid_area_candidate import A, F
# Positive abscissae, weights for fixed Gauss-Legendre order 8.
_NW = ((0.1834346424956498,0.3626837833783620),(0.5255324099163290,0.3137066458778873),(0.7966664774136267,0.2223810344533745),(0.9602898564975363,0.1012285362903763))
_NODES = tuple((sign*x,w) for x,w in _NW for sign in (-1,1))

def key(n,c):
    f,i,j=cube.cell(n,c)
    i=min(i,n-1-i); j=min(j,n-1-j)
    return (0,i,j) if f<4 else (1,min(i,j),max(i,j))

def _rule(n,i):
    k=max(1,(4+n-1)//n)
    h=1/(n*k); start=-1+2*i/n
    return tuple((start+(2*s+1+x)*h,w*h) for s in range(k) for x,w in _NODES)

def _area(n,k,sphere):
    f,i,j=k; d=1.0 if sphere else 1/(1-F)**2
    def density(u,v):
        # In equatorial frames q_z=v; in polar frames q_z=+/-1.
        if f==0: s=1+u*u+d*v*v; t=1+u*u+d*d*v*v
        else: s=d+u*u+v*v; t=d*d+u*u+v*v
        return A*A*sqrt(t)/(s*s)
    return fsum(w*z*density(u,v) for u,w in _rule(n,i) for v,z in _rule(n,j))

def area(n,c,*,sphere=False):
    if type(sphere) is not bool: raise ValueError('sphere flag')
    return _area(n,key(n,c),sphere)

def batch(n,*,sphere=False,cached=False):
    cube.size(n)
    if type(sphere) is not bool or type(cached) is not bool: raise ValueError('flags')
    cache={}; out=[]
    for c in cube.cells(n):
        k=key(n,c)
        if cached:
            if k not in cache: cache[k]=_area(n,k,sphere)
            out.append(cache[k])
        else: out.append(_area(n,k,sphere))
    return out

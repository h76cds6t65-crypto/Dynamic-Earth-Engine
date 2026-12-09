"""Offline rectangular uniform-flow Manning reference; NOT a transient solver."""
from fractions import Fraction as F
from math import isqrt
from functools import lru_cache


def positive(x):
    if isinstance(x, bool) or not isinstance(x, (int, F)) or x <= 0:
        raise ValueError('positive exact SI rational required')
    return F(x)


def root_floor(x, power):
    if type(x) is not int or x < 0 or power not in (3, 6):
        raise ValueError('root domain')
    lo, hi = 0, 1 << ((x.bit_length()+power-1)//power)
    while lo < hi:
        mid = (lo+hi+1)//2
        if mid**power <= x:
            lo = mid
        else:
            hi = mid-1
    return lo


def mass_ng(width, depth, slope, roughness, dt, *, optimized=True):
    """Floor mass through a whole rectangular cross section, in ng.
    Arguments in m, m, m/m, s/m^(1/3), s; density 1000 kg/m³.
    Exact floor because (A sqrt(S) R^(2/3) dt rho/n)^6 is rational.
    """
    w,h,s,n,t = map(positive, (width,depth,slope,roughness,dt))
    if type(optimized) is not bool: raise ValueError('mode')
    a=w*h; r=a/(w+2*h)
    p=(a*t*10**15/n)**6 * r**4 * s**3
    q=p.numerator//p.denominator
    return root_floor(isqrt(q),3) if optimized else root_floor(q,6)


def strip(dx,depth,n,*,optimized=True):
    """One closed step; no claim of maintaining steady flow at closed ends."""
    dx,depth,n=map(positive,(dx,depth,n))
    if dx not in (F(1),F(1,2),F(1,4)) or depth not in (F(4,25),F(8,25)) or n not in (F(3,200),F(3,100)):
        raise ValueError('bounded fixture')
    count=int(16/dx); stock=dx*depth*10**15
    if stock.denominator!=1: raise ValueError('nonintegral stock')
    stock=int(stock); q=mass_ng(1,depth,F(1,2000),n,F(1,256),optimized=optimized)
    if q>stock: raise ArithmeticError('donor exhausted')
    before=[stock]*count; after=before.copy()
    for i in range(count-1):
        after[i]-=q; after[i+1]+=q
    assert min(after)>=0 and sum(before)==sum(after)
    return dict(dx_m=str(dx),depth_m=str(depth),n=str(n),face_count=count-1,face_mass_ng=q,water_residual_ng=sum(after)-sum(before),min_stock_ng=min(after),before_ng=before,after_ng=after)

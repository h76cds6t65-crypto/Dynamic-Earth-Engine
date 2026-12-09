"""Offline fully wet uniform-depth plane vector flux, not a dynamic solver."""
from math import isqrt
from .uniform_flow_reference import positive, root_floor
from .dynamic_manning import exact, RHO_NG

def plane_mass(width, depth, sx, sy, n, dt):
    """Signed integer ng per normal face, two components, exact rational floor."""
    w,h,n,t=map(positive,(width,depth,n,dt));sx,sy=map(exact,(sx,sy))
    ss=sx*sx+sy*sy
    if not ss:return (0,0)
    common=(w*t*RHO_NG/n)**12*h**20/ss**3
    def component(s):
        if not s:return 0
        p=common*s**12
        q=root_floor(isqrt(isqrt(p.numerator//p.denominator)),3)
        return q if s>0 else -q
    return component(sx),component(sy)

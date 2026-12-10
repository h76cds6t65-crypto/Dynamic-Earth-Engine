"""Offline donor limits; pressure terms stay outside the transport cap."""
from math import hypot, isfinite


def pressure_pair(left, right, zl, zr, g):
    top = max(zl, zr)
    pl, pr = (.5*g*v[0]**2 for v in (left, right))
    a, b = (.5*g*max(0.,v[0]-(top-z))**2 for v,z in ((left,zl),(right,zr)))
    p = .5*(a+b)
    return p+pl-a, p+pr-b


def drain(u, faces, neighbors, ratios, pressures):
    """One donor scale per cell for all outward faces; common flux stays shared."""
    out = [0.]*len(u)
    for fs, plus, r in zip(faces,neighbors,ratios):
        for i,(a,b) in enumerate(fs):
            q=a[0]
            out[i if q>=0 else plus[i]] += r*abs(q)
    factors=tuple(.99*v[0]/o if o>.99*v[0] else 1. for v,o in zip(u,out))
    result=[]; active=0
    for axis,(fs,plus,ps) in enumerate(zip(faces,neighbors,pressures)):
        k=axis+1; block=[]
        for i,((a,b),(pa,pb)) in enumerate(zip(fs,ps)):
            f=1. if a[0]==0 else factors[i if a[0]>0 else plus[i]]
            if f==1.:
                block.append((a,b)); continue
            active+=1
            block.append(tuple(tuple(p+f*(v[j]-p) if j==k else f*v[j] for j in range(3)) for v,p in ((a,pa),(b,pb))))
        result.append(tuple(block))
    return tuple(result),active


def diagnostics(states):
    vmax=emax=0.
    for h,x,y in states:
        if not all(isfinite(v) for v in (h,x,y)) or h<0 or (h==0 and (x or y)):
            raise ValueError('invalid wet/dry state')
        v=hypot(x/h,y/h) if h else 0.
        e=.5*h*v*v
        if not isfinite(v) or not isfinite(e): raise ArithmeticError('nonfinite velocity/energy')
        vmax=max(vmax,v); emax=max(emax,e)
    return vmax,emax

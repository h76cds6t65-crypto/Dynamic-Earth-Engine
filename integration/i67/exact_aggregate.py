"""Opt-in exact layer aggregation for I65; no state, coefficient or wire change.
Use only in isolated single-threaded worker; reference remains unmodified.
"""
from fractions import Fraction as F
from contextlib import contextmanager

def grouped_mass(rows):
    if type(rows) not in (list,tuple):
        return sum((v for _,v in rows),F(0))
    buckets={}
    for _,m in rows:
        if type(m) is not F:
            return sum((v for _,v in rows),F(0))
        d=m.denominator;buckets[d]=buckets.get(d,0)+m.numerator
    return sum((F(n,d) for d,n in buckets.items()),F(0))

def geometry_for(phi, reference):
    def geometry(a,b,datum,area):
        if type(datum) is not F or type(area) is not F:
            return reference(a,b,datum,area)
        groups=[{}, {}, {}]
        for p,m in a+b:
            if type(p) is not int or not 0<=p<3 or type(m) is not F:
                return reference(a,b,datum,area)
            g=groups[p];d=m.denominator;g[d]=g.get(d,0)+m.numerator
        masses=[sum((F(n,d) for d,n in g.items()),F(0)) for g in groups]
        bulk=sum((m/2650/(1-p) for m,p in zip(masses,phi,strict=True)),F(0))
        return datum+bulk/area,bulk-sum(masses,F(0))/2650
    return geometry

@contextmanager
def exact_aggregate(model):
    import layered, coupled, coast_friction, bounded
    # Only the original geometry and mass aliases, including generated I64 module.
    ns=[vars(x) for x in (layered,coupled,coast_friction,bounded)]
    ns.append(type(model).__call__.__globals__)
    mass,geom=layered.mass,layered.geometry
    replacement=geometry_for(layered.PHI,geom);saved=[]
    try:
        for n in ns:
            for k,old,new in [('mass',mass,grouped_mass),('geometry',geom,replacement)]:
                if n.get(k) is not old:raise ValueError('unexpected alias: '+k)
                saved.append((n,k,old));n[k]=new
        yield
    finally:
        for n,k,v in reversed(saved):n[k]=v

"""M245: exact diagnostic, two fully submerged saturated columns (not runtime)."""
from fractions import Fraction as F

WATER = 10**6  # ng/mm³
GJ = F(981,100)*F(1,10**15)  # J/(ng mm)

def coefficients(geometry):
    a0,z0,a1,z1,rho,p,q = geometry
    if any(type(x) is not int for x in geometry) or min(a0,a1)<=0 or rho<=1000 or not 0<p<q:
        raise ValueError('fixed positive areas, dense solid, 0<porosity<1 required')
    # same solid and porosity in both columns
    solid_per_mm3=F(rho*1000*(q-p),q)
    pore_per_solid=F(WATER*p,rho*1000*(q-p))
    return ((a0,a1),(z0,z1),(1/(a0*solid_per_mm3),1/(a1*solid_per_mm3)),pore_per_solid)

def state(c, solids, surface_total):
    areas,bases,thickness_per_ng,ratio=c
    pores=tuple(s*ratio for s in solids)
    if any(x.denominator!=1 for x in pores):raise ValueError('noninteger saturated pore stock')
    beds=tuple(z+s*k for z,s,k in zip(bases,solids,thickness_per_ng))
    stage=(F(surface_total,WATER)+sum(a*b for a,b in zip(areas,beds)))/sum(areas)
    if stage<max(beds):raise ValueError('not fully submerged')
    ideal=areas[0]*WATER*(stage-beds[0])
    n=ideal.numerator//ideal.denominator
    # Exact quadratic minimum; on tie choose lower first stock.
    n+=int(ideal-n>F(1,2))
    surface=(n,surface_total-n)
    return beds,pores,stage,surface,energy(c,solids,pores,beds,surface)

def energy(c,solids,pores,beds,surface):
    areas,bases,_,_=c
    return GJ*sum((s+p)*(z+b)/2 + w*(b+F(w,2*WATER*a))
                  for a,z,b,s,p,w in zip(areas,bases,beds,solids,pores,surface))

def exchange(geometry,solids,water,move,*,cache=None):
    if len(geometry)!=7 or len(solids)!=2 or any(type(x) is not int for x in (*geometry,*solids,water,move)) or min(*solids,water)<0:
        raise ValueError('integer finite stocks and geometry required')
    after=(solids[0]-move,solids[1]+move)
    if min(after)<0:raise ValueError('finite solid donor exceeded')
    if cache is None:c=coefficients(geometry)
    else:
        if geometry not in cache:cache[geometry]=coefficients(geometry)
        c=cache[geometry]
    b0,p0,h0,w0,e0=state(c,solids,water)
    b1,p1,h1,w1,e1=state(c,after,water)
    if sum(p0)!=sum(p1) or h0!=h1 or sum(w0)!=water or sum(w1)!=water:raise AssertionError('closure')
    no_adjust=energy(c,after,p1,b1,w0)
    return (b0,p0,h0,w0,e0),(b1,p1,h1,w1,e1),no_adjust-e1

def batch(cases,*,cached=False):
    cache={} if cached else None
    return tuple(exchange(*args,cache=cache) for args in cases)

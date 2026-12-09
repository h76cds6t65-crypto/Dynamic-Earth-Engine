"""Offline one-wet-donor candidate using existing dimensioned rate-law constants.
Prescribed water trajectory; no authoritative solver or geometry updates.
"""
from decimal import Decimal, localcontext
from functools import lru_cache
from math import exp, log1p
from src import rate_sediment as rate
from src.natural import NS
NG = 10**12
SIDE = 1000
C = rate.SETTLING_MM_S * SIDE**2 * 10**6  # ng/s
Q = (200, 0, 400, 100)  # kg/s, four quarter-second stages
SCALE = 10**40

@lru_cache(maxsize=256)
def sink_factor(w, q, dt):
    """Integrated competing sink over affine positive water mass; q in ng."""
    with localcontext() as ctx:
        ctx.prec = 60
        if q:
            survival = ((Decimal(w-q)/w).ln() * (1+Decimal(C)*dt/(NS*q))).exp()
        else:
            survival = (-Decimal(C)*dt/(NS*w)).exp()
        return int((1-survival)*SCALE)

def step(bed, sus, w, q, dt, *, cached=True):
    if any(type(v) is not int or v<0 for v in (bed,sus,w,q,dt)) or not 0<dt<=NS or not 0<=q<w or type(cached) is not bool:
        raise ValueError('bounded wet donor')
    total=bed+sus; potential=q*SIDE//(1000*rate.EROSION_PER_M_DEN)
    e=min(bed,potential//2); bed-=e; sus+=e
    removed=sus*(sink_factor if cached else sink_factor.__wrapped__)(w,q,dt)//SCALE
    exported=removed*q*NS//(q*NS+C*dt)
    sus-=removed; bed+=removed-exported
    e=min(bed,potential-potential//2); bed-=e; sus+=e
    if min(bed,sus,exported)<0 or bed+sus+exported!=total: raise ArithmeticError('solid ledger')
    return bed,sus,exported

def run(divisor, *, candidate=True, cached=True, bed=1000*NG, suspended=NG):
    if type(divisor) is not int or divisor not in (4,8,16,32) or type(candidate) is not bool or type(cached) is not bool or any(type(v) is not int or v<0 for v in (bed,suspended)):
        raise ValueError('fixture')
    dt=NS//divisor; w=1000*NG; out=waterout=0; initial=bed+suspended; rows=[]
    for flow in Q:
        q=flow*NG//divisor
        for _ in range(divisor//4):
            if candidate: bed,suspended,x=step(bed,suspended,w,q,dt,cached=cached)
            else:
                b,s,r=rate.transport({'a':bed,'z':0},{'a':suspended,'z':0},{'a':w,'z':0},{'a':w-q,'z':0},[dict(source='a',destination='z',amount_ng=q,mode='sea-out')] if q else [],{'z'},side_mm=SIDE,dt_ns=dt,faces=[('a','z')])
                bed,suspended,x=b['a'],s['a'],r['sediment_out_ng']
            w-=q; waterout+=q; out+=x
            if min(bed,suspended,w,out)<0 or bed+suspended+out!=initial or w+waterout!=1000*NG: raise ArithmeticError('ledger')
        rows.append((bed,suspended,out,w))
    return tuple(rows)

def exact():
    """Independent continuous solution on each quarter-second segment, ample bed.
    W'= -Q; S'=E-(Q+C)S/W. For Q>0 the particular solution is E*W/C;
    homogeneous factor (W1/W0)**(1+C/Q). Q=0 has E=0.
    """
    bed,sus,out,w=1000.,1.,0.,1000.; c=C/NG; rows=[]
    for q in Q:
        e=q*SIDE/(1000*rate.EROSION_PER_M_DEN); w1=w-q/4
        if q:
            f=exp((1+c/q)*log1p(-q/(4*w)))
            s1=e*w1/c+(sus-e*w/c)*f
        else: s1=sus*exp(-c/(4*w))
        removed=sus+e/4-s1; x=removed*q/(q+c)
        bed+=removed-x-e/4; out+=x; sus=s1; w=w1
        rows.append((bed,sus,out,w))
    return tuple(rows)

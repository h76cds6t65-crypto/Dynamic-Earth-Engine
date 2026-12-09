"""Offline bounded M1 candidates, not authoritative runtime operators."""
from decimal import Decimal, localcontext
from functools import lru_cache
from src.natural import NS

NG = 10**12

def boundary_step(w, f, dt, *, quadratic=True):
    if type(f) is not int or f not in (1,2,4,8): raise ValueError('resolution')
    side=1000//f; mass=side**2*10**6; cap=NS*side**2//10**6
    if type(dt) is not int or not 0<dt<=cap//4: raise ValueError('step cap')
    if len(w)!=5*f+1 or any(type(v) is not int or not 1000*mass<=v<=2000*mass for v in w) or w[0]!=1000*mass: raise ValueError('flat wet bounded strip')
    if type(quadratic) is not bool: raise ValueError('boundary policy')
    def proposals(a):
        u,v=a[1]-a[0],a[2]-a[0]
        gradient=7*u-v if quadratic else 4*u
        if gradient<0: gradient=4*u
        return (-(gradient*dt//(16*cap)),)+tuple((1 if x>=y else -1)*(abs(x-y)*dt//(8*cap)) for x,y in zip(a[1:],a[2:]))
    def apply(q):
        a=list(w)
        for i,v in enumerate(q):
            if i: a[i]-=v
            a[i+1]+=v
        if not all(1000*mass<=v<=2000*mass for v in a) or sum(a)-sum(w)!=q[0]: raise ArithmeticError('bounded ledger')
        return tuple(a)
    q1=proposals(w); q2=proposals(apply(q1)); q=tuple((1 if a+b>=0 else -1)*(abs(a+b)//2) for a,b in zip(q1,q2))
    return apply(q),-q[0]

@lru_cache(maxsize=8)
def _sink_factor(divisor):
    with localcontext() as c:
        c.prec=50
        return int((1-(-Decimal(11)/100/divisor).exp())*10**40)

def sediment_split(divisor, *, cached=True, bed_ng=1000*NG):
    if type(divisor) is not int or divisor not in (4,8,16,32): raise ValueError('divisor')
    if type(bed_ng) is not int or bed_ng<10*NG: raise ValueError('bounded bed')
    initial=bed_ng; s=out=dep=0; erosion=10*NG//divisor
    for _ in range(divisor):
        bed_ng-=erosion; s+=erosion//2
        factor=(_sink_factor if cached else _sink_factor.__wrapped__)(divisor)
        removed=s*factor//10**40; exported=removed*10//11; deposited=removed-exported
        s-=removed; s+=erosion-erosion//2; bed_ng+=deposited; out+=exported; dep+=deposited
        if min(s,bed_ng,out,dep)<0 or bed_ng+s+out!=initial: raise ArithmeticError('solid ledger')
    return dict(suspension_kg=s/NG,export_kg=out/NG,deposited_kg=dep/NG,eroded_kg=10,residual_ng=bed_ng+s+out-initial)

"""Offline finite-bed prescribed piecewise-rate split; not a runtime rate law."""
from decimal import Decimal, localcontext
from functools import lru_cache
from math import exp, cosh, sinh, sqrt
NG=10**12
SCALE=10**40
# rates in tenths per second; stage duration 1/4 s
RATES=((20,6,2),(0,1,3),(30,0,4),(2,10,1))

@lru_cache(maxsize=64)
def factors(a,b,c,d,order):
    with localcontext() as ctx:
        ctx.prec=60
        return (int((1-(-Decimal(a)/(10*d*order)).exp())*SCALE),
                int((1-(-Decimal(b+c)/(10*d)).exp())*SCALE))

def split(divisor, *, symmetric=True, cached=True, bed=10*NG, suspended=NG):
    if type(divisor) is not int or divisor not in (4,8,16,32): raise ValueError('divisor')
    if type(symmetric) is not bool or type(cached) is not bool: raise ValueError('policy')
    if any(type(v) is not int or v<0 for v in (bed,suspended)): raise ValueError('mass')
    initial=bed+suspended; out=0; stages=[]
    for a,b,c in RATES:
        ef,sf=(factors if cached else factors.__wrapped__)(a,b,c,divisor,2 if symmetric else 1)
        for _ in range(divisor//4):
            q=bed*ef//SCALE; bed-=q; suspended+=q
            q=suspended*sf//SCALE; x=q*b//(b+c) if b+c else 0
            suspended-=q; bed+=q-x; out+=x
            if symmetric:
                q=bed*ef//SCALE; bed-=q; suspended+=q
            if min(bed,suspended,out)<0 or bed+suspended+out!=initial: raise ArithmeticError('ledger')
        stages.append((bed,suspended,out))
    return tuple(stages)

def exact(bed=10., suspended=1.):
    """Independent 2x2 exponential via trace/discriminant, export by balance."""
    total=bed+suspended; rows=[]
    for a,b,c in RATES:
        a,b,c=a/10,b/10,c/10
        h=-(a+b+c)/2; z=sqrt(((b+c-a)/2)**2+a*c)
        p=exp(h/4); q=sinh(z/4)/z if z else .25; r=cosh(z/4)
        bed,suspended=(p*(r*bed+q*((-a-h)*bed+c*suspended)),
                       p*(r*suspended+q*(a*bed+(-b-c-h)*suspended)))
        rows.append((bed,suspended,total-bed-suspended))
    return tuple(rows)

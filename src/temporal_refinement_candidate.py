"""M165 independent discrete oracle and mathematical decay diagnostic, not solver."""
from fractions import Fraction
from decimal import Decimal, localcontext
from src.natural import NS, need, bounded

DIVISIONS=(1,2,4,8,16,32,64)

def reference(cloud,surface,soil,capacity,area,conductivity,tau,n,*,integer=True):
    for q in (cloud,surface,soil,capacity,area,conductivity,tau): bounded(q)
    need(type(n) is int and n in DIVISIONS and tau>=NS and soil<=capacity and area>0,'reference domain')
    dt=NS//n; initial=cloud; rows=[]
    for _ in range(n):
        rain=cloud*dt//tau if integer else int(Fraction(cloud*dt,tau))
        cloud-=rain; surface+=rain
        drive=area*conductivity*dt//NS if integer else int(Fraction(area*conductivity*dt,NS))
        uptake=min(surface,capacity-soil,drive);surface-=uptake;soil+=uptake
        rows.append((rain,uptake,cloud,surface,soil))
    exact=Fraction(initial)*Fraction(tau-dt,tau)**n
    gap=Fraction(cloud)-exact
    need(0<=gap<n,'rounding bound')
    with localcontext() as ctx:
        ctx.prec=60
        exp=Decimal(initial)*(-Decimal(NS)/Decimal(tau)).exp()
        unrounded=Decimal(exact.numerator)/Decimal(exact.denominator)
        return dict(rows=rows,cloud_fraction=[exact.numerator,exact.denominator],floor_gap=[gap.numerator,gap.denominator],continuous_cloud=str(exp),discretization_error_ng=str(unrounded-exp),native_error_ng=str(Decimal(cloud)-exp))

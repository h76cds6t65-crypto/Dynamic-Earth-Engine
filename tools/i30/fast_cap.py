"""Optional exact common-denominator specialization, NOT activated in I30."""
from math import isfinite
from fractions import Fraction
from src.m1_capped_donor import KG,BUDGET,capped_donor

def nearest(n,d):
    q,r=divmod(n,d);return q+int(2*r>d or (2*r==d and q%2))

def fast_cap(packets,rows):
    packets=tuple(packets);rows=tuple(rows)
    if any(type(m) is not int or m<0 for m in packets) or any(not isinstance(k,str) or type(v) not in (int,float) or type(p) not in (int,float) or not isfinite(v) or not isfinite(p) or v<0 or p<0 for k,v,p in rows) or len({k for k,_,_ in rows})!=len(rows):return capped_donor(packets,rows)
    stock=sum(packets);sf=0.0;df=0.0
    for m in packets:sf+=m/KG
    for _,v,_ in rows:df+=float(v)
    if not isfinite(sf) or not isfinite(df):raise ValueError('nonfinite sum')
    scale=sf/df if df>sf else 1.0;rem=sf;dyadic=[]
    for k,v,p in rows:
        proposed=min(rem,float(v)*scale);rem-=proposed
        if proposed!=p:raise ValueError('worker paid recurrence mismatch')
        dyadic.append((k,*v.as_integer_ratio(),*p.as_integer_ratio()))
    den=max((max(d,b) for _,_,d,_,b in dyadic),default=1)
    numbers=[(k,n*(den//d)*KG,a*(den//b)*KG) for k,n,d,a,b in dyadic]
    total=sum(n for _,n,_ in numbers);capped=total>stock*den
    divisor=total if capped else den
    values=[(k,n*stock if capped else n,a) for k,n,a in numbers]
    err_num=max((abs(n*den-a*divisor) for _,n,a in values),default=0);err_den=den*divisor
    if err_num*BUDGET.denominator>err_den*BUDGET.numerator:raise ValueError('worker compatibility budget exceeded')
    paid={k:nearest(n,divisor) for k,n,_ in values};excess=sum(paid.values())-stock
    if excess>0:
        elig=sorted((divisor-2*(paid[k]*divisor-n),k) for k,n,_ in values if paid[k]*divisor>n)
        if excess>len(elig):raise ArithmeticError('projection invariant')
        for _,k in elig[:excess]:paid[k]-=1
    if sum(paid.values())>stock or any(paid[k]<0 or abs(paid[k]*divisor-n)>=divisor for k,n,_ in values):raise ArithmeticError('projection invariant')
    return tuple(sorted(paid.items())),Fraction(err_num,err_den),capped

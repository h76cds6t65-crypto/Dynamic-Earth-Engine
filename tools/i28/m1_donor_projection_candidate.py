"""Candidate integer donor projection, NOT an activated coastal solver.
Inputs are already physically limited, nonnegative payments in ng. Reject
true aggregate over-demand. Use nearest-even unchanged unless it overdraws;
then remove one quantum from the cheapest rounded-up entries, stable by ID.
"""
from fractions import Fraction

def project_donor(stock, rows):
    if type(stock) is not int or stock < 0:
        raise ValueError('invalid opening stock')
    exact={}
    for key, value in rows:
        if not isinstance(key,str) or key in exact or type(value) not in (int,float,Fraction):
            raise ValueError('invalid payment identity/value')
        q=Fraction(value)
        if q<0: raise ValueError('negative payment')
        exact[key]=q
    if sum(exact.values())>stock:
        raise ValueError('raw aggregate exceeds opening stock')
    paid={k:round(q) for k,q in exact.items()}
    excess=sum(paid.values())-stock
    if excess>0:
        # Squared-error increase for decrementing p by 1: 1-2*(p-q).
        eligible=sorted((k for k,q in exact.items() if paid[k]>q),key=lambda k:(1-2*(paid[k]-exact[k]),k))
        if excess>len(eligible): raise ArithmeticError('projection invariant')
        for k in eligible[:excess]: paid[k]-=1
    if sum(paid.values())>stock or any(p<0 or abs(p-exact[k])>=1 for k,p in paid.items()):
        raise ArithmeticError('projection invariant')
    return tuple(sorted(paid.items()))

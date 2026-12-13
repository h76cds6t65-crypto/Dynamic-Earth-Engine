"""Isolated common-time ring exchange, not a natural-cycle rate model."""
from math import comb
from fractions import Fraction
from src.catchment_exchange import exchange
from src.natural import need, bounded, NS

NAMES = ('a', 'b', 'c')

def simulate(initial, rate_den, steps, *, indexed=True):
    need(type(initial) is tuple and len(initial)==3, 'initial stores')
    for x in initial:
        bounded(x)
    need(type(rate_den) is int and rate_den in (1,2), 'declared rate')
    need(type(steps) is int and 0<steps<=64 and NS%steps==0, 'common time step')
    need(type(indexed) is bool, 'indexed flag')
    stocks=dict(zip(NAMES,initial)); receipts=[]; dt=NS//steps; denominator=rate_den*steps
    for k in range(steps):
        edges=[(f'{a}-{b}',a,b,stocks[a]//denominator) for a,b in zip(NAMES,NAMES[1:]+NAMES[:1])]
        r=exchange(stocks,edges,k*dt,(k+1)*dt,indexed=indexed)
        stocks=r['after_ng']; receipts.append(r)
    return tuple(stocks[k] for k in NAMES), receipts

def binomial_weights(steps, rate_den, *, recurrence=False):
    """Independent exact discrete reference, grouped transition counts."""
    need(type(steps) is int and 0<steps<=64 and type(rate_den) is int and rate_den in (1,2), 'reference scope')
    d=steps*rate_den; a=d-1; w=[0,0,0]
    if recurrence and a:
        term=a**steps
        for k in range(steps+1):
            w[k%3]+=term
            if k<steps:
                term,rem=divmod(term*(steps-k),(k+1)*a)
                need(rem==0,'exact binomial recurrence')
    else:
        for k in range(steps+1):
            w[k%3]+=comb(steps,k)*a**(steps-k)
    need(sum(w)==d**steps,'reference normalization')
    return tuple(w),d**steps

def discrete(initial, steps, rate_den, *, recurrence=False):
    w,d=binomial_weights(steps,rate_den,recurrence=recurrence)
    return tuple(Fraction(sum(initial[(i-j)%3]*w[j] for j in range(3)),d) for i in range(3))

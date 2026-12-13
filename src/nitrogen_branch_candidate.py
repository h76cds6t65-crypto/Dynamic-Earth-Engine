"""Isolated elemental N accounting; prescribed rates, no native coupling."""
from fractions import Fraction


def simulate(initial, rates, steps, *, indexed=False):
    if (type(initial) is not tuple or len(initial) != 4 or
        any(type(x) is not int or x < 0 for x in initial) or
        type(rates) is not tuple or len(rates) != 3 or
        any(type(x) is not Fraction or x < 0 for x in rates) or
        type(steps) is not int or not 1 <= steps <= 64 or
        type(indexed) is not bool or max(rates[0], sum(rates[1:])) > steps):
        raise ValueError('invalid stock, rate or common time step')
    a,b,c = rates
    ratios = tuple((r/steps).as_integer_ratio() for r in rates)
    rows=[]
    state=initial
    for k in range(steps):
        o,d,p,g=state
        donors=(o,d,d)
        if indexed:
            x,y,z=(v*num//den for v,(num,den) in zip(donors,ratios))
        else:
            x,y,z=(int(v*r/steps) for v,r in zip(donors,rates))
        after=(o-x,d+x-y-z,p+y,g+z)
        if min(after)<0 or sum(after)!=sum(state):
            raise ArithmeticError('invalid ledger')
        rows.append((k,k+1,steps,state,(x,y,z),after))
        state=after
    return state,tuple(rows)

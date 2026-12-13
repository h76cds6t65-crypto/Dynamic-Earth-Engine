"""Isolated two-pool elemental N feedback; synthetic rates, no native writes."""
from fractions import Fraction


def simulate(initial, growth, recycle, steps, *, indexed=False):
    if (type(initial) is not tuple or len(initial) != 2 or
        any(type(v) is not int or v < 0 for v in initial) or not sum(initial) or
        type(steps) is not int or not 1 <= steps <= 128 or
        any(type(r) is not Fraction or not 0 <= r <= steps for r in (growth,recycle)) or
        type(indexed) is not bool):
        raise ValueError('stocks/rates/clock')
    total = sum(initial)
    gp, gq = (growth/(total*steps)).as_integer_ratio()
    rp, rq = (recycle/steps).as_integer_ratio()
    a,b = initial
    rows=[]
    for k in range(steps):
        if indexed:
            uptake = a*b*gp//gq
            release = b*rp//rq
        else:
            uptake = int(growth*a*b/(total*steps))
            release = int(recycle*b/steps)
        if not (0 <= uptake <= a and 0 <= release <= b):
            raise ArithmeticError('donor')
        aa,bb = a-uptake+release,b+uptake-release
        if min(aa,bb)<0 or aa+bb!=total:
            raise ArithmeticError('closure')
        rows.append((k,k+1,steps,(a,b),(uptake,release),(aa,bb)))
        a,b=aa,bb
    return (a,b),tuple(rows)

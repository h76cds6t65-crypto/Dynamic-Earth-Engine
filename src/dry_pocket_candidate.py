"""Exact static unit-width channel geometry, not a hydrodynamic solver."""
from fractions import Fraction as F


def pockets(bed, widths, stage):
    if (len(bed) != len(widths)+1 or not 1 <= len(widths) <= 4096
        or any(type(z) not in (int,F) for z in bed)
        or any(type(w) is not int or w <= 0 for w in widths)
        or type(stage) not in (int,F)):
        raise ValueError('bounded rational channel geometry')
    depth = tuple(F(stage)-z for z in bed)
    rows = []
    for a,b,w in zip(depth,depth[1:],widths):
        if max(a,b) <= 0:
            continue
        if min(a,b) >= 0:
            length,volume = F(w), w*(a+b)/2
        else:
            length = w*max(a,b)/abs(b-a)
            volume = length*max(a,b)/2
        if a > 0 and rows:
            # Prior segment is necessarily wet when its shared vertex is wet.
            # Join only if this is not the first segment.
            if last_wet:
                old_l,old_v = rows.pop()
                length,volume = length+old_l,volume+old_v
        rows.append((length,volume))
        last_wet = b > 0
    return tuple(rows)


def ledger(rows):
    masses = tuple(v*1000000 for _,v in rows)
    whole = tuple(int(m) for m in masses)
    total = sum(masses,F(0))
    return (whole, total, int(total), total-int(total),
            int(total)-sum(whole), sum(m>0 and q==0 for m,q in zip(masses,whole)))


def query(bed,widths,stages,*,cached=False):
    bed,widths,stages = tuple(bed),tuple(widths),tuple(stages)
    memo = {}
    result = []
    for s in stages:
        if type(s) not in (int,F):
            raise ValueError('rational stage required')
        if cached and s in memo:
            row = memo[s]
        else:
            p = pockets(bed,widths,s)
            row = (p,ledger(p))
            if cached:
                memo[s] = row
        result.append(row)
    return tuple(result)

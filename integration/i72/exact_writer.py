"""Exact I65 writer path, in a single isolated process. No changes to the verifier."""
from contextlib import contextmanager
from fractions import Fraction as F
from threading import active_count
from exact_aggregate import exact_aggregate, grouped_mass


def decode(reference):
    def read(raw):
        # For the precise list[str,str] schema comparing normalized strings
        # is equivalent to comparing their canonical JSON representations.
        if type(raw) is not list or len(raw) != 2 or type(raw[0]) is not str or type(raw[1]) is not str:
            return reference(raw)
        a, b = raw
        v = F(int(a, 16), int(b, 16))
        if hex(v.numerator) != a or hex(v.denominator) != b:
            raise ValueError('fraction wire')
        return v
    return read


def move(a, b, out, inc, target):
    """Preserve every positive stratum and its position. Skip exhausted withdrawals."""
    from src.coast_mixed_support import require
    mass = grouped_mass
    start = mass(a)
    require(0 <= out <= start and inc >= 0 and target >= 0, 'active donor')
    opening = start + mass(b)
    active = start-out+inc
    keep = [(1,inc)] if inc else []
    remain = out
    for i,(p,m) in enumerate(a):
        if not remain:
            # This path only receives the validated immutable positive layers of I65.
            keep.extend(a[i:])
            break
        q = min(m, remain)
        remain -= q
        if m > q:
            keep.append((p,m-q))
    lower = list(b)
    while lower and active < target:
        p,m = lower.pop(0)
        q = min(m, target-active)
        keep.append((p,q))
        active += q
        if m > q:
            lower.insert(0,(p,m-q))
    while active > target:
        p,m = keep.pop()
        q = min(m, active-target)
        active -= q
        lower.insert(0,(p,q))
        if m > q:
            keep.append((p,m-q))
    total = opening-out+inc
    paid = mass(keep)
    require(paid+mass(lower) == total and paid == min(target,total), 'layer closure')
    return tuple(keep), tuple(lower)


@contextmanager
def accelerated(model):
    import layered
    from src.r02_epoch_physics import fraction
    ns = type(model).__call__.__globals__
    if active_count()!=1 or layered.fraction is not fraction or ns['layers'] is not layered.layers:
        raise RuntimeError('isolated original model required')
    original = ns['layers']
    with exact_aggregate(model):
        try:
            layered.fraction = decode(fraction)
            ns['layers'] = move
            yield
        finally:
            ns['layers'] = original
            layered.fraction = fraction

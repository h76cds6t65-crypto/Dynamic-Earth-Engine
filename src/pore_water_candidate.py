"""M216 isolated finite pore-water bookkeeping, not a hydrology solver."""
from fractions import Fraction as F
from src.natural import need
from src.mixed_grain_volume_candidate import mixed
from src.weathering_candidate import GEOMETRY


def _quantity(n):
    need(type(n) is int and n >= 0, 'nonnegative integer water ng')
    return n


def local_capacity_exchange(w, a, b, request):
    """M216 local displacement/fill, with caller-validated finite request."""
    if min(w,a,b,request)<0 or w>a:
        raise ValueError("pore domain")
    displaced = max(0,w-b)
    remaining = w-displaced
    fill = min(request,b-remaining)
    return displaced,fill,remaining+fill

def exchange_capacity(before, after, water, pool, requests):
    """All three maps use declared geometry roles; capacities in integer ng."""
    for row in (before, after, water, requests):
        need(type(row) is dict and set(row) == set(GEOMETRY), 'known geometry registry')
        for n in row.values(): _quantity(n)
    _quantity(pool)
    need(sum(requests.values()) <= pool, 'pre-step finite pool')
    out = {}
    for role in GEOMETRY:
        w, a, b = water[role], before[role], after[role]
        need(w <= a, 'initial pore overfill')
        displaced,fill,new = local_capacity_exchange(w,a,b,requests[role])
        out[role] = dict(before_ng=w, capacity_before_ng=a, capacity_after_ng=b,
                         displaced_ng=displaced, requested_ng=requests[role],
                         accepted_ng=fill, unmet_ng=requests[role]-fill, after_ng=new)
    newpool = pool+sum(r['displaced_ng']-r['accepted_ng'] for r in out.values())
    need(newpool >= 0 and sum(water.values())+pool == sum(r['after_ng'] for r in out.values())+newpool, 'water closure')
    return dict(roles=out,pool_before_ng=pool,pool_after_ng=newpool,water_residual_ng=0)


def pore(*args, densities, water, pool, requests, indexed=False):
    need(type(indexed) is bool,'indexed flag')
    dry = mixed(*args,densities=densities,indexed=indexed)
    def caps(phase):
        def cap(role):
            n,d = dry[phase][role]['pore_mm3']
            return n*10**6//d if indexed else int(F(n,d)*10**6)
        return {r:cap(r) for r in GEOMETRY}
    ledger=exchange_capacity(caps('before'),caps('after'),water,pool,requests)
    return dict(dry=dry,water=ledger,unknown_pore_roles=tuple(r for r in dry['after'] if r not in GEOMETRY),scope='DECLARED_INSTANT_DISPLACEMENT_NOT_HYDROLOGY')

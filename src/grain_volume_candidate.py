"""M196 labelled subsets of M124 mineral packets, never additional mass."""
from fractions import Fraction
from math import gcd
from src.weathering_candidate import step, ROLES, MATERIALS, GEOMETRY
from src.natural import bounded, need


def _pair(q, total):
    need(type(q) is tuple and len(q) == 2 and sum(bounded(x) for x in q) == total,
         'fine/coarse partition')
    return q


def _ratio(n, d, reduced):
    if reduced:
        k = gcd(n,d)
        return n//k, d//k
    f = Fraction(n,d)
    return f.numerator, f.denominator


def volumes(rows, tags, geometry, reduced):
    result = {}
    for r in GEOMETRY:
        a, rho, ppm = geometry[r]
        solids = 10**6-ppm
        dry = sum(rows[r,m]*sum(v) for m,v in MATERIALS.items())
        # 1 ng = 1e-12 kg. Density in kg/m³. 1 m³ = 1e9 mm³.
        def volume(m):
            return _ratio(m, 1000*rho, reduced)
        result[r] = dict(dry_ng=dry, solid_mm3=volume(dry),
                         pore_mm3=_ratio(dry*ppm, 1000*rho*solids, reduced),
                         bulk_mm3=_ratio(dry*1000, rho*solids, reduced),
                         height_nm=_ratio(dry*10**9, a*rho*solids, reduced),
                         mineral_solid_mm3=tuple(volume(n*sum(MATERIALS['mineral'])) for n in tags[r]))
    return result


def labelled(stocks, geometry, events, start, end, tags, transfers, *, reduced=False):
    receipt = step(stocks, geometry, events, start, end)
    need(type(tags) is dict and set(tags) == set(ROLES), 'tag roles')
    before = {r:_pair(tags[r], stocks[r,'mineral']) for r in ROLES}
    mineral = [row for row in receipt['events'] if row[2] == 'mineral']
    need(type(transfers) is dict and set(transfers) == {row[0] for row in mineral}, 'mineral IDs')
    sent = {r:[0,0] for r in ROLES}
    received = {r:[0,0] for r in ROLES}
    for key, _, _, total, a, b in mineral:
        for i, n in enumerate(_pair(transfers[key], total)):
            sent[a][i] += n
            received[b][i] += n
            need(sent[a][i] <= before[a][i], 'finite bin donor')
    rows = {(r,m):n for r,m,n in receipt['after_packets']}
    after = {r:_pair(tuple(before[r][i]-sent[r][i]+received[r][i] for i in (0,1)),
                     rows[r,'mineral']) for r in ROLES}
    for i in (0,1):
        need(sum(after[r][i]-before[r][i] for r in ROLES)==0, 'bin ledger')
    return dict(native=receipt, bins_um=('below_63','at_least_63'), tags=after,
                volume_before=volumes(stocks, before, geometry, reduced),
                volume_after=volumes(rows, after, geometry, reduced),
                scope='SYNTHETIC_PACKET_SUBSETS_NOT_TERRAIN')

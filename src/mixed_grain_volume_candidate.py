"""M204: fixed material densities, additive solid volume, declared pores only."""
from fractions import Fraction as F
from math import lcm
from src.natural import need
from src.grain_volume_candidate import labelled
from src.weathering_candidate import ROLES, MATERIALS, GEOMETRY


def bulk_pore(solid, porosity):
    """Exact additive volume; inputs share a volume unit, porosity dimensionless."""
    if type(solid) is not F or type(porosity) is not F or solid < 0 or not 0 <= porosity < 1:
        raise ValueError("volume/porosity")
    bulk = solid/(1-porosity)
    return bulk, bulk-solid

def mixed(*args, densities, indexed=False):
    need(type(densities) is tuple and len(densities) == 5 and
         all(type(d) is int and 0 < d <= 1000000 for d in densities), 'density registry')
    need(type(indexed) is bool, 'indexed mode')
    r = labelled(*args)
    denominator = lcm(*densities) if indexed else None
    weights = tuple(denominator//d for d in densities) if indexed else None
    def solid(masses):
        if indexed:
            return F(sum(m*w for m,w in zip(masses,weights)),1000*denominator)
        return sum((F(m,1000*d) for m,d in zip(masses,densities)), F(0))
    def pair(x):
        return (x.numerator,x.denominator)
    def endpoint(phase, tags):
        stocks = {(a,m):n for a,m,n in r['native'][phase+'_packets']}
        result = {}
        for role in ROLES:
            masses = tuple(60*n for n in tags[role])+tuple(stocks[role,m]*sum(MATERIALS[m]) for m in ('carbon','nitrogen','phosphorus'))
            v = solid(masses)
            row = dict(dry_ng=sum(masses),solid_mm3=pair(v))
            if role in GEOMETRY:
                area,_,ppm = args[1][role]
                bulk, pores = bulk_pore(F(v), F(ppm,1000000))
                row.update(bulk_mm3=pair(bulk),pore_mm3=pair(pores),height_nm=pair(bulk*1000000/area))
            else:
                row.update(bulk_mm3=None,pore_mm3=None,height_nm=None)
            result[role] = row
        return result
    before,after = endpoint('before',args[5]),endpoint('after',r['tags'])
    total = lambda rows: sum(F(*row['solid_mm3']) for row in rows.values())
    need(total(before)==total(after),'solid volume closure')
    return dict(native=r,before=before,after=after,densities=densities,
                solid_total_mm3=pair(total(after)),scope='DECLARED_ADDITIVE_DRY_SOLID_VOLUME_ONLY')

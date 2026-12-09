"""Offline non-water M2 seasonal accounting, not a crop or population solver."""
from dataclasses import dataclass, replace
from src.land_cover_candidate import World, convert, totals, integer


@dataclass(frozen=True)
class Parameters:
    yield_g_m2: int = 250
    demand_g_person: int = 100000
    work_per_adult: int = 2000

    def __post_init__(self):
        for v in (self.yield_g_m2, self.demand_g_person, self.work_per_adult):
            if not integer(v):
                raise ValueError('positive parameter required')


@dataclass(frozen=True)
class Village:
    id: str
    population: int
    adults: int
    land: World
    grain_g: int
    season: int = 0

    def __post_init__(self):
        if type(self.id) is not str or not self.id:
            raise ValueError('village id')
        for v in (self.population, self.adults, self.grain_g, self.season):
            integer(v)
        if self.adults > self.population or type(self.land) is not World or self.land.work_left:
            raise ValueError('adult count or unexpired prior work')


def advance(v, ceiling_g, p=Parameters(), *, reserved_work=0):
    """Harvest prior cropland; consume; plan next season with leftover labor."""
    integer(ceiling_g)
    if type(v) is not Village or type(p) is not Parameters:
        raise ValueError('invalid input')
    before = totals(v.land)
    work = v.adults * p.work_per_adult
    integer(reserved_work)
    if reserved_work > work:
        raise ValueError('reserved work exceeds supply')
    harvested_area = min(before['crop_m2'], work-reserved_work, ceiling_g // p.yield_g_m2)
    harvest = harvested_area * p.yield_g_m2
    demand = v.population * p.demand_g_person
    served = min(demand, v.grain_g + harvest)
    shortage = demand-served
    stock = v.grain_g + harvest - served
    # One season demand + one season reserve; nominal capacity, not a forecast.
    target = max(0, 2*demand - stock)
    target_area = (target + p.yield_g_m2 - 1)//p.yield_g_m2
    requested = max(0, target_area - before['crop_m2'])
    land = replace(v.land, work_left=work-reserved_work-harvested_area)
    remaining = min(requested, before['forest_m2'], land.work_left//2)
    receipts = []
    for c in land.cells:
        a = min(remaining, c.forest_m2)
        if a:
            land, receipt = convert(land, c.id, 'clear', a)
            receipts.append(receipt)
            remaining -= a
        if not remaining:
            break
    after = totals(land)
    clearing = after['crop_m2']-before['crop_m2']
    expired = land.work_left
    out = replace(v, land=replace(land, work_left=0), grain_g=stock, season=v.season+1)
    r = dict(village=v.id, season=out.season, population=v.population, adults=v.adults,
             grain_before_g=v.grain_g, external_harvest_ceiling_g=ceiling_g,
             external_harvest_g=harvest, grain_consumed_g=served, demand_g=demand,
             shortage_g=shortage, grain_after_g=stock, work_supply=work,
             harvest_work=harvested_area, clearing_work=2*clearing, expired_work=expired,
             crop_before_m2=before['crop_m2'], harvested_m2=harvested_area,
             target_crop_m2=target_area, requested_clear_m2=requested,
             cleared_m2=clearing, crop_next_m2=after['crop_m2'],
             area_residual_m2=after['area_m2']-before['area_m2'],
             forest_dry_residual_g=after['dry_total_g']-before['dry_total_g'],
             grain_residual_g=stock-v.grain_g-harvest+served,
             work_residual=work-reserved_work-harvested_area-2*clearing-expired,
             demand_residual_g=demand-served-shortage,
             forest_m2=after['forest_m2'], standing_g=after['standing_g'],
             wood_g=after['wood_g'], slash_g=after['slash_g'], land_receipts=receipts)
    if reserved_work:
        r['reserved_work'] = reserved_work
    if any(r[k] for k in ('area_residual_m2','forest_dry_residual_g','grain_residual_g','work_residual','demand_residual_g')):
        raise ArithmeticError('season ledger')
    if remaining or clearing>requested or harvest>ceiling_g or harvested_area>before['crop_m2']:
        raise ArithmeticError('season constraints')
    return out, r


def advance_pair(villages, ceilings, p=Parameters(), *, reserved_work=None):
    """Pure, all-or-nothing candidate; village IDs and seasons must match."""
    if type(villages) is not tuple or len(villages)!=2 or any(type(v) is not Village for v in villages):
        raise ValueError('two villages required')
    ids = tuple(v.id for v in villages)
    if ids != tuple(sorted(set(ids))) or villages[0].season != villages[1].season:
        raise ValueError('sorted unique villages at same season required')
    if {c.id for c in villages[0].land.cells} & {c.id for c in villages[1].land.cells}:
        raise ValueError('overlapping cell IDs')
    if type(ceilings) is not dict or set(ceilings)!=set(ids):
        raise ValueError('ceiling registry mismatch')
    for n in ceilings.values(): integer(n)
    if reserved_work is None:
        reserved_work = dict.fromkeys(ids, 0)
    if type(reserved_work) is not dict or set(reserved_work) != set(ids):
        raise ValueError('reserved work registry')
    rows = tuple(advance(v, ceilings[v.id], p, reserved_work=reserved_work[v.id]) for v in villages)
    return tuple(x[0] for x in rows), tuple(x[1] for x in rows)

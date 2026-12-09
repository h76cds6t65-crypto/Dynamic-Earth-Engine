"""Offline ECO09 cohort establishment; externally supplied dry mass, not a biosphere."""
from dataclasses import dataclass, replace
from src.land_cover_candidate import World, convert, integer, totals


@dataclass(frozen=True)
class Parameters:
    rate_g_m2: int = 500
    target_g_m2: int = 1500
    min_periods: int = 3

    def __post_init__(self):
        if not all(integer(v) for v in (self.rate_g_m2, self.target_g_m2, self.min_periods)):
            raise ValueError('positive parameters required')


@dataclass(frozen=True)
class Cohort:
    cell_id: str
    created_version: int
    area_m2: int
    dry_g: int = 0
    established_periods: int = 0

    @property
    def key(self):
        return self.cell_id, self.created_version

    def __post_init__(self):
        if type(self.cell_id) is not str or not self.cell_id:
            raise ValueError('cell id')
        for v in (self.created_version, self.area_m2, self.dry_g, self.established_periods):
            integer(v)
        if not self.area_m2 or bool(self.dry_g) != bool(self.established_periods):
            raise ValueError('invalid cohort stock/age/area')


@dataclass(frozen=True)
class Recovery:
    land: World
    cohorts: tuple
    period: int = 0

    def __post_init__(self):
        integer(self.period)
        if type(self.land) is not World or type(self.cohorts) is not tuple or any(type(c) is not Cohort for c in self.cohorts):
            raise ValueError('state types')
        keys = tuple(c.key for c in self.cohorts)
        if keys != tuple(sorted(set(keys))):
            raise ValueError('unique sorted cohort keys')
        areas = {c.id: 0 for c in self.land.cells}
        for c in self.cohorts:
            if c.cell_id not in areas or c.created_version > self.land.version or c.established_periods > self.period:
                raise ValueError('cohort lineage')
            areas[c.cell_id] += c.area_m2
        if any(areas[c.id] != c.fallow_m2 for c in self.land.cells):
            raise ValueError('cohort area mismatch')


def initialize(land):
    """Explicit zero-stock synthetic initial fallow; not an inference from unknown land."""
    if type(land) is not World:
        raise ValueError('land type')
    return Recovery(land, tuple(Cohort(c.id, land.version, c.fallow_m2) for c in land.cells if c.fallow_m2))


def dry_total(state):
    return totals(state.land)['dry_total_g'] + sum(c.dry_g for c in state.cohorts)


def land_change(state, cell_id, operation, area_m2):
    land, receipt = convert(state.land, cell_id, operation, area_m2)
    cohorts = state.cohorts
    if operation == 'abandon':
        cohorts = tuple(sorted(cohorts + (Cohort(cell_id, land.version, area_m2),), key=lambda c:c.key))
    out = replace(state, land=land, cohorts=cohorts)
    if dry_total(out) != dry_total(state):
        raise ArithmeticError('land change dry ledger')
    return out, receipt


def advance(state, budgets_g, seed_access, p=Parameters()):
    if type(state) is not Recovery or type(p) is not Parameters:
        raise ValueError('state or parameter type')
    ids = {c.id for c in state.land.cells}
    if type(budgets_g) is not dict or set(budgets_g) != ids or type(seed_access) is not frozenset or not seed_access <= ids:
        raise ValueError('source/seed registry')
    for b in budgets_g.values(): integer(b)
    remaining = budgets_g.copy()
    graduated = {}
    next_cohorts = []
    rows = []
    for c in state.cohorts:
        cap = max(0, p.target_g_m2*c.area_m2-c.dry_g)
        growth = min(cap, p.rate_g_m2*c.area_m2, remaining[c.cell_id]) if c.dry_g or c.cell_id in seed_access else 0
        remaining[c.cell_id] -= growth
        stock = c.dry_g+growth
        age = c.established_periods+bool(stock)
        ready = age>=p.min_periods and stock>=p.target_g_m2*c.area_m2
        if ready:
            a,g = graduated.get(c.cell_id,(0,0))
            graduated[c.cell_id] = a+c.area_m2,g+stock
        else:
            next_cohorts.append(replace(c,dry_g=stock,established_periods=age))
        rows.append(dict(cell_id=c.cell_id,created_version=c.created_version,area_m2=c.area_m2,growth_g=growth,stock_g=stock,established_periods=age,graduated=ready))
    cells = tuple(replace(c,forest_m2=c.forest_m2+graduated[c.id][0],fallow_m2=c.fallow_m2-graduated[c.id][0],standing_g=c.standing_g+graduated[c.id][1]) if c.id in graduated else c for c in state.land.cells)
    land = replace(state.land,cells=cells,version=state.land.version+1)
    out = Recovery(land,tuple(next_cohorts),state.period+1)
    realized = {k:budgets_g[k]-remaining[k] for k in sorted(ids)}
    receipt = dict(period=out.period,version_before=state.land.version,version_after=land.version,external_budget_g=dict(sorted(budgets_g.items())),external_realized_g=realized,unused_budget_g=dict(sorted(remaining.items())),seed_access=sorted(seed_access),cohorts=rows,graduated={k:list(v) for k,v in sorted(graduated.items())},area_residual_m2=totals(land)['area_m2']-totals(state.land)['area_m2'],dry_residual_g=dry_total(out)-dry_total(state)-sum(realized.values()),work_residual=land.work_left-state.land.work_left)
    if any(receipt[k] for k in ('area_residual_m2','dry_residual_g','work_residual')):
        raise ArithmeticError('recovery ledger')
    return out,receipt

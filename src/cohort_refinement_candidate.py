"""Offline synthetic ECO09 subdivision; structural records are not authenticated."""
from collections import defaultdict
from dataclasses import dataclass, replace
from src.ecological_recovery_candidate import Cohort, Recovery, dry_total
from src.land_refinement_candidate import Lineage, allocate, split as land_split, merge as land_merge
from src.land_cover_candidate import totals


def age_inventory(cohorts):
    """Exact area and dry grams by cohort creation version and age, not cell."""
    groups = defaultdict(lambda: [0, 0])
    for c in cohorts:
        k = (c.created_version, c.established_periods)
        groups[k][0] += c.area_m2
        groups[k][1] += c.dry_g
    return {k: tuple(v) for k, v in sorted(groups.items())}


def fragments(cohorts, land):
    remaining = tuple(c.fallow_m2 for c in land.children)
    result = []
    for c in cohorts:
        areas = allocate(c.area_m2, remaining)
        remaining = tuple(r-a for r, a in zip(remaining, areas))
        positive = tuple(int(a > 0) for a in areas)
        if c.dry_g:
            if c.dry_g < sum(positive):
                raise ValueError('insufficient integer biomass for age-preserving split')
            rest = allocate(c.dry_g-sum(positive), areas)
            grams = tuple(x+y for x, y in zip(positive, rest))
        else:
            grams = (0,)*4
        result.extend(replace(c, cell_id=child.id, area_m2=a, dry_g=g)
                      for child, a, g in zip(land.children, areas, grams) if a)
    if any(remaining):
        raise ArithmeticError('unallocated fallow')
    return tuple(sorted(result, key=lambda c:c.key))


@dataclass(frozen=True)
class CohortLineage:
    land: Lineage
    parent_cohorts: tuple
    child_cohorts: tuple
    def __post_init__(self):
        if type(self.land) is not Lineage or type(self.parent_cohorts) is not tuple or type(self.child_cohorts) is not tuple:
            raise ValueError('lineage shape')
        if any(type(c) is not Cohort or c.cell_id != self.land.parent.id for c in self.parent_cohorts):
            raise ValueError('parent cohort identity')
        keys = tuple(c.key for c in self.parent_cohorts)
        if keys != tuple(sorted(set(keys))) or sum(c.area_m2 for c in self.parent_cohorts) != self.land.parent.fallow_m2:
            raise ValueError('parent cohort registry')
        if self.child_cohorts != fragments(self.parent_cohorts, self.land):
            raise ValueError('invalid cohort lineage')


def checked(before, after):
    if (totals(before.land) != totals(after.land) or dry_total(before) != dry_total(after)
        or before.land.work_left != after.land.work_left or before.period != after.period
        or age_inventory(before.cohorts) != age_inventory(after.cohorts)):
        raise ArithmeticError('cohort refinement ledger')
    return after


def split(state, parent_id):
    if type(state) is not Recovery:
        raise ValueError('recovery state')
    land, record = land_split(state.land, parent_id)
    parent = tuple(c for c in state.cohorts if c.cell_id == parent_id)
    child = fragments(parent, record)
    out = Recovery(land, tuple(sorted(tuple(c for c in state.cohorts if c.cell_id != parent_id)+child,
                                      key=lambda c:c.key)), state.period)
    return checked(state, out), CohortLineage(record, parent, child)


def merge(state, record, *, acknowledge_loss=False):
    if type(state) is not Recovery or type(record) is not CohortLineage or type(acknowledge_loss) is not bool:
        raise ValueError('merge input')
    ids = {c.id for c in record.land.children}
    current = tuple(c for c in state.cohorts if c.cell_id in ids)
    modified = current != record.child_cohorts
    if modified and not acknowledge_loss:
        raise ValueError('cohort spatial detail loss requires acknowledgement')
    grouped = {}
    for c in current:
        old = grouped.get(c.created_version)
        if old is not None and old.established_periods != c.established_periods:
            raise ValueError('different age fragments cannot be merged losslessly')
        grouped[c.created_version] = replace(c, cell_id=record.land.parent.id,
            area_m2=c.area_m2+(old.area_m2 if old else 0), dry_g=c.dry_g+(old.dry_g if old else 0))
    land, receipt = land_merge(state.land, record.land, acknowledge_loss=acknowledge_loss)
    out = Recovery(land, tuple(sorted(tuple(c for c in state.cohorts if c.cell_id not in ids)+tuple(grouped.values()),
                                      key=lambda c:c.key)), state.period)
    return checked(state, out), dict(receipt, cohort_modified=modified, child_cohorts=current)

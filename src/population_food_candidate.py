"""Offline prescribed P0 population and equal-ration accounting; no authority."""
from dataclasses import dataclass, replace
from src.land_cover_candidate import integer
from src.seasonal_food_candidate import Village, Parameters, advance_pair


@dataclass(frozen=True)
class Event:
    kind: str
    source: str
    count: int
    cohort: str = 'dependent'
    destination: str = ''

    def __post_init__(self):
        if not integer(self.count) or type(self.source) is not str or not self.source:
            raise ValueError('event count/source')
        if self.kind not in ('birth', 'death', 'mature', 'migrate') or self.cohort not in ('adult', 'dependent'):
            raise ValueError('event kind/cohort')
        if type(self.destination) is not str or (self.kind == 'migrate') != bool(self.destination):
            raise ValueError('destination')
        if self.kind in ('birth', 'mature') and self.cohort != 'dependent':
            raise ValueError('dependent only')


def allocate(adults, dependents, served):
    """Constant group count, no per-person objects; explicit adult-first remainder."""
    for x in (adults, dependents, served): integer(x)
    n = adults + dependents
    if not n:
        if served: raise ValueError('food without people')
        return (0, 0)
    base, rem = divmod(served, n)
    extra = min(adults, rem)
    return adults*base + extra, dependents*base + rem-extra


def apply_events(villages, events):
    if type(villages) is not tuple or len(villages) != 2 or any(type(v) is not Village for v in villages):
        raise ValueError('two villages')
    ids = tuple(v.id for v in villages)
    if ids != tuple(sorted(set(ids))) or type(events) is not tuple or len(events) > 128:
        raise ValueError('registry/event budget')
    rows = {v.id: v for v in villages}
    counts = {k: dict(birth=0, death=0, adult_death=0, mature=0, inbound=0, outbound=0, adult_in=0, adult_out=0) for k in ids}
    for e in events:
        if type(e) is not Event or e.source not in rows:
            raise ValueError('event source')
        v = rows[e.source]; c = counts[e.source]; q = e.count; adult = int(e.cohort == 'adult')
        if e.kind != 'birth' and q > (v.adults if adult else v.population-v.adults):
            raise ValueError('cohort overdraw')
        if e.kind == 'birth':
            rows[v.id] = replace(v, population=v.population+q); c['birth'] += q
        elif e.kind == 'mature':
            rows[v.id] = replace(v, adults=v.adults+q); c['mature'] += q
        else:
            rows[v.id] = replace(v, population=v.population-q, adults=v.adults-adult*q)
            if e.kind == 'death':
                c['death'] += q; c['adult_death'] += adult*q
            else:
                if e.destination not in rows or e.destination == v.id:
                    raise ValueError('migration destination')
                d = rows[e.destination]; dc = counts[d.id]
                rows[d.id] = replace(d, population=d.population+q, adults=d.adults+adult*q)
                c['outbound'] += q; c['adult_out'] += adult*q
                dc['inbound'] += q; dc['adult_in'] += adult*q
    return tuple(rows[k] for k in ids), counts


def account_population(villages, final, counts, food, p):
    receipts = []
    for old, new, r in zip(villages, final, food):
        c = counts[old.id]; a = new.adults; d = new.population-a
        ag, dg = allocate(a, d, r['grain_consumed_g'])
        pop_res = new.population-old.population-c['birth']+c['death']-c['inbound']+c['outbound']
        adult_res = a-old.adults-c['mature']+c['adult_death']-c['adult_in']+c['adult_out']
        alloc_res = ag+dg-r['grain_consumed_g']
        if pop_res or adult_res or alloc_res or ag>a*p.demand_g_person or dg>d*p.demand_g_person:
            raise ArithmeticError('population/allocation ledger')
        receipts.append(dict(r, events=c, adult_grain_g=ag, dependent_grain_g=dg,
                             adult_shortage_g=a*p.demand_g_person-ag, dependent_shortage_g=d*p.demand_g_person-dg,
                             population_residual=pop_res, adult_residual=adult_res, allocation_residual_g=alloc_res))
    if any(sum(c[x]-c[y] for c in counts.values()) for x,y in [('inbound','outbound'),('adult_in','adult_out')]):
        raise ArithmeticError('migration ledger')
    return tuple(receipts)


def season(villages, events, ceilings, p=Parameters()):
    moved, counts = apply_events(villages, events)
    final, food = advance_pair(moved, ceilings, p)
    return final, account_population(villages, final, counts, food, p)

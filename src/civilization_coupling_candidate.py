"""Offline seasonal coupling. Village grain is the only stored on-site stock."""
from dataclasses import dataclass, replace
from src.seasonal_food_candidate import Village, Parameters, advance_pair
from src.population_food_candidate import apply_events, account_population
from src.trade_candidate import State as Trade, genesis as trade_genesis, dispatch, advance, total


@dataclass(frozen=True)
class Request:
    id: str
    source: str
    dest: str
    grams: int


@dataclass(frozen=True)
class State:
    villages: tuple
    routes: tuple
    shipments: tuple = ()


def genesis(villages, routes):
    moved, _ = apply_events(villages, ())
    if any(v.season != 0 for v in moved):
        raise ValueError('genesis requires season zero')
    if len({c.id for v in moved for c in v.land.cells}) != sum(len(v.land.cells) for v in moved):
        raise ValueError('overlapping cell IDs')
    trade_genesis({v.id:v.grain_g for v in moved}, {v.id:0 for v in moved}, routes)
    return State(moved, routes)


def step(s, events, requests, ceilings, p=Parameters()):
    if type(s) is not State or type(p) is not Parameters or type(requests) is not tuple or len(requests)>128:
        raise ValueError('state/parameters/request budget')
    moved, counts = apply_events(s.villages, events)
    tick = moved[0].season
    if any(v.season != tick for v in moved):
        raise ValueError('season mismatch')
    budgets = tuple((v.id, v.adults*p.work_per_adult) for v in moved)
    t = Trade(tick, tuple((v.id,v.grain_g) for v in moved), budgets, s.routes, s.shipments)
    initial_total = total(t)
    for req in requests:
        if type(req) is not Request:
            raise ValueError('request')
        t, _ = dispatch(t, req.id, req.source, req.dest, req.grams)
    spent = {v.id:sum(q.work for q in t.shipments if q.sent == tick and q.source == v.id) for v in moved}
    stocks = dict(t.stocks)
    post_dispatch = tuple(replace(v,grain_g=stocks[v.id]) for v in moved)
    final, food = advance_pair(post_dispatch, ceilings, p, reserved_work=spent)
    pop = account_population(s.villages, final, counts, food, p)
    t = replace(t, stocks=tuple((v.id,v.grain_g) for v in final))
    t, arrivals = advance(t)
    out = State(tuple(replace(v,grain_g=dict(t.stocks)[v.id]) for v in final), s.routes, t.shipments)
    rows = tuple(dict(r, transport_work=spent[v.id], opening_grain_g=old.grain_g,
                      dispatched_g=sum(q.grams for q in t.shipments if q.sent==tick and q.source==v.id),
                      arrived_g=sum(q.grams for q in arrivals if q.dest==v.id),
                      closing_grain_g=v.grain_g) for old,v,r in zip(s.villages,out.villages,pop))
    for r in rows:
        if r['opening_grain_g']-r['dispatched_g']+r['external_harvest_g']-r['grain_consumed_g']+r['arrived_g'] != r['closing_grain_g']:
            raise ArithmeticError('village grain ledger')
        if r['work_supply'] != sum(r[k] for k in ('transport_work','harvest_work','clearing_work','expired_work')):
            raise ArithmeticError('shared work ledger')
    harvest = sum(r['external_harvest_g'] for r in rows)
    consumed = sum(r['grain_consumed_g'] for r in rows)
    residual = total(t)-initial_total-harvest+consumed
    if residual:
        raise ArithmeticError('global grain ledger')
    return out, dict(season=t.tick, villages=rows, opening_total_g=initial_total,
                     closing_total_g=total(t), in_transit_g=sum(q.grams for q in t.shipments if q.due>t.tick),
                     grain_residual_g=residual, external_harvest_g=harvest, consumed_g=consumed)

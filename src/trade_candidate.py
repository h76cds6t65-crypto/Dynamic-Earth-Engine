"""Bounded offline grain transport; no runtime authority or calendar mapping."""
from dataclasses import dataclass, replace


def nat(x):
    if type(x) is not int or x < 0:
        raise ValueError('nonnegative integer required')
    return x


@dataclass(frozen=True)
class Route:
    source: str
    dest: str
    capacity_g: int
    delay: int

    def __post_init__(self):
        if self.source == self.dest or not nat(self.capacity_g) or not nat(self.delay):
            raise ValueError('route')


@dataclass(frozen=True)
class Shipment:
    id: str
    source: str
    dest: str
    grams: int
    sent: int
    due: int
    work: int


@dataclass(frozen=True)
class State:
    tick: int
    stocks: tuple
    budgets: tuple
    routes: tuple
    shipments: tuple = ()


def genesis(stocks, budgets, routes):
    if type(stocks) is not dict or type(budgets) is not dict or not stocks or set(stocks) != set(budgets):
        raise ValueError('registry')
    for k in stocks:
        if type(k) is not str or not k:
            raise ValueError('village')
        nat(stocks[k]); nat(budgets[k])
    if type(routes) is not tuple or any(type(r) is not Route for r in routes):
        raise ValueError('routes')
    keys = [(r.source, r.dest) for r in routes]
    if len(set(keys)) != len(keys) or any(a not in stocks or b not in stocks for a,b in keys):
        raise ValueError('route registry')
    return State(0, tuple(sorted(stocks.items())), tuple(sorted(budgets.items())), routes)


def total(s):
    return sum(g for _,g in s.stocks) + sum(q.grams for q in s.shipments if q.due > s.tick)


def dispatch(s, id, source, dest, grams):
    if type(id) is not str or not id or not nat(grams):
        raise ValueError('shipment')
    for q in s.shipments:
        if q.id == id:
            if (q.source,q.dest,q.grams) != (source,dest,grams):
                raise ValueError('ID conflict')
            return s,q
    if len(s.shipments) >= 128:
        raise ValueError('history budget')
    r = next((r for r in s.routes if (r.source,r.dest)==(source,dest)), None)
    stocks = dict(s.stocks)
    if r is None or grams > stocks[source]:
        raise ValueError('route/stock')
    today = tuple(q for q in s.shipments if q.sent == s.tick and q.source == source)
    work = (grams+999)//1000
    if grams + sum(q.grams for q in today if q.dest == dest) > r.capacity_g:
        raise ValueError('capacity')
    if work + sum(q.work for q in today) > dict(s.budgets)[source]:
        raise ValueError('work')
    q = Shipment(id,source,dest,grams,s.tick,s.tick+r.delay,work)
    stocks[source] -= grams
    out = replace(s,stocks=tuple(sorted(stocks.items())),shipments=s.shipments+(q,))
    if total(out) != total(s):
        raise ArithmeticError('dispatch ledger')
    return out,q


def advance(s):
    tick = s.tick+1
    stocks = dict(s.stocks)
    arrivals = tuple(q for q in s.shipments if q.due == tick)
    for q in arrivals:
        stocks[q.dest] += q.grams
    out = replace(s,tick=tick,stocks=tuple(sorted(stocks.items())))
    if total(out) != total(s):
        raise ArithmeticError('arrival ledger')
    return out,arrivals

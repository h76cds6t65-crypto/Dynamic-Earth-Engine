"""Camera-independent integer activity candidate; declared discrete law only."""
from dataclasses import dataclass
from src.m0 import MAX, Rejected

@dataclass(frozen=True)
class Control:
    tick: int
    kind: str
    region: int
    value: int
    target: int = -1

@dataclass(frozen=True)
class State:
    tick: int
    reserve: tuple
    surface: tuple
    rates: tuple


def require(ok):
    if not ok:
        raise Rejected('activity input')


def integer(x):
    return type(x) is int and 0 <= x <= MAX


def run(state, end, controls=(), views=(), *, indexed=False):
    require(type(state) is State and integer(state.tick) and integer(end) and end >= state.tick)
    require(type(indexed) is bool and type(controls) is tuple and type(views) is tuple)
    n = len(state.reserve)
    require(n > 0 and all(type(a) is tuple and len(a) == n and all(integer(x) for x in a) for a in (state.reserve, state.surface, state.rates)))
    require(sum(state.reserve) + sum(state.surface) <= MAX)
    due, observe = {}, {}
    for c in controls:
        require(type(c) is Control and integer(c.tick) and state.tick < c.tick <= end and integer(c.region) and c.region < n and integer(c.value))
        require((c.kind == 'rate' and type(c.target) is int and c.target == -1) or (c.kind == 'cross' and integer(c.target) and c.target < n and c.target != c.region))
        due.setdefault(c.tick, []).append(c)
    for v in views:
        require(type(v) is tuple and len(v) == 2 and integer(v[0]) and state.tick < v[0] <= end and integer(v[1]) and v[1] < n)
        observe.setdefault(v[0], []).append(v[1])
    reserve, surface, rates = map(list, (state.reserve, state.surface, state.rates))
    active = {i for i, r in enumerate(rates) if r} if indexed else None
    ledger, readings = [], []
    for t in range(state.tick + 1, end + 1):
        events = []
        for c in due.get(t, ()):
            i = c.region
            if c.kind == 'rate':
                events.append(('rate', i, rates[i], c.value))
                rates[i] = c.value
                if indexed:
                    if c.value: active.add(i)
                    else: active.discard(i)
            else:
                actual = min(surface[i], c.value)
                surface[i] -= actual
                surface[c.target] += actual
                events.append(('cross', i, c.target, c.value, actual))
        for i in (sorted(active) if indexed else range(n)):
            if rates[i]:
                actual = min(reserve[i], rates[i])
                reserve[i] -= actual
                surface[i] += actual
                events.append(('demand', i, rates[i], actual))
        ledger.append((t, tuple(events)))
        for i in observe.get(t, ()):
            readings.append((t, i, reserve[i], surface[i], rates[i]))
    return State(end, tuple(reserve), tuple(surface), tuple(rates)), tuple(ledger), tuple(readings)

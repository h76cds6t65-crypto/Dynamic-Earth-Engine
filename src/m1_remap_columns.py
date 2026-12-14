"""Lossless one-level T05 projection of frozen columns. No authority writes."""
from dataclasses import dataclass
from fractions import Fraction as F

from src import element_cycle_candidate as elements
from src import m1_coast_durable as coast
from src.e017_batch_remap import remap
from src.m0 import digest
from src.mixed_remap_candidate import State, Stock, partition, sum_stock

QUARTERS = (F(1, 4),) * 4


def require(ok, message):
    if not ok:
        raise ValueError(message)


@dataclass(frozen=True)
class Carbon:
    """HYD DIC in pmol of C atoms, separate from water and mineral ng."""
    pmol: int
    debt: F = F(0)

    @property
    def exact(self):
        return self.pmol + self.debt

    def __post_init__(self):
        require(type(self.pmol) is int and self.pmol >= 0 and type(self.debt) is F
                and abs(self.debt) < 1 and self.exact >= 0, 'carbon stock')


@dataclass(frozen=True)
class Column:
    state: State
    pore: Stock
    dissolved: Carbon
    # Top to bottom. Each entry keeps its compartment and porosity code.
    layers: tuple

    def __post_init__(self):
        require(type(self.state) is State and type(self.pore) is Stock and
                type(self.dissolved) is Carbon and type(self.layers) is tuple, 'column')
        require(self.state.water.exact or not self.dissolved.exact, 'dry carbon')
        below = False
        for kind, code, amount in self.layers:
            require(kind in ('active', 'substrate') and type(code) is int and
                    0 <= code < 3 and type(amount) is Stock, 'stratum')
            below |= kind == 'substrate'
            require(not below or kind == 'substrate', 'layer order')
        require(sum_stock([x[2] for x in self.layers]) == self.state.solid, 'layer ledger')


def elemental_input(owner, tick, amount):
    """Synthetic input to the original elemental transfer operator."""
    stocks = dict.fromkeys(elements.FIELDS, 0)
    stocks['air_c'] = amount
    initial = dict(world=owner, version=0, tick=0, stocks=stocks, seen=[])
    packet = dict(id='c1', world=owner, version=0, start=0, end=tick,
                  source='air_c', target='ocean_c', source_owner='CLM',
                  target_owner='HYD', element='C', unit='pmol_atom', amount=amount)
    out = elements.step(initial, [packet], 0, tick)
    require(out['residual_pmol_atom']['C'] == 0 and
            out['state']['stocks']['ocean_c'] == amount, 'element transfer')
    return Carbon(amount)


def from_snapshot(snapshot, factor):
    """Read only. The hash binds bed base, rain debt, target, sea mask and clock."""
    coast.verify(snapshot, factor)
    history = digest(snapshot)
    x = snapshot['coast']
    tick = snapshot['tick']
    require(tick > 0, 'element clock')
    area = F(1, factor**2)
    sea = set(x['sea'])
    out = []
    for i, c in enumerate(x['cells']):
        layers = tuple((k, p, Stock(m)) for k in ('active', 'substrate') for p, m in c[k])
        bed = sum_stock([v[2] for v in layers])
        # T01 uses increasing northing. Schema21 row discharge points south.
        s = State(c['id'], area, tick, history, Stock(c['water_ng']), Stock(c['susp_ng']),
                  bed, 1000*area*F(c['q'][0]), -1000*area*F(c['q'][1]))
        wet_sea = c['id'] in sea and s.water.exact > 0
        carbon = elemental_input(s.key, tick, 101+2*i) if wet_sea else Carbon(0)
        out.append(Column(s, Stock(c['pore_ng']), carbon, layers))
    return tuple(out)


def quarters(parent, states):
    """Rotate integer remainders across layers to match T05 aggregate allocation."""
    require(len(states) == 4, 'child count')
    parts = [[] for _ in states]
    offset = 0
    for kind, code, mass in parent.layers:
        row = partition(mass, QUARTERS)
        for i, group in enumerate(parts):
            group.append((kind, code, row[(i-offset) % 4]))
        offset = (offset + mass.ng) % 4
    pore = partition(parent.pore, QUARTERS)
    q, r = divmod(parent.dissolved.pmol, 4)
    share = parent.dissolved.exact/4
    for i, state in enumerate(states):
        pmol = q + int(i < r)
        yield Column(state, pore[i], Carbon(pmol, share-pmol), tuple(parts[i]))


def refine(rows, cols, side, parents, mask):
    parents = tuple(parents)
    require(all(type(c) is Column and '/' not in c.state.key for c in parents)
            and len({c.state.history for c in parents}) == 1, 'parent history')
    projected, receipts = remap(rows, cols, side, [c.state for c in parents], mask,
                                indexed=True)
    by_key = {c.state.key: c for c in parents}
    groups = {}
    for s in projected:
        groups.setdefault(s.key.partition('/')[0], []).append(s)
    out = []
    for owner, group in groups.items():
        c = by_key[owner]
        if len(group) == 1:
            require(group[0] == c.state, 'unchanged owner')
            out.append(c)
        else:
            out.extend(quarters(c, group))
    return tuple(out), receipts


def restore(rows, cols, side, parents, mask, children):
    """Inverse for a no-edit interval only. Refuse even balanced substitutions."""
    parents, children = tuple(parents), tuple(children)
    expected, _ = refine(rows, cols, side, parents, mask)
    keyed = {c.state.key: c for c in children}
    require(len(keyed) == len(children) == len(expected) and
            all(keyed.get(c.state.key) == c for c in expected), 'unexpected allocation')
    states, receipts = remap(rows, cols, side, [c.state for c in children], set(),
                             indexed=True)
    groups = {}
    for c in expected:
        groups.setdefault(c.state.key.partition('/')[0], []).append(keyed[c.state.key])
    out = []
    for s in states:
        group = groups[s.key]
        pore = sum_stock([c.pore for c in group])
        carbon = Carbon(sum(c.dissolved.pmol for c in group),
                        sum((c.dissolved.debt for c in group), F(0)))
        layers = tuple((kind, code, sum_stock([c.layers[i][2] for c in group]))
                       for i, (kind, code, _) in enumerate(group[0].layers))
        out.append(Column(s, pore, carbon, layers))
    require({c.state.key: c for c in out} == {c.state.key: c for c in parents}, 'inverse')
    return tuple(out), receipts

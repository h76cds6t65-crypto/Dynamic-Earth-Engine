"""E018 passive DIC carried on the exact E018 water receipts, in pmol C."""
from dataclasses import dataclass
from fractions import Fraction as F

from src.e018_subcycle import subcycle, extensive, hydro
from src.mixed_exchange_candidate import rates
from src.m1_remap_columns import require


@dataclass(frozen=True)
class Interval:
    start_ns: int
    end_ns: int
    before: tuple
    after: tuple
    # (face index, left, right, signed pmol atoms)
    payments: tuple


@dataclass(frozen=True)
class Trace:
    final: tuple
    log: tuple
    carbon: tuple
    intervals: tuple


def opening(mesh, columns):
    """Convert a flat T05 projection to the T03 frame without losing stock."""
    columns = tuple(columns)
    require(tuple(c.state.key for c in columns) == mesh.keys and
            len({(c.state.tick, c.state.history) for c in columns}) == 1, 'layout or era')
    u, s, carbon = [], [], []
    for c, area in zip(columns, mesh.areas):
        x = c.state
        require(x.area == F(area), 'cell area')
        a = x.area * 1000
        values = (x.water.exact/(10**12*a), x.px/a, x.py/a)
        row = tuple(map(float, values))
        require(tuple(map(F, row)) == values, 'inexact hydro conversion')
        u.append(row)
        s.append(x.suspended.exact/10**12)
        carbon.append(c.dissolved.exact)
    return tuple(u), tuple(s), tuple(carbon), columns[0].state.tick


def schedule(start, dt, steps, ratio):
    require(type(start) is int and start >= 0 and type(dt) is F and dt > 0
            and (dt*10**9).denominator == 1 and type(steps) is int and steps > 0
            and type(ratio) is int and ratio > 0 and steps % ratio == 0, 'clock')
    return int(dt*10**9)


def check_stock(c, x):
    require(len(c) == len(x) and all(type(q) is F and q >= 0 and (a[0] or not q)
                                    for q, a in zip(c, x)), 'carbon or dry carrier')


def move(c, before, after, receipts, start, ns):
    delta = [F(0)]*len(c)
    rows = []
    for face, (i, j, v) in enumerate(receipts):
        w = v[0]
        mass = F(0)
        if w:
            require(j is not None, 'wall')
            donor = i if w > 0 else j
            require(before[donor][0] > 0, 'dry donor')
            mass = w*c[donor]/before[donor][0]
            delta[i] -= mass
            delta[j] += mass
        rows.append((face, i, j, mass))
    new = tuple(a+b for a, b in zip(c, delta))
    check_stock(new, after)
    return Interval(start, start+ns, c, new, tuple(rows))


def run(mesh, initial, dt, steps, ratio=2, *, shared=True):
    u, s, c, start = initial
    ns = schedule(start, dt, steps, ratio)
    check_stock(c, extensive(mesh, u, s))
    final, log = subcycle(mesh, u, s, dt, steps, ratio=ratio)
    if not shared:
        # Slow comparator. The second hydrodynamic solve carries pmol C.
        last, other = subcycle(mesh, u, c, dt, steps, ratio=ratio)
        rows = []
        for k, (a, b, rec, _, _) in enumerate(other):
            payments = tuple((idx, i, j, v[3]) for idx, (i, j, v) in enumerate(rec))
            rows.append(Interval(start+k*ns, start+(k+1)*ns, tuple(x[3] for x in a),
                                 tuple(x[3] for x in b), payments))
        return Trace(final, log, tuple(x[3] for x in last), tuple(rows))
    ledger = []
    for k, (a, b, rec, _, _) in enumerate(log):
        event = move(c, a, b, rec, start+k*ns, ns)
        ledger.append(event)
        c = event.after
    return Trace(final, log, c, tuple(ledger))


def audit(mesh, initial, dt, steps, ratio, trace):
    """Independently rebuild signed registers and the coarse publication clock."""
    u, sediment, c, tick = initial
    ns = schedule(tick, dt, steps, ratio)
    require(len(trace.log) == len(trace.intervals) == steps, 'missing interval')
    x = extensive(mesh, u, sediment)
    check_stock(c, x)
    published = hydro(mesh, x)
    fine = tuple('/t' in key for key in mesh.keys)
    mixed = moving = 0
    peak = 0.
    for k, (event, entry) in enumerate(zip(trace.intervals, trace.log)):
        a, b, receipts, p, cfl = entry
        require(type(event.start_ns) is int and type(event.end_ns) is int and
                (event.start_ns, event.end_ns) == (tick, tick+ns) and
                event.before == c and a == x, 'interval continuity')
        rate, flux = rates(mesh, published, 9.81)
        require(len(receipts) == len(event.payments) == len(flux) == len(mesh.faces),
                'face count')
        require(0 <= cfl == float(dt)*rate <= .4, 'CFL')
        peak = max(peak, cfl)
        changes = [[F(0)]*5 for _ in x]
        outgoing = [F(0)]*len(x)
        wall = [F(0)]*5
        for face, ((i, j, length, values), (l, r, v), payment) in enumerate(
                zip(flux, receipts, event.payments)):
            require((l, r) == (i, j) == mesh.faces[face][:2] and len(payment) == 4 and
                    payment[:3] == (face, i, j) and type(payment[0]) is int, 'face identity')
            require(len(v) == 4 and v[:3] == tuple(dt*F(length)*F(w) for w in values),
                    'hydro payment')
            water, solid, carbon = v[0], v[3], payment[3]
            require(type(solid) is F and type(carbon) is F, 'tracer units')
            if j is not None and fine[i] != fine[j]:
                mixed += 1
                moving += int(water != 0)
            if water:
                require(j is not None, 'wall mass')
                donor = i if water > 0 else j
                volume = x[donor][0]
                require(volume and solid*volume == water*x[donor][3] and
                        carbon*volume == water*c[donor], 'wrong donor payment')
                outgoing[donor] += abs(water)
            else:
                require(solid == carbon == 0, 'orphan tracer')
            for dim, value in enumerate(v+(carbon,)):
                changes[i][dim] -= value
                if j is None:
                    wall[dim] += value
                else:
                    changes[j][dim] += value
        require(all(q <= z[0] for q, z in zip(outgoing, x)), 'donor budget')
        require(len(b) == len(x), 'cell count')
        check_stock(event.after, b)
        for dim in range(5):
            require(sum(row[dim] for row in changes) + wall[dim] == 0, 'global budget')
        for i, row in enumerate(changes):
            require(b[i][0] >= 0 and b[i][3] >= 0 and (b[i][0] or not any(b[i][1:])),
                    'positivity')
            require(tuple(b[i][d]-a[i][d] for d in range(4)) == tuple(row[:4])
                    and event.after[i]-c[i] == row[4], 'cell budget')
        q = hydro(mesh, b)
        published = tuple(new if fine[i] or (k+1) % ratio == 0 else published[i]
                          for i, new in enumerate(q))
        require(published == p, 'coarse clock')
        x, c, tick = b, event.after, event.end_ns
    require(x == trace.final and c == trace.carbon and published == hydro(mesh, x),
            'sync head')
    return dict(end_ns=tick, mixed=mixed, nonzero=moving, peak_cfl=peak)

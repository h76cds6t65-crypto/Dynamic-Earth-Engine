"""Reproducible E017/E018 integration experiment. No engine activation."""
import json
from fractions import Fraction as F
from pathlib import Path
import statistics
import sys
import tempfile
import time
import tracemalloc

from src import m1_coast_durable as d
from src import m1_remap_columns as r
from src import m1_tracer_sync as t
from src.e018_subcycle import extensive, hydro
from src.m0 import digest
from src.mixed_exchange_candidate import geometry, rates, advance
from src.mixed_sediment_candidate import transport
from src.mixed_remap_candidate import State, Stock
from m1_coast_transport import Transport

MASKS = ({(0, 1)}, {(0, 0), (1, 1)})


def coast_case(f, root):
    db = root/f'f{f}.sqlite'
    with Transport():
        world = d.World(db, f)
        try:
            for v, level in enumerate((5000, 0)):
                world.execute('coordinator', d.command(f, f'sea-{level}', v,
                              'sea_level', level_mm=level), 1)
            world.execute('coordinator', d.command(f, 'step-10000000', 2,
                          'step', to=10**7), 1)
            snapshot = world.snapshot()
            pin = digest(snapshot)
            assert world.verify() == snapshot
        finally:
            world.close()
    data = r.from_snapshot(snapshot, f)
    side, n = 1000//f, 5*f
    owners = {(i, j) for i in range(n) for j in range(n)}
    rows = []
    for mask in ({p for p in owners if sum(p) % 2 == 0}, owners):
        rows.append(roundtrip(n, n, side, data, mask))
    assert pin == digest(snapshot)
    return dict(factor=f, state_hash=pin, owners=len(data), masks=rows,
                carbon_pmol=sum(c.dissolved.pmol for c in data),
                water_ng=sum(c.state.water.ng for c in data),
                pore_ng=sum(c.pore.ng for c in data),
                suspended_ng=sum(c.state.suspended.ng for c in data),
                layer_packets=sum(len(c.layers) for c in data))


def totals(group):
    values = [sum(getattr(c.state, key) for c in group) for key in ('area', 'px', 'py')]
    for stocks in ([c.state.water for c in group], [c.state.suspended for c in group],
                   [c.state.solid for c in group], [c.pore for c in group],
                   [c.dissolved for c in group]):
        for key in ('pmol' if type(stocks[0]) is r.Carbon else 'ng', 'debt', 'exact'):
            values.append(sum(getattr(x, key) for x in stocks))
    return values


def roundtrip(rows, cols, side, parents, mask):
    children, rec = r.refine(rows, cols, side, parents, mask)
    assert (children, rec) == r.refine(rows, cols, side, reversed(parents), mask)
    recovered, inverse = r.restore(rows, cols, side, parents, mask, reversed(children))
    assert recovered == parents and len(rec) == len(inverse) == len(mask)
    assert all(x['kinetic_delta_J'] == x['potential_delta_J'] == 0 for _, x in rec+inverse)
    assert totals(parents) == totals(children)
    groups = {}
    for c in children:
        groups.setdefault(c.state.key.partition('/')[0], []).append(c)
    fractional = 0
    for c in parents:
        group = groups[c.state.key]
        assert totals([c]) == totals(group)
        for child in group:
            assert child.dissolved.exact*len(group) == c.dissolved.exact
            fractional += int(bool(child.dissolved.debt))
            for (tag, code, value), (k, p, s) in zip(child.layers, c.layers, strict=True):
                assert (k, p) == (tag, code) and len(group)*value.exact == s.exact
    return dict(splits=len(mask), active=len(children), fractional_carbon=fractional,
                exact_owner_checks=len(parents)*18)


def tiny():
    rows = []
    for i in range(2):
        state = State(f'r0c{i}', F(1, 4), 1, 'tiny', Stock(i), Stock(i), Stock(7))
        layers = (('active', 0, Stock(2)), ('active', 1, Stock(2)), ('substrate', 2, Stock(3)))
        rows.append(r.Column(state, Stock(5), r.Carbon(i), layers))
    return tuple(rows)


def basin(mask, kind):
    parents = []
    for i in range(6):
        h = F(1, 4) + (F(i % 3, 32) if kind == 'pulse' else 0)
        q = F(1, 64) if kind == 'moving' else F(0)
        volume = h/4
        conc = 1+i % 4 if kind == 'pulse' else 2
        carbon = 128*(1+i % 3) if kind == 'pulse' else 256
        state = State(f'r{i//3}c{i%3}', F(1, 4), 0, 'basin-'+kind,
                      Stock(int(volume*10**15)), Stock(int(volume*conc*10**12)),
                      Stock(0), q*250, F(0))
        assert (volume*carbon).denominator == 1
        parents.append(r.Column(state, Stock(0), r.Carbon(int(volume*carbon)), ()))
    columns, _ = r.refine(2, 3, 500, parents, mask)
    assert r.restore(2, 3, 500, parents, mask, columns)[0] == tuple(parents)
    mesh = geometry(2, 3, 500, mask)
    return mesh, t.opening(mesh, columns)


def diff(trace, other, carbon):
    return [float(sum(abs(a[i]-b[i]) for a, b in zip(trace.final, other)))
            for i in (0, 3)] + [float(sum(abs(a-b) for a, b in zip(trace.carbon, carbon)))]


def reference(mesh, initial, trace):
    """Separate synchronous T03 advance and T06 transport execution."""
    u, s, c, _ = initial
    for _ in range(64):
        rate, flux = rates(mesh, u, 9.81)
        new, tr = advance(mesh, u, 1/8000, rate, flux)
        s = transport(mesh, u, new, tr, s)[0]
        c = transport(mesh, u, new, tr, c)[0]
        u = new
    return diff(trace, extensive(mesh, u, s), c)


def transport_case(mask, kind):
    mesh, initial = basin(mask, kind)
    errors = []
    checks = []
    drift = 0.
    for den in (8000, 1000, 2000, 4000):
        dt, steps, ratio = F(1, den), den//125, 1 if den == 8000 else 2
        args = (mesh, initial, dt, steps, ratio)
        trial = t.run(*args)
        assert trial == t.run(*args, shared=False)
        audit = t.audit(*args, trial)
        assert audit['end_ns'] == 8_000_000
        checks.append(audit)
        if kind != 'pulse':
            for (_, b, *_), event in zip(trial.log, trial.intervals):
                assert all(row[3] == row[0]*2 and v == row[0]*256
                           for row, v in zip(b, event.after))
        if kind == 'rest':
            drift = max(drift, max(abs(x-y) for u, v in zip(hydro(mesh, trial.final),
                                                           initial[0]) for x,y in zip(u,v)))
        if ratio == 1:
            ref = trial
            separate = reference(mesh, initial, ref)
        else:
            errors.append(diff(trial, ref.final, ref.carbon))
    passed = (drift <= 1e-12 and all(e <= lim for e, lim in zip(separate, (1e-12,1e-10,1e-8)))
              and (kind == 'rest' or all(a <= b for a,b in zip(errors[-1], errors[0]))))
    return dict(mask=sorted(mask), profile=kind, passed=passed, drift=drift,
                separate=separate, errors=errors, max_cfl=max(x['peak_cfl'] for x in checks),
                mixed=sum(x['mixed'] for x in checks), nonzero=sum(x['nonzero'] for x in checks))


def science():
    with tempfile.TemporaryDirectory() as tmp:
        native = [coast_case(f, Path(tmp)) for f in (1, 2, 4)]
    small = roundtrip(1, 2, 500, tiny(), {(0, 0), (0, 1)})
    profiles = [transport_case(m, k) for m in MASKS for k in ('rest','pulse','moving')]
    return dict(coast=native, tiny=small, transport=profiles, formal='NOT_RUN',
                steps=len(profiles)*(64+8+16+32), passed=all(x['passed'] for x in profiles))


def bench():
    mesh, initial = basin(MASKS[0], 'pulse')
    args = (mesh, initial, F(1, 2000), 16, 2)
    baseline = t.run(*args, shared=False)
    assert baseline == t.run(*args)
    t.audit(*args, baseline)
    pairs = []
    for i in range(5):
        pair = [0, 0]
        for flag in ((False, True) if i % 2 == 0 else (True, False)):
            start = time.perf_counter()
            result = t.run(*args, shared=flag)
            pair[int(flag)] = time.perf_counter()-start
            assert result == baseline
            del result
        pairs.append(pair)
    peaks = []
    for flag in (False, True):
        tracemalloc.start()
        result = t.run(*args, shared=flag)
        peaks.append(tracemalloc.get_traced_memory()[1])
        tracemalloc.stop()
        assert result == baseline
        del result
    ratio = statistics.median(y/x for x,y in pairs)
    wins = sum(y < x for x,y in pairs)
    return dict(seconds=pairs, traced_bytes=peaks, median_ratio=ratio, wins=wins,
                recommend=ratio <= .90 and wins >= 4)


if __name__ == '__main__':
    result = bench() if '--bench' in sys.argv else science()
    print(json.dumps(result, sort_keys=True, separators=(',', ':')))
    if not result.get('passed', True):
        raise SystemExit('screen failed')

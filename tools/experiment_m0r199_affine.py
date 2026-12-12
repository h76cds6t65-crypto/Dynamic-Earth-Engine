"""Single step and independent endpoint/ledger checks. Run without -O."""
import gc
import hashlib
import json
import platform
import statistics
import sys
import time
import tracemalloc
from math import fsum

from src.mixed_affine_candidate import prepare, step
from src.mixed_mesh_candidate import cells, edge_index
from tools.experiment_m0r184_slope import G, H, mask

SLOPES = ((.04, 0.), (.04, .03))
KINDS = ('square', 'full', 'mixed')
DT = 1/1024


def signature(obj):
    return hashlib.sha256(json.dumps(obj, separators=(',', ':'), sort_keys=True,
                                     allow_nan=False).encode()).hexdigest()


def fixture(n, kind):
    args = (n, n, 4000//n, mask(n, kind))
    return args, cells(*args)


def depth(v, slope):
    return .4-(v[0]*slope[0]+v[1]*slope[1])/2000


def field(p, slope, mode):
    if mode == 'lake':
        return tuple((fsum(depth(v, slope) for v in poly)/len(poly), 0., 0.)
                     for _, poly in p.values())
    if mode == 'uniform':
        return ((H, 0., 0.),)*len(p)
    if mode != 'pulse':
        raise ValueError(mode)
    return tuple((H+.012*(i%5 == 0), .002*(i%3-1), -.001*(i%7))
                 for i in range(len(p)))


def audit(mesh, initial, slope, receipt):
    dt, courant, end, transfers, wall, bed = receipt
    assert 0 < courant <= .350000000000001 and dt > 0
    assert len(initial) == len(end) == len(mesh.areas) and len(transfers) == len(mesh.faces)
    assert min(v[0] for v in end) > 0
    # Reassemble from one oriented transfer, independently of the update.
    net = [[0., 0., 0.] for _ in initial]
    exchanges = 0
    for (a, b, _, _), (i, j, v) in zip(mesh.faces, transfers, strict=True):
        assert (a, b) == (i, j)
        if b is None:
            assert v[0] == 0.
        else:
            exchanges += v[0] != 0
        for k in range(3):
            net[a][k] -= v[k]
            if b is not None:
                net[b][k] += v[k]
    total = lambda u, k: fsum(v[k]*a for v, a in zip(u, mesh.areas))
    mass = total(initial, 0)
    force = tuple(-G*mass*s*dt for s in slope)
    residual = (total(end, 0)-mass, *(total(end, k+1)-total(initial, k+1)-wall[k]-bed[k]
                                       for k in (0, 1)))
    local = max(abs((v[k]-w[k])*a - change[k] + G*w[0]*a*dt*s)
                for v, w, a, change in zip(end, initial, mesh.areas, net)
                for k, s in enumerate((0., *slope)))
    err = max(local, *map(abs, residual), *(abs(a-b) for a, b in zip(force, bed)))
    assert err <= 1e-12
    return dict(dt=dt, courant=courant, min_h=min(v[0] for v in end), bed=bed, wall=wall,
                residual=residual, local=local, closure_error=err, exchanges=exchanges)


def case(st, p, slope, mode):
    initial = field(p, slope, mode)
    receipt = step(st, initial, slope, DT)
    dt, _, end, transfers, _, _ = receipt
    assert dt == DT
    result = audit(st.mesh, initial, slope, receipt)
    if mode == 'pulse':
        assert result['exchanges'] > 0
    else:
        sx, sy = slope if mode == 'uniform' else (0., 0.)
        err = max(abs(a-b) for v, (h, _, _) in zip(end, initial)
                  for a, b in zip(v, (h, -dt*G*h*sx, -dt*G*h*sy)))
        pressure = mass = 0.
        for owners, (i, j, v) in zip(edge_index(p).values(), transfers, strict=True):
            key, a, b = owners[0]
            assert st.mesh.keys[i] == key
            h, k = (depth(a, slope), depth(b, slope)) if mode == 'lake' else (H, H)
            # Integral of linear depth squared, from the two endpoint values.
            mean = G*(h*h+h*k+k*k)/6
            normal = ((b[1]-a[1])/2000, (a[0]-b[0])/2000)
            pressure = max(pressure, *(abs(q/dt-n*mean) for q, n in zip(v[1:], normal)))
            mass = max(mass, abs(v[0]/dt))
        assert max(err, mass, pressure) <= 1e-12
        result.update(state_error=err, mass_flux=mass, pressure_error=pressure)
    return dict(result, mode=mode, slope=slope, receipt_sha256=signature(receipt))


def science():
    records = []
    for kind in KINDS:
        for n in (8, 16, 32):
            args, p = fixture(n, kind)
            st = prepare(*args)
            for slope in SLOPES:
                for mode in ('lake', 'uniform', 'pulse'):
                    records.append(dict(case(st, p, slope, mode), n=n, kind=kind, cells=len(p)))
    return dict(cases=len(records), cells=sum(r['cells'] for r in records),
                nonzero_internal=sum(r['exchanges'] for r in records if r['mode']=='pulse'),
                min_h=min(r['min_h'] for r in records), outputs=records,
                maxima={k:max(r.get(k, 0) for r in records)
                        for k in ('courant','state_error','mass_flux','pressure_error','closure_error')})


def paired(fn, a, b, repeats=5):
    """Account for both preparations. Peak allocations measured separately."""
    def timed(mode):
        gc.collect()
        start = time.perf_counter_ns()
        value = fn(mode)
        return time.perf_counter_ns()-start, value
    cold = {}
    cold[a], ref = timed(a)
    cold[b], trial = timed(b)
    assert ref == trial
    del trial
    pairs, peak = [], {}
    for i in range(repeats):
        pair = {}
        for mode in ((a, b) if i%2 == 0 else (b, a)):
            pair[mode], value = timed(mode)
            assert value == ref
            del value
        pairs.append(pair)
    for mode in (a, b):
        gc.collect()
        tracemalloc.start()
        try:
            value = fn(mode)
            peak[mode] = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        assert value == ref
        del value
    ratios = [p[b]/p[a] for p in pairs]
    med, wins = statistics.median(ratios), sum(x < 1 for x in ratios)
    stats = {}
    for name in (a, b):
        times = [p[name] for p in pairs]
        stats[name] = dict(p50_ns=statistics.median(times), p95_small_sample_ns=max(times),
                           stdev_ns=statistics.stdev(times))
    return dict(baseline=a, candidate=b, first_in_process_ns=cold, pairs_ns=pairs, stats=stats,
                median_ratio=med, faster_pairs=wins, peak_bytes=peak, peak_ratio=peak[b]/peak[a],
                eligible=med <= .95 and wins*5 >= 4*repeats and peak[b] <= peak[a]*1.05,
                python=platform.python_version(), os=platform.system(), arch=platform.machine())


def cost():
    args, p = fixture(16, 'mixed')
    inputs = [(field(p, s, mode), s) for s in SLOPES for mode in ('lake', 'pulse')]
    def execute(mode):
        fixed = prepare(*args) if mode == 'reuse' else None
        return tuple(step(fixed or prepare(*args), u, slope, DT) for u, slope in inputs)
    return dict(paired(execute, 'rebuild', 'reuse'), steps=len(inputs), n=16,
                receipts=list(map(signature, execute('reuse'))))


def main(science_fn, cost_fn):
    if not __debug__ or sys.argv[1:] not in ([], ['cost']):
        raise SystemExit('use enabled assertions and no argument or cost')
    print(json.dumps(cost_fn() if sys.argv[1:] else science_fn(),
                     sort_keys=True, allow_nan=False, separators=(',', ':')))


if __name__ == '__main__':
    main(science, cost)

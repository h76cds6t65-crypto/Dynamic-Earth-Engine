"""Independent geometry and invariant checks for declared M191 supports."""
import gc
import math
import random
import statistics
import sys
import time
import tracemalloc
from src.m0 import canonical, digest
from src.rotated_support_candidate import image, front_samples, source_pin
from src.spherical_support_candidate import project
from tools.experiment_m0r135_support import B, oracle
from tools.experiment_m0r144_plate import stamp, vector, reference

Z, Y = (0., 0., 1.), (0., 1., 0.)


def case(rect, axis, rate, i=0):
    b = dict(B, world='m191-test', tick_ns=1000+i, version=i)
    ids = sorted(oracle(rect))
    stock = {k: 0 if j == 0 else 3*k+1 for j, k in enumerate(ids) if j % 3 != 2}
    return (b, rect, stock, source_pin(b, rect, stock), True, axis, rate,
            stamp(b['tick_ns']), stamp(b['tick_ns']+2*10**9))


def cases():
    half = math.pi/4
    examples = [((0, 2000, 0, 2000), Z, 0.), ((0, 2000, 90000, 2000), Z, half),
                ((0, 2000, 0, 2000), Y, -half), ((88000, 90000, 179000, 3000), Y, half),
                ((-90000, -88000, -180000, 360000), Z, -half),
                ((0, 1000, 500, 359800), Z, half), ((-2000, 2000, 179500, 1000), Z, -half)]
    rng = random.Random(191)
    for _ in range(80):
        s = rng.randint(-90000, 85000)
        rect = (s, s+rng.randint(100, 5000), rng.randrange(-180000, 180000), rng.randint(1, 9000))
        examples.append((rect, vector(rng), rng.uniform(-1, 1)))
    for i, (rect, axis, rate) in enumerate(examples):
        yield case(rect, axis, rate, i)


def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b))


def science():
    outputs = []
    maxima = dict(position=0., norm=0., dot=0., area_relative=0.)
    fragments = rows = unknown = 0
    for i, args in enumerate(cases()):
        b, rect, stock, pin, _, axis, rate, start, end = args
        view = image(*args)
        assert view == image(*args, shared=True)
        assert view['source'] == project(b, rect, stock) and source_pin(b, rect, stock) == pin
        area = oracle(rect)
        groups = {}
        for cell, bounds, points in view['fragments']:
            s, n, w, e = bounds
            assert s < n and w < e and rect[0] <= s < n <= rect[1]
            x = (w-rect[2]) % 360000
            assert x + e-w <= rect[3]
            assert (w+180000)//2000 == (e-1+180000)//2000 == cell%180
            assert (s+90000)//2000 == (n-1+90000)//2000 == cell//180
            groups.setdefault(cell, []).append((s, n, w, e))
            base = []
            for j, p in enumerate(points):
                lat = math.pi * (s + (n-s)*(j//3)/2) / 180000
                lon = math.pi * (w + (e-w)*(j%3)/2) / 180000
                orig = (math.cos(lon)*math.cos(lat), math.sin(lon)*math.cos(lat), math.sin(lat))
                base.append(orig)
                expected = reference(orig, axis, rate*2)
                maxima['position'] = max(maxima['position'], math.dist(p, expected))
                maxima['norm'] = max(maxima['norm'], abs(math.hypot(*p)-1))
                maxima['dot'] = max(maxima['dot'], abs(dot(points[0], p)-dot(base[0], orig)))
        src = view['source']['rows']
        assert set(groups) == set(area) and [r['cell'] for r in src] == sorted(area)
        for r in src:
            k = r['cell']
            bounds = sorted(groups[k])
            assert all(a[3] <= b[2] for a, b in zip(bounds, bounds[1:]))
            recomputed = math.fsum(6371000**2 * math.radians((e-w)/1000) *
                (math.sin(math.radians(n/1000))-math.sin(math.radians(s/1000))) for s,n,w,e in bounds)
            err = max(abs(r['area_m2']-area[k]), abs(recomputed-area[k]))/area[k]
            maxima['area_relative'] = max(maxima['area_relative'], err)
            if k in stock:
                assert r['allocated_ng'] + r['remainder_ng'] == stock[k]
            else:
                assert r['source_ng'] is r['allocated_ng'] is r['remainder_ng'] is None
                unknown += 1
        p0 = view['fragments'][0][2][0]
        if i < 3:
            assert math.dist(p0, ((1.,0.,0.), (-1.,0.,0.), Z)[i]) <= 2e-12
        before = digest(view)
        eyes = (Z, Y, (0., 0., -1.), (1., 0., 0.))
        visible = [front_samples(view, c) for c in eyes]
        assert visible[::-1] == [front_samples(view, c) for c in eyes[::-1]]
        assert before == digest(view) and visible[0] == front_samples(view, Z)
        rows += len(src)
        fragments += len(view['fragments'])
        outputs.append(dict(view=view, camera_sample_counts=list(map(len, visible))))
    assert maxima['area_relative'] <= 2e-10 and max(maxima[k] for k in ('position','norm','dot')) <= 2e-12
    return dict(cases=len(outputs), source_cells=rows, fragments=fragments, markers=9*fragments,
                unknown_cells=unknown, maxima=maxima, outputs=outputs)


def cost():
    args = case((-20000, 20000, 160000, 40000), (0.6, 0., 0.8), 0.47)
    ref = image(*args)
    assert canonical(ref) == canonical(image(*args, shared=True))
    pairs, peak = [], {}
    for i in range(5):
        p = {}
        for shared in ((False, True) if i%2 == 0 else (True, False)):
            gc.collect()
            t = time.perf_counter_ns()
            for _ in range(5):
                image(*args, shared=shared)
            p[str(shared)] = time.perf_counter_ns()-t
        pairs.append(p)
    for shared in (False, True):
        gc.collect()
        tracemalloc.start()
        out = image(*args, shared=shared)
        peak[str(shared)] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        assert out == ref
    ratio = [p['True']/p['False'] for p in pairs]
    med, wins = statistics.median(ratio), sum(x < 1 for x in ratio)
    return dict(median_ratio=med, faster_pairs=wins, pairs_ns=pairs, calls_per_side=5,
                peak_bytes=peak, output_bytes=len(canonical(ref)), output_sha256=digest(ref),
                adopted=med <= .95 and wins >= 4 and peak['True'] <= 1.05*peak['False'])


if __name__ == '__main__':
    print(canonical(cost() if 'cost' in sys.argv else science()))

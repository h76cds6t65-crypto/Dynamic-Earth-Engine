"""Differential correctness, followed separately by matched process pairs."""
import cProfile
import gc
import hashlib
import json
import platform
import random
import resource
import statistics as stats
import subprocess
import sys
import tempfile
import time
import tracemalloc
from src.m0 import canonical, digest
from src.sparse_support_raster import rasters, single
from src.committed_raster_candidate import rasters as one
from src.multi_domain_raster_candidate import rasters as many
from tools.experiment_m0r188_integrated import fixture, requests, oracle, reject, fresh, unchanged

KINDS = ('timeline', 'unique', 'dense')


def workload(data, mem, kind):
    rr = requests(data, mem)
    def box(i, r):
        if kind == 'timeline':
            return r
        if kind == 'dense':
            return [i, i, 20_000_000, 10_000_000]
        return [r[0] - i, r[1] + i, r[2] + i, r[3] + 2*i]
    return tuple((t, seq, box(i, r), 64, 64) for i, (t, seq, r) in enumerate(rr))


def args(d):
    return d[3], d[8], d[6], d[7], d[3].pin, d[8].pin


def science():
    rng = random.Random(190)
    with tempfile.TemporaryDirectory() as root:
        data, mem, s, l = fixture(root)
        rr = requests(data, mem)
        small = tuple((*r, 5, 3) for r in rr) + tuple(
            (*rr[i % 18][:2], [rng.randrange(-10**7, 6*10**7), rng.randrange(-2*10**7, 2*10**7),
                               rng.randrange(1, 6*10**7), rng.randrange(1, 3*10**7)],
             rng.randint(1, 10), rng.randint(1, 10)) for i in range(46))
        actual = rasters(l, l.pin, s, small)
        assert actual == many(l, l.pin, s, small)
        for r, v in zip(small, actual):
            oracle(data, mem, r, v)
        singles = []
        for d in data:
            q = tuple((r[1][d[6]], *r[2:]) for r in small)
            result = single(*args(d), q)
            assert result == one(*args(d), q)
            singles.append(digest(result))
        checks = {}
        for kind in KINDS:
            req = workload(data, mem, kind)
            expected = many(l, l.pin, s, req)
            assert rasters(l, l.pin, s, req) == expected == rasters(l, l.pin, fresh(data, 1), req)
            checks[kind] = digest(expected)
        t, seq, box, n, m = small[0]
        bad = ((), (small[0],)*65, (small[0], (t+1, seq, box, n, m)),
               ((t, {}, box, n, m),), ((t, seq, box, True, m),), ((t, seq, box, n, 65),),
               ((t, seq, [0, 0, 0, 1], n, m),), ((t, seq, box),))
        rejected = sum(reject(lambda: rasters(l, l.pin, s, q)) for q in bad)
        rejected += reject(lambda: rasters(l, '0'*64, s, small))
        rejected += reject(lambda: rasters(l, l.pin, {}, small))
        unchanged(data)
        return dict(single=singles, four_domains=checks, independent_views=len(actual),
                    independent_pixels=sum(r[3]*r[4] for r in small), rejected=rejected,
                    full_size_views=54, full_size_pixels=54*64**2, db_unchanged=4,
                    outputs=actual)


def worker(kind, new, mode):
    with tempfile.TemporaryDirectory() as root:
        data, mem, s, l = fixture(root)
        req = workload(data, mem, kind)
        fn = (many, rasters)[mode]
        def call():
            return fn(l, l.pin, fresh(data, 1) if new else s, req)
        def measure(count):
            gc.collect()
            c = time.process_time_ns()
            t = time.perf_counter_ns()
            for _ in range(count):
                result = call()
                del result
            return [(time.perf_counter_ns()-t)/count, (time.process_time_ns()-c)/count]
        first, warm = measure(1), measure(3)
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        gc.collect()
        tracemalloc.start()
        result = call()
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        payload = canonical(result).encode()
        unchanged(data)
        return dict(first_ns=first[0], warm_ns=warm[0], cpu_first_ns=first[1], cpu_warm_ns=warm[1],
                    rss_kib=rss, peak_bytes=peak, output_bytes=len(payload),
                    sha256=hashlib.sha256(payload).hexdigest(), db_bytes=[len(d[-1]) for d in data])


def cost():
    results = {}
    for kind in KINDS:
        for new in (True, False):
            pairs = []
            for i in range(5):
                p = {}
                for j in ((0, 1) if i % 2 == 0 else (1, 0)):
                    raw = subprocess.check_output([sys.executable, '-S', '-m', 'tools.experiment_m0r190_opt',
                                                   'worker', kind, str(int(new)), str(j)])
                    p[j] = json.loads(raw)
                for field in ('sha256', 'output_bytes', 'db_bytes'):
                    assert p[0][field] == p[1][field] == pairs[0][0][field] if pairs else p[0][field] == p[1][field]
                pairs.append(p)
            screens = {}
            for field in ('first_ns', 'warm_ns', 'peak_bytes', 'rss_kib'):
                ratios = [p[1][field]/p[0][field] for p in pairs]
                med = stats.median(ratios)
                wins = sum(r < 1 for r in ratios)
                screens[field] = dict(median_ratio=med, lower_pairs=wins,
                    baseline=stats.median(p[0][field] for p in pairs),
                    candidate=stats.median(p[1][field] for p in pairs),
                    passed=(med <= .95 and wins >= 4) if field.endswith('_ns') else med <= 1.05)
            results[kind+('_fresh' if new else '_captured')] = dict(
                pairs=pairs, screens=screens, passed=all(r['passed'] for r in screens.values()))
    return dict(python=platform.python_version(), platform=platform.system(), machine=platform.machine(),
                results=results, adopted=all(r['passed'] for r in results.values()))


def profile():
    out = {}
    with tempfile.TemporaryDirectory() as root:
        data, mem, s, l = fixture(root)
        for fn in (many, rasters):
            p = cProfile.Profile()
            p.runcall(fn, l, l.pin, fresh(data, 1), workload(data, mem, 'timeline'))
            rows = sorted(p.getstats(), key=lambda r: -r.inlinetime)
            out[fn.__module__] = [[r.code.co_filename.split('/')[-1], r.code.co_name, r.callcount,
                                   r.inlinetime] for r in rows if not isinstance(r.code, str)][:16]
    return out


if __name__ == '__main__':
    if sys.argv[1:] and sys.argv[1] == 'worker':
        print(canonical(worker(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))))
    else:
        print(canonical({'cost': cost, 'profile': profile, 'science': science}[
            sys.argv[1] if sys.argv[1:] else 'science']()))

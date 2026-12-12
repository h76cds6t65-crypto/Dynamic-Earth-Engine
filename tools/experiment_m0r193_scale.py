"""M193 single/multi validation, replay, raster and serialization scaling."""
import gc
import hashlib
import json
import platform
import resource
import statistics
import sys
import tempfile
import time
import tracemalloc
from contextlib import ExitStack
from unittest.mock import patch
from src.m0 import canonical
from src import sparse_support_raster as sparse
from src.raster_wire_candidate import single_json, multi_json, _encode, _nested
from src.multi_domain_geometry_candidate import layout
from tools.experiment_m0r172_geometry import setup
from tools.experiment_m0r176_raster import oracle as one_oracle
from tools.experiment_m0r190_opt import args, fresh, many, one, unchanged, oracle, reject
from src.physical_durable_candidate import clock

COUNTS = (1, 2, 4, 8, 16, 32)


def group(data, size):
    mem, sources = [], {}
    for i, d in enumerate(data):
        x, y, w, h = d[2]['rect']
        position = [i%8*w-x, i//8*h-y, i*1000]
        mem.append(dict(identity=d[6], domain=json.loads(d[3].payload)['domain'],
                        declaration_pin=d[3].pin, capture_pin=d[8].pin, head=d[7], offset_nm=position))
        sources[d[6]] = d[3], d[8]
    if len(data) == 1:
        rect = data[0][2]['rect'].copy()
        req = tuple((seq, rect.copy(), size, size) for seq in range(3))
        return mem, (*args(data[0]), req)
    l = layout('m182-scale', mem)
    rect = [-1,-1,min(8,len(data))*w+3, ((len(data)+7)//8)*h+3]
    req = tuple((clock(data[0][9][seq])[1], dict.fromkeys(sources,seq), rect.copy(),size,size)
                for seq in range(3))
    return mem, (l, l.pin, sources, req)


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def science():
    out = []
    with tempfile.TemporaryDirectory() as root:
        all_data = [setup(root, i) for i in range(32)]
        for n in COUNTS:
            data = all_data[:n]
            projected = fresh(data, 1)
            assert projected == {d[6]:(d[3],d[8]) for d in data}
            for size in (12,64):
                mem, par = group(data, size)
                native, wire = (one, single_json) if n == 1 else (many, multi_json)
                ref = native(*par)
                text = canonical(ref)
                assert wire(*par) == wire(*par, intern=True) == wire(*par, intern="nested") == text
                if size == 12:
                    for req, v in zip(par[-1], ref):
                        if n == 1:
                            one_oracle(data[0][2], req[1], size, size, v)
                        else:
                            oracle(data, mem, req, v)
                out.append(dict(domains=n, size=size, views=len(ref), output_bytes=len(text),
                                sha256=sha(text), db_bytes=sum(len(d[-1]) for d in data)))
        unchanged(all_data)
        m, par = group(all_data, 2)
        q = par[-1][0]
        r = (q,)*64
        assert multi_json(*par[:-1], r, intern=True) == canonical(many(*par[:-1], r))
        controls = [lambda:layout('m182-cap', m+[m[0]]), lambda:layout('m182-cap', m[:1]),
                    lambda:multi_json(*par[:-1], r+(q,), intern=True),
                    lambda:multi_json(*par[:-1], ((*q[:-1],65),), intern=True),
                    lambda:multi_json(par[0], '0'*64, *par[2:], intern=True),
                    lambda:multi_json(par[0], par[1], {}, par[-1], intern=True),
                    lambda:single_json(*args(all_data[0])[:3], '0'*64, *args(all_data[0])[4:],
                                       ((0,[0,0,1,1],2,2),), intern=True)]
        return dict(cases=out, domains=32, commits=64, stages=448, snapshots=96, db_unchanged=32,
                    rejected=sum(reject(f) for f in controls), limit_views=len(r))


def timed(fn):
    start = time.perf_counter_ns()
    result = fn()
    return time.perf_counter_ns()-start, result


def profile(data, par, method):
    parts = dict(validate=0, raster=0)
    def instrument(fn, key):
        def call(*a, **kw):
            ns, v = timed(lambda:fn(*a, **kw))
            parts[key] += ns
            return v
        return call
    if len(data) == 1:
        projection, verify, work = sparse.single, 'verified', ('_layer', '_copy_pixels', '_copy_anchors')
    else:
        projection, verify, work = sparse.rasters, 'prepare', ('_layers','_clone')
    parts['capture'], cap = timed(lambda:fresh(data, 1))
    assert cap == {d[6]:(d[3],d[8]) for d in data}
    with ExitStack() as stack:
        for attr in (verify, *work):
            key = 'validate' if attr == verify else 'raster'
            stack.enter_context(patch.object(sparse, attr, instrument(getattr(sparse, attr), key)))
        elapsed, result = timed(lambda:projection(*par))
    parts['remaining'] = elapsed-parts['validate']-parts['raster']
    parts['canonical'], text = timed(lambda:canonical(result))
    parts['intern'], wire = timed(lambda:(_nested if method == 'nested' else _encode)(result))
    assert text == wire
    return parts


def bench(data, size, method=True):
    _, par = group(data, size)
    wire = single_json if len(data) == 1 else multi_json
    ref = wire(*par)
    assert ref == wire(*par, intern=method)
    profiles, pairs, peak = [], [], {}
    for i in range(5):
        profiles.append(profile(data, par, method))
        p = {}
        for mode in ((False, True) if i%2 == 0 else (True, False)):
            gc.collect()
            ns, text = timed(lambda:wire(*par, intern=method if mode else False))
            p[str(mode)] = ns
            assert ref == text
        pairs.append(p)
    for mode in (False, True):
        gc.collect()
        tracemalloc.start()
        text = wire(*par, intern=method if mode else False)
        peak[str(mode)] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        assert text == ref
    ratios = [p['True']/p['False'] for p in pairs]
    med, wins = statistics.median(ratios), sum(x < 1 for x in ratios)
    return dict(domains=len(data), size=size, pairs_ns=pairs, median_ratio=med, faster_pairs=wins,
                profiles_ns=profiles, peak_bytes=peak, sha256=sha(ref), output_bytes=len(ref),
                adopted=size == 64 and med <= .95 and wins >= 4 and peak['True'] <= 1.05*peak['False'])


def cost(method=True):
    with tempfile.TemporaryDirectory() as root:
        all_data = [setup(root,i) for i in range(32)]
        results = [bench(all_data[:n], size, method) for n in COUNTS for size in (12,64)]
        unchanged(all_data)
    return dict(results=results, process_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                python=platform.python_version(), os=platform.system(), arch=platform.machine())


if __name__ == '__main__':
    print(canonical(cost('nested' if 'nested' in sys.argv else True) if 'cost' in sys.argv else science()))

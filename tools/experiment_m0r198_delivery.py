import gc
import json
import statistics
import sys
import tempfile
import time
import tracemalloc
from src.m0 import canonical
from src.regional_delivery_candidate import render
from tools.experiment_m0r193_scale import setup, group, unchanged, fresh, sha, oracle, reject
from tools.experiment_m0r182_multidomain import oracle as stock_oracle

MODES = ('standard','sparse','joined')


def bundle(root, size=64):
    data = [setup(root,i) for i in range(8)]
    mem, (l, pin, sources, seq) = group(data, size)
    requests = tuple((t, ids, rect, size, size) for t, ids, viewport, _, _ in seq
                     for rect in (viewport,[5100000,2000000,52200000,5123456],[-10,-20,1,1]))
    return data, mem, l, sources, requests


def payload(bundle, new, mode):
    data, _, l, s, req = bundle
    return render(l,l.pin,fresh(data,1) if new else s,req,mode=mode)


def science():
    outputs = []
    with tempfile.TemporaryDirectory() as root:
        b = bundle(root)
        data,mem,l,s,req = b
        for size in (5,64):
            rr = tuple((*r[:3],size,size) for r in req)
            small = (*b[:-1],rr)
            ref = payload(small,False,'standard')
            for new in (False,True):
                for mode in MODES:
                    assert payload(small,new,mode) == ref
            views, timeline = map(json.loads,ref)
            for r,v,z in zip(rr,views,timeline['frames'],strict=True):
                if size == 5:
                    oracle(data,mem,r,v)
                else:
                    stock_oracle(data,mem,r[:3],v)
                assert z['tick'] == v['tick'] and z['viewport_nm'] == v['rect']
                assert [x[3] for x in z['pins']] == [x['state_pin'] for x in v['pins']]
            outputs.append(dict(size=size, sha256=list(map(sha,ref)), bytes=list(map(len,ref)),
                                timeline=timeline, pixels=views if size==5 else None))
        n = 0
        for mode in MODES:
            n += reject(lambda:render(l,'0'*64,s,req,mode=mode))
            n += reject(lambda:render(l,l.pin,s,req[::-1],mode=mode))
            n += reject(lambda:render(l,l.pin,{},req,mode=mode))
        unchanged(data)
    return dict(domains=8,commits=16,stages=112,snapshots=24,views=18,
                rejected=n,db_unchanged=8,output_signatures=[x['sha256'] for x in outputs],outputs=outputs)


def cost(direct=False):
    arms = ('standard','joined') if direct else MODES
    with tempfile.TemporaryDirectory() as root:
        b = bundle(root)
        ref = payload(b,False,'standard')
        result = {}
        for new in (True,False):
            for a,c in zip(arms,arms[1:]):
                assert ref == payload(b,new,a) == payload(b,new,c)
                pairs,peak = [],{}
                for i in range(10 if direct else 5):
                    p = {}
                    for mode in ((a,c) if i%2==0 else (c,a)):
                        gc.collect()
                        t = time.perf_counter_ns()
                        out = payload(b,new,mode)
                        p[mode] = time.perf_counter_ns()-t
                        assert out == ref
                        del out
                    pairs.append(p)
                for mode in (a,c):
                    gc.collect()
                    tracemalloc.start()
                    out = payload(b,new,mode)
                    peak[mode] = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
                    assert out == ref
                    del out
                ratios = [p[c]/p[a] for p in pairs]
                med, wins = statistics.median(ratios), sum(x < 1 for x in ratios)
                key = c+('_fresh' if new else '_captured')
                result[key] = dict(baseline=a,candidate=c,median_ratio=med,faster_pairs=wins,pairs_ns=pairs,
                                   peak_bytes=peak,screen=med<=.95 and wins>=(8 if direct else 4) and peak[c]<=1.05*peak[a])
        unchanged(b[0])
        return dict(results=result,sha256=list(map(sha,ref)),bytes=list(map(len,ref)),
                    admitted_opt_ins=[c for c in arms[1:] if all(result[c+s]['screen']
                                         for s in ('_fresh','_captured'))])


if __name__ == '__main__':
    print(canonical(cost('direct' in sys.argv) if 'cost' in sys.argv else science()))

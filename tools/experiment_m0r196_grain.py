import copy
from fractions import Fraction as F
import gc
import random
import statistics
import sys
import time
import tracemalloc
from src.grain_volume_candidate import labelled
from src.m0 import canonical
from tools.experiment_m0r124_weathering import R, M, P, fixture, oracle


def control():
    stocks = {(r,m):0 for r in R for m in M}
    stocks['rock','mineral'] = 10**11
    stocks['soil','mineral'] = 10**10
    stocks['mobile','mineral'] = 5*10**9
    g = {'rock':(10**6,3000,0),'soil':(10**6,2500,400000),'deposit':(10**6,2500,400000)}
    e = [('a','fragment','mineral',10**10),('b','erode','mineral',10**10),
         ('c','settle','mineral',5*10**9)]
    return stocks,g,e,0,1


def tagged(args):
    stocks,g,events,start,end = args
    tags = {r:(stocks[r,'mineral']//3,stocks[r,'mineral']-stocks[r,'mineral']//3) for r in R}
    remaining = {r:f for r,(f,c) in tags.items()}
    transfers = {}
    for key,route,m,n in events:
        if m == 'mineral':
            src = P[route][0]
            take = min(remaining[src],n)
            remaining[src] -= take
            transfers[key] = (take,n-take)
    return args+(tags,transfers)


def cases():
    rng = random.Random(196)
    yield tagged(control())
    for ppm in (0,999999):
        s,g,_,t,u = control()
        yield tagged((s,{r:(a,d,ppm) for r,(a,d,_) in g.items()},[],t,u))
    for _ in range(100):
        yield tagged(fixture(rng))


def check(args, result):
    oracle(args[:5],result['native'])
    expected = {k:list(v) for k,v in args[5].items()}
    for key,route,m,n in args[2]:
        if m != 'mineral':
            continue
        a,b = P[route]
        for j,count in enumerate(args[6][key]):
            expected[a][j] -= count
            expected[b][j] += count
    assert result['tags'] == {r:tuple(pair) for r,pair in expected.items()}
    for phase, tags in (('before',args[5]), ('after',expected)):
        stocks = result['native'][phase+'_packets']
        for r,(area,rho,ppm) in args[1].items():
            v = result['volume_'+phase][r]
            kg = sum(F(n*sum(M[m]),10**12) for role,m,n in stocks if r==role)
            solid = kg/rho
            bulk = solid/(1-F(ppm,10**6))
            assert v['dry_ng'] == kg*10**12
            assert F(*v['solid_mm3']) == solid*10**9
            assert F(*v['pore_mm3']) == (bulk-solid)*10**9
            assert F(*v['bulk_mm3']) == bulk*10**9
            assert F(*v['height_nm']) == bulk/F(area,10**6)*10**9
            assert list(v['height_nm']) == result['native']['thickness_'+phase+'_nm'][r]
            for n,volume in zip(tags[r],v['mineral_solid_mm3'],strict=True):
                assert F(*volume) == F(n*60,10**12)/rho*10**9


def science():
    outputs = []
    for args in cases():
        old = copy.deepcopy(args)
        r = labelled(*args)
        assert r == labelled(*args,reduced=True) and args == old
        check(args,r)
        outputs.append(dict(native=r, geometry=args[1], tags=args[5], transfers=args[6]))
    return dict(cases=len(outputs),volume_checks=6*len(outputs),
                mineral_transfers=sum(len(r['transfers']) for r in outputs),
                deposit_nm=outputs[0]['native']['volume_after']['deposit']['height_nm'],outputs=outputs)


def cost():
    group = list(cases())
    def evaluate(mode):
        return [labelled(*a,reduced=mode) for a in group]
    ref = evaluate(False)
    assert ref == evaluate(True)
    pairs,peak = [],{}
    for i in range(5):
        p = {}
        for mode in ((False,True) if i%2 == 0 else (True,False)):
            gc.collect()
            t = time.perf_counter_ns()
            v = evaluate(mode)
            p[str(mode)] = time.perf_counter_ns()-t
            assert v == ref
            del v
        pairs.append(p)
    for mode in (False,True):
        gc.collect()
        tracemalloc.start()
        v = evaluate(mode)
        peak[str(mode)] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        assert v == ref
    ratios = [p['True']/p['False'] for p in pairs]
    med, wins = statistics.median(ratios), sum(x < 1 for x in ratios)
    return dict(median_ratio=med,faster_pairs=wins,pairs_ns=pairs,peak_bytes=peak,
                adopted=med<=.95 and wins>=4 and peak['True']<=1.05*peak['False'])


if __name__ == '__main__':
    print(canonical(cost() if 'cost' in sys.argv else science()))

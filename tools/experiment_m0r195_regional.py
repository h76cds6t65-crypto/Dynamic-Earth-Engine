"""M195 native controls and independent source-value comparisons."""
import tempfile
import sys
import statistics
import time
import tracemalloc
import gc
from src.m0 import canonical, digest
from src.regional_history_candidate import history
from src.multi_domain_geometry_candidate import views
from tools.experiment_m0r182_multidomain import fixture, requests, oracle, reject
from tools.experiment_m0r193_scale import group, setup, unchanged


def audit(data, mem, par):
    expected = views(*par)
    actual = history(*par, direct=True)
    assert canonical(actual) == canonical(history(*par))
    prev = {}
    counts = dict(views=0, unknown=0, hidden=0, visible=0, camera_changes=0, nonzero_deltas=0)
    for q,v,frame in zip(par[-1],expected,actual['frames'],strict=True):
        oracle(data,mem,q,v)
        counts['views'] += 1
        assert frame['pins'] == tuple((m['identity'],m['seq'],m['version'],m['state_pin'],m['terminal'])
                                      for m in v['pins'])
        for row,z in zip(frame['rows'],v['stocks'],strict=True):
            ident,k,water,visible,change,switched = row
            assert (ident,k,water) == (z['domain_identity'],z['id'],z['water_ng'])
            assert visible is (z['visible'] if z['spatial_support'] else None)
            counts[{True:'visible', False:'hidden', None:'unknown'}[visible]] += 1
            if (ident,k) in prev:
                t,w,b = prev[ident,k]
                assert change == water-w and (t < q[0] or not change)
                assert switched is (None if visible is None else b != visible)
                counts['nonzero_deltas'] += int(change != 0)
                counts['camera_changes'] += int(t == q[0] and switched is True)
            else:
                assert change is switched is None
            prev[ident,k] = q[0],water,visible
    return dict(counts=counts,pin=digest(actual),history=actual)


def science():
    records = []
    with tempfile.TemporaryDirectory() as root:
        data,mem,s,l = fixture(root)
        rr = requests(data,mem)
        q = tuple(r for j,r in enumerate(rr) for r in ((r,rr[j-5]) if j%6 == 5 else (r,)))
        records.append(audit(data,mem,(l,l.pin,s,q)))
        t,seq,rect = rr[0]
        bad = [(), (rr[0],)*65, (rr[6],rr[0]), ((t+1,seq,rect),), ((t,{},rect),),
               ((False,seq,rect),), ((t,seq,[1,2,0,4]),), ((t,seq),),
               ((t,dict(seq,**{mem[0]['identity']:False}),rect),)]
        rejects = sum(reject(lambda:history(l,l.pin,s,p,direct=True)) for p in bad)
        rejects += reject(lambda:history(l,'0'*64,s,q,direct=True))
        data += [setup(root,i) for i in range(4,32)]
        for n in (2,8,32):
            members, par = group(data[:n],2)
            requests3 = tuple(r[:3] for r in par[-1])
            records.append(audit(data[:n],members,(*par[:-1],requests3)))
        unchanged(data)
    return dict(cases=len(records),db_unchanged=32,rejected=rejects,
                totals={k:sum(r['counts'][k] for r in records) for k in records[0]['counts']},
                outputs=records)


def cost():
    with tempfile.TemporaryDirectory() as root:
        data,mem,s,l = fixture(root)
        par = l,l.pin,s,requests(data,mem)
        ref = history(*par)
        assert canonical(ref) == canonical(history(*par,direct=True))
        pairs, peak = [], {}
        for i in range(5):
            p = {}
            for mode in ((False,True) if i%2 == 0 else (True,False)):
                t = time.perf_counter_ns()
                v = history(*par,direct=mode)
                p[str(mode)] = time.perf_counter_ns()-t
                assert v == ref
            pairs.append(p)
        for mode in (False,True):
            gc.collect()
            tracemalloc.start()
            v = history(*par,direct=mode)
            peak[str(mode)] = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            assert v == ref
        ratios = [p['True']/p['False'] for p in pairs]
        med, wins = statistics.median(ratios), sum(x < 1 for x in ratios)
        return dict(median_ratio=med,faster_pairs=wins,pairs_ns=pairs,peak_bytes=peak,
                    adopted=med<=.95 and wins>=4 and peak['True']<=1.05*peak['False'])


if __name__ == '__main__':
    print(canonical(cost() if 'cost' in sys.argv else science()))

import gc, statistics, sys, time, tracemalloc
from src.m0 import canonical
from src.mixed_grain_volume_candidate import mixed
from tools.experiment_m0r196_grain import cases


def evaluate(group,mode):
    return [mixed(*a,densities=(1200+i,4200-i,800,1300,2200),indexed=mode) for i,a in enumerate(group)]


def science():
    group=list(cases()); result=evaluate(group,False)
    assert result==evaluate(group,True)
    return dict(cases=len(result),role_endpoints=14*len(result),geometry_endpoints=6*len(result),outputs=result)


def cost():
    group=list(cases()); ref=evaluate(group,False); pairs=[]; peaks={}
    for i in range(5):
        row={}
        for mode in ((False,True) if i%2==0 else (True,False)):
            gc.collect(); t=time.perf_counter_ns(); r=evaluate(group,mode)
            row[str(mode)]=time.perf_counter_ns()-t
            assert r==ref; del r
        pairs.append(row)
    for mode in (False,True):
        gc.collect(); tracemalloc.start(); r=evaluate(group,mode)
        peaks[str(mode)]=tracemalloc.get_traced_memory()[1]; tracemalloc.stop(); assert r==ref; del r
    ratios=[p['True']/p['False'] for p in pairs]; med=statistics.median(ratios); wins=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,peak_bytes=peaks,median_ratio=med,faster_pairs=wins,screen=med<=.95 and wins>=4 and peaks['True']<=1.05*peaks['False'])


if __name__=='__main__': print(canonical(cost() if 'cost' in sys.argv else science()))

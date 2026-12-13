import json, statistics, sys, time, tracemalloc
from dataclasses import asdict
from src.m0 import digest
from src.activity_scheduler_candidate import run
from test_m0r217_activity import fixture, oracle


def science():
    cases=[]
    for seed in range(80):
        s,c=fixture(seed,density=(seed%3)/2)
        a=run(s,12,c); b=run(s,12,c,indexed=True)
        assert a==b and a[:2]==oracle(s,12,c)
        cases.append(dict(seed=seed,barriers=len(a[1]),receipts=sum(len(x[1]) for x in a[1]),zero_actual=sum(e[0]=='demand' and e[-1]==0 for _,es in a[1] for e in es),residual=sum(a[0].reserve+a[0].surface)-sum(s.reserve+s.surface),pin=digest([asdict(a[0]),a[1]])))
    return cases


def cost():
    result={}
    for name,density in [('sparse',.01),('dense',1.)]:
        s,c=fixture(782,1024,80,density)
        expected=run(s,80,c); samples=[]
        for k in range(5):
            row={}
            for mode in (False,True) if k%2==0 else (True,False):
                start=time.perf_counter_ns(); out=run(s,80,c,indexed=mode); elapsed=time.perf_counter_ns()-start
                assert out==expected; row[str(mode)]=elapsed
            samples.append(row)
        peaks=[]
        for mode in (False,True):
            tracemalloc.start(); out=run(s,80,c,indexed=mode); _,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert out==expected;peaks.append(peak)
        ratio=statistics.median(x['True'] for x in samples)/statistics.median(x['False'] for x in samples)
        wins=sum(x['True']<x['False'] for x in samples)
        result[name]=dict(pairs_ns=samples,median_ratio=ratio,wins=wins,peak_bytes=peaks,pass_screen=ratio<=.95 and wins>=4 and peaks[1]<=1.1*peaks[0])
    return result

if __name__=='__main__':
    print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,indent=2))

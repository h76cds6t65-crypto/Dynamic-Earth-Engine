"""Matched fixed-pair preparation benchmark; setup included."""
import json,time,statistics,tracemalloc
from tools.experiment_m0r262_e013 import PAIRS,SAMPLES,STAMP,make_pair

def work(prepared):
    if prepared:
        pairs=tuple(make_pair(a) for a in PAIRS)
        return tuple(p.convert(v,STAMP) for _ in range(20) for p in pairs for v in SAMPLES)
    return tuple(make_pair(a).convert(v,STAMP) for _ in range(20) for a in PAIRS for v in SAMPLES)

def run():
    ref=work(False);assert work(True)==ref
    times=[]
    for i in range(5):
        r={}
        for mode in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns();out=work(mode);dt=time.perf_counter_ns()-start;assert out==ref;r[str(mode)]=dt
        times.append(r)
    peaks=[]
    for mode in (False,True):
        tracemalloc.start();out=work(mode);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert out==ref;peaks.append(peak)
    return dict(queries=len(ref),times_ns=times,median_paired_ratio=statistics.median(r['True']/r['False'] for r in times),wins=sum(r['True']<r['False'] for r in times),peaks_bytes=peaks,scope='fixed validated pair reuse only, setup included; no engine speed claim')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))

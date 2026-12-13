import json,time,tracemalloc,statistics
from src.e283_receipt_clock import encode_ticks
from src.deep_frame_reference import JULIAN_YEAR_NS
A=10**9*JULIAN_YEAR_NS
if __name__=='__main__':
    ts=tuple((i%17)*10**6 for i in range(10000));expected=tuple(str(A+t).zfill(31) for t in ts);pairs=[]
    for i in range(5):
        pair={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();result=encode_ticks(A,ts,memo=mode);dt=time.perf_counter_ns()-t;assert result==expected;pair[str(mode)]=dt
        pairs.append(pair)
    peaks=[]
    for mode in (False,True):
        tracemalloc.start();result=encode_ticks(A,ts,memo=mode);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert result==expected
    ratios=[r['True']/r['False'] for r in pairs];print(json.dumps(dict(rows=len(ts),distinct=len(set(ts)),pairs=pairs,median_ratio=statistics.median(ratios),wins=sum(r<1 for r in ratios),peaks=peaks),indent=2))

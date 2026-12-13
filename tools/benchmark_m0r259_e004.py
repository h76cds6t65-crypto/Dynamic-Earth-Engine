import json,time,statistics,tracemalloc,platform
from src.e004_cube_area import batch

def cost():
    baseline=batch(32); assert baseline==batch(32,cached=True)
    pairs=[]
    for i in range(5):
        times={}
        for flag in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns(); result=batch(32,cached=flag);times[flag]=time.perf_counter_ns()-t;assert result==baseline
        pairs.append([times[False],times[True]])
    peaks=[]
    for flag in (False,True):
        tracemalloc.start(); result=batch(32,cached=flag);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert result==baseline
    ratio=statistics.median(b/a for a,b in pairs);wins=sum(b<a for a,b in pairs)
    return dict(pairs_ns=pairs,median_ratio=ratio,wins=wins,peaks=peaks,select_optional=ratio<=.9 and wins>=4,python=platform.python_version())
if __name__=='__main__':print(json.dumps(cost(),sort_keys=True))

import json,time,statistics
from tools.experiment_m0r90_accuracy import fixture,T
from src.mixed_exchange_candidate import run

def measure(n,kind,angle,cached):
    _,m,_,ini=fixture(n,kind,angle)
    t=time.perf_counter_ns(); result=run(n,n,4000//n,m,ini,T,cached=cached); elapsed=time.perf_counter_ns()-t
    return elapsed,result

def main():
    rows=[]
    for angle in (0,45):
        for mode in ('coarse','full','strip'):
            _,base=measure(16,mode,angle,True)
            times=[]
            for _ in range(3):
                t,res=measure(16,mode,angle,True);assert res==base;times.append(t)
            rows.append(dict(angle=angle,mode=mode,samples_ns=times,median_ns=statistics.median(times)))
    cache=[]
    for i in range(5):
        values={}
        for cached in ((True,False) if i%2==0 else (False,True)):
            values[cached]=measure(16,'strip',45,cached)
        a,b=values[True],values[False];assert a[1][:4]==b[1][:4]
        cache.append(dict(cached_ns=a[0],rebuild_ns=b[0],cached_builds=a[1][4],rebuild_builds=b[1][4]))
    return dict(n=16,comparison=rows,cache=cache,scope='local wall-clock including geometry and complete history, excludes fixture creation; no formal performance')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))

import json, statistics, time, platform
from src.runtime_rate_split_reference import run, exact, NG

def main():
    ref=exact(); rows=[]
    for d in (4,8,16,32):
        row={'divisor':d}
        for candidate in (False,True):
            s=run(d,candidate=candidate); vals=[v/NG for v in s[-1]]
            row['candidate' if candidate else 'runtime']=dict(stages_ng=s,relative_errors=[abs(v-r)/r for v,r in zip(vals,ref[-1])],solid_residual_ng=sum(s[-1][:3])-1001*NG,water_residual_ng=s[-1][3]-825*NG)
        rows.append(row)
    screen=all(all(a['candidate']['relative_errors'][i]>b['candidate']['relative_errors'][i] for a,b in zip(rows,rows[1:])) and rows[-1]['candidate']['relative_errors'][i]<=.01 and all(r['candidate']['relative_errors'][i]<r['runtime']['relative_errors'][i] for r in rows) for i in (1,2))
    pairs=[]
    for i in range(5):
        tms={}; results={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns(); results[cached]=[run(32,cached=cached) for _ in range(20)]; tms[str(cached)]=(time.perf_counter_ns()-t)/1e6/20
        assert results[False]==results[True]; pairs.append(tms)
    print(json.dumps(dict(python=platform.python_version(),reference_kg=ref,rows=rows,screen=screen,low_bed={str(b):run(32,bed=b) for b in (0,1,NG)},benchmark=dict(pairs=pairs,median_ms={k:statistics.median(x[k] for x in pairs) for k in pairs[0]})),indent=2))
if __name__=='__main__': main()

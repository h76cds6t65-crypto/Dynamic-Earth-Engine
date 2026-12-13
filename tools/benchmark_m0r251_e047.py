"""Matched evidence-only prefix workload; repeats are not extra physical runs."""
import sys,json,time,statistics,tracemalloc
from src.e047_prefix_audit import reference,running
from src.m0 import digest

def main():
    source=json.load(open(sys.argv[1]))['control']['rows']; fields=('population','harvest_g','consumed_g','shortage_g','irrigation_ng','grain_g')
    original=[tuple(r['delta'][k][f] for k in ('A','B') for f in fields) for r in source]
    out=[]
    for scale in (1,10,100):
        vectors=original*scale;expected=reference(vectors);assert running(vectors)==expected
        times=[[],[]]; peaks=[];loops=100 if scale==1 else 10 if scale==10 else 1
        for i in range(5):
            for j in ((0,1) if i%2==0 else (1,0)):
                fn=(reference,running)[j];start=time.perf_counter_ns()
                for _ in range(loops):got=fn(vectors)
                times[j].append(time.perf_counter_ns()-start);assert got==expected
        for fn in (reference,running):
            tracemalloc.start();got=fn(vectors);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert got==expected
        med=list(map(statistics.median,times));ratio=med[1]/med[0];wins=sum(a>b for a,b in zip(*times))
        out.append(dict(rows=len(vectors),loops=loops,raw_ns=times,median_ns=med,ratio=ratio,wins=wins,peaks_bytes=peaks,scope='evidence only',eligible=ratio<=.9 and wins>=4 and peaks[1]<=1.1*peaks[0],output_hash=digest(expected)))
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()

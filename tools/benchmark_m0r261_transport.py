import json,statistics,time
from tools.experiment_m0r261_transport import capture,groups,pulses
from src.m0 import digest

def main():
    a,_=capture(2);b,_=capture(4);p=sorted(set(groups(a,2)[0])&set(groups(b,4)[0]));frames=b[:16];pairs=[]
    for i in range(5):
        row={};outputs={}
        for compiled in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();outputs[compiled]=pulses(frames,4,p,compiled=compiled);row[str(compiled)]=time.perf_counter_ns()-t
        assert outputs[False]==outputs[True];row['sha256']=digest(outputs[True]);pairs.append(row)
    print(json.dumps(dict(pairs=pairs,median_ratio=statistics.median(x['True']/x['False'] for x in pairs),wins=sum(x['True']<x['False'] for x in pairs),sources=len(p),frames=len(frames),memory_measured=False),indent=2))
if __name__=='__main__':main()

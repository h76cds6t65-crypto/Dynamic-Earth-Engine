"""Matched observation-only audit timing; no solver change."""
import json,time,statistics
from tools.experiment_m0r260_e005_e006 import trace

def main():
    pairs=[]
    for i in range(5):
        times={};results={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns();results[mode]=trace(4,retain=False,indexed=mode);times[str(mode)]=time.perf_counter_ns()-start
        assert results[False]==results[True];pairs.append(times)
    ratios=[r['True']/r['False'] for r in pairs]
    print(json.dumps(dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),wins=sum(r<1 for r in ratios),scope='audit membership index, not solver acceleration'),indent=2))
if __name__=='__main__':main()

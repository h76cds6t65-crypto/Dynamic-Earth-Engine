"""Immutable already verified plan-key preencoding only, never bypass state checks."""
import json,time,statistics,tracemalloc
from src import e048_delay_candidate as e,m0_v19 as r
from src.m0 import canonical
from tools.experiment_m0r252_e048 import STRATEGIES
from src.module_ingress_candidate import _hash
base=r.genesis(); raw=tuple({'opening':base,'strategies':s,'policy':'e048-two-owner-delay-v1'} for s in STRATEGIES)
# Workload: 300 immutable repeated plan digest requests, not 300 solver steps.
indices=tuple(i%3 for i in range(300))
def run(opt):
    keys=tuple(_hash(canonical(x)) for x in raw) if opt else None
    return tuple(keys[i] if opt else _hash(canonical(raw[i])) for i in indices)
if __name__=='__main__':
    expected=run(False);rows=[]
    for i in range(5):
        row={}
        for opt in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();out=run(opt);row[str(opt)]=time.perf_counter_ns()-t;assert out==expected
        rows.append(row)
    peaks=[]
    for opt in (False,True):
        tracemalloc.start();assert run(opt)==expected;peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[x['True']/x['False'] for x in rows];median=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    print(json.dumps(dict(rows=rows,median_ratio=median,wins=wins,peaks=peaks,requests=len(indices),adopt=median<=.9 and wins>=4 and peaks[1]<=1.1*peaks[0],scope='immutable digest diagnostic only; not integrated'),indent=2))

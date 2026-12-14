"""Compare actual raw workers and complete accepted traces; timings diagnostic only."""
import json,time
from src import m1_coast_durable as d
from src.m0 import digest,Rejected
from m1_coast_transport import Transport

def raised(f):
    s=d.c.genesis(f);s,_=d.c.change(s,5000);s,_=d.c.change(s,0);return s

def run():
    rows=[]
    for f in (1,2,4):
        opening=raised(f);s=opening;raw=[];trace=[];start=time.monotonic()
        for _ in range(5):
            raw.append(d.c.worker(s,1_000_000));s,r,k=d.c.step(s,1_000_000);trace.append((s,r,k))
        direct=time.monotonic()-start;s=opening;start=time.monotonic()
        with Transport() as t:
            for i in range(5):
                assert t.worker(s,1_000_000)==raw[i];s,r,k=d.c.step(s,1_000_000);assert (s,r,k)==trace[i]
            count=t.calls
        persistent=time.monotonic()-start
        rows.append(dict(factor=f,requests=count,one_shot_seconds=direct,persistent_seconds=persistent,raw_exact=True,trace_exact=True,trace_hash=digest(trace)))
    s=raised(1);v=next(x for x in s['cells'] if x['id']=='r0c2');v['q']=[300*v['water_ng']/(d.c.RHO*d.c.KG),0];before=digest(s);original=d.trial(s,1_000_000)
    with Transport():
        actual=d.trial(s,1_000_000);assert actual==original and digest(s)==before
    return dict(rows=rows,cfl_exact=True,accepted_ns=actual[3],rejected_ns=actual[4])
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))

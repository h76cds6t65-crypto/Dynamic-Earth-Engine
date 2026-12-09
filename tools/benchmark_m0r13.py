"""No-work envelope benchmark; includes checks in unconditional reference."""
import json,statistics,time
from src import ledger_envelope as e,m0_v18 as b
from src.m0 import digest
from tools.experiment_m0r02 import C

def run():
    samples=[]; fingerprints=[]
    for i in range(5):
        row={}
        for fast in ([False,True] if i%2==0 else [True,False]):
            s=b.genesis();before=digest(s);t=time.perf_counter_ns()
            for _ in range(1000):assert e.publish(s,None,[],C,b,has_proposals=False,fast=fast)==[]
            row[str(fast)]=(time.perf_counter_ns()-t)/1e6
            assert digest(s)==before;fingerprints.append(before)
        samples.append(row)
    assert len(set(fingerprints))==1
    return dict(scope='1000 no-proposal/no-due operations; five alternating samples; not full engine',samples_ms=samples,median_ms={k:statistics.median(x[k] for x in samples) for k in samples[0]},state_hash=fingerprints[0])
if __name__=='__main__':print(json.dumps(run(),indent=2))

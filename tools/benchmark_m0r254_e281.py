import json,tracemalloc
from time import perf_counter_ns
from statistics import median
from src import historical_precedence as h,e281_precedence_receipt as c
from tools.experiment_m0r254_e281 import GUIDE
s=h.load(GUIDE);work=c.KEYS*4
def run(cache):
    t=c.compiled(s) if cache else None
    return tuple(c.lookup(t,*k) if cache else c.resolve(s,*k) for k in work)
ref=run(False);assert run(True)==ref
samples=[]
for i in range(5):
    row={}
    for cache in ((False,True) if i%2==0 else (True,False)):
        st=perf_counter_ns();actual=run(cache);elapsed=perf_counter_ns()-st;assert actual==ref;row['cached' if cache else 'direct']=elapsed
    samples.append(row)
peaks={}
for cache in (False,True):
    tracemalloc.start();actual=run(cache);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert actual==ref;peaks['cached' if cache else 'direct']=peak
print(json.dumps(dict(requests=len(work),distinct=len(c.KEYS),samples_ns=samples,median_ratio=median(x['cached']/x['direct'] for x in samples),wins=sum(x['cached']<x['direct'] for x in samples),peaks=peaks,equal=True,scope='same verified snapshot; includes eager receipt compilation; evidence only'),indent=2))

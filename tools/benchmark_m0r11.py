"""Fresh verified archive per request vs one verified snapshot per batch."""
import json
from statistics import median
from time import perf_counter_ns
from src import historical_precedence as h
from tools.experiment_m0r11 import GUIDE
KEYS=tuple(sorted(h.RULES))

def run(reuse):
    start=perf_counter_ns(); s=h.load(GUIDE) if reuse else None
    rows=[(s if reuse else h.load(GUIDE)).resolve(*key) for key in KEYS]
    elapsed=(perf_counter_ns()-start)/1e6
    return elapsed,rows

def main():
    _,ref=run(True); samples=[]
    for i in range(5):
        row={}
        for reuse in ([False,True] if i%2==0 else [True,False]):
            elapsed,actual=run(reuse); assert actual==ref
            row['snapshot' if reuse else 'fresh_per_request']=elapsed
        samples.append(row)
    print(json.dumps({'scope':'21 decisions per batch, five alternating warm pairs; includes snapshot verification in both modes; immutable guide at fixed hash','samples_ms':samples,'median_ms':{k:median(r[k] for r in samples) for k in samples[0]},'equal_output':True},indent=2))
if __name__=='__main__':main()

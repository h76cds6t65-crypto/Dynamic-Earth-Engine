"""Paired microbenchmark, no overall engine speed inference."""
import copy,json,statistics,time
from src import road_natural as hyd,step_owners as o
from src.m0 import digest

def main():
    base=hyd.genesis(4);g=hyd.verify(base,0);end=g[-1]//2
    def run(kind):
        cases=[copy.deepcopy(base) for _ in range(30)];start=time.perf_counter_ns();receipts=[]
        for x in cases:
            if kind=='legacy':r=hyd.fixed_step(x,0,end,owned_coast=True)
            else:r=hyd.fixed_step(x,0,end,owned_coast=True,owned_step=True,cached=(kind=='cached'))
            receipts.append(r)
        return (time.perf_counter_ns()-start)/1e6,digest([cases,receipts])
    # Compare contract-key cache in isolation, with identical input and output.
    def contract_run(cached):
        start=time.perf_counter_ns()
        for _ in range(300):o._contracts(base,g,cached)
        return (time.perf_counter_ns()-start)/1e6
    rows=[];checks=[]
    for i in range(5):
        kinds=['legacy','cached'] if i%2==0 else ['cached','legacy'];d={k:run(k) for k in kinds};assert d['legacy'][1]==d['cached'][1]
        rows.append({k:v[0] for k,v in d.items()});order=[False,True] if i%2==0 else [True,False];checks.append({str(k):contract_run(k) for k in order})
    print(json.dumps(dict(fixed_step_samples_ms=rows,contract_samples_ms=checks,fixed_step_median_ms={k:statistics.median(x[k] for x in rows) for k in ('legacy','cached')},contract_median_ms={k:statistics.median(x[k] for x in checks) for k in ('False','True')},equal_output=True,scope='30 fixed steps at 20x20; 300 contract validations, no full-engine claim'),indent=2))
if __name__=='__main__':main()

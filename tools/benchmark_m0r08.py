"""Paired warm coast reconciliation cost; no full engine claim."""
from copy import deepcopy
from statistics import median
from time import perf_counter_ns
import json, importlib.util
from pathlib import Path
from src import road_natural as hyd, coast_owners as owned
from src.spatial import reconcile
from src.m0 import digest

def main():
    s=hyd.genesis(4);g=hyd.verify(s,0);rows=[]
    spec=importlib.util.spec_from_file_location('coast_initial',Path(__file__).resolve().parents[1]/'historical/m0r08-run01/coast_owners.py')
    first=importlib.util.module_from_spec(spec);spec.loader.exec_module(first)
    methods=[('legacy',reconcile),('initial',first.reconcile),('owned',owned.reconcile)]
    for i in range(5):
        result={}; hashes={}
        for name,fn in (methods if i%2==0 else list(reversed(methods))):
            cases=[deepcopy(s) for _ in range(40)]; t=perf_counter_ns()
            receipts=[fn(x,5000,g) for x in cases]; result[name+'_ms']=(perf_counter_ns()-t)/1e6
            hashes[name]=digest([cases,receipts])
        assert len(set(hashes.values()))==1;result['equal_hash']=hashes['legacy'];rows.append(result)
    print(json.dumps(dict(samples=rows,median_ms={k:median(r[k+'_ms'] for r in rows) for k in ('legacy','initial','owned')},scope='40 reconciliations on 20x20; input copies and output hash outside timing; additional validation not equal computational workload'),indent=2))
if __name__=='__main__':main()

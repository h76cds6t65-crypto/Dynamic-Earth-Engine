"""Paired same-host face-kernel timing; isolated from regression jobs."""
import importlib.util,json,statistics,time
from pathlib import Path
from src import partition_reference as current, road_natural as hyd
from src.m0 import digest
from tools.experiment_m0r06 import grids

def main():
    path=Path('historical/m0r10-parent/partition_reference.py')
    spec=importlib.util.spec_from_file_location('parent_partition_reference',path)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    args,paved=list(grids())[-1];expected=hyd.relax(*args,paved=paved)
    calls={'serial':lambda:hyd.relax(*args,paved=paved), 'parent_7x1':lambda:parent.relax(*args,paved=paved,partitions=7,workers=1), 'current_7x1':lambda:current.relax(*args,paved=paved,partitions=7,workers=1), 'current_7x4':lambda:current.relax(*args,paved=paved,partitions=7,workers=4)}
    for f in calls.values():assert f()==expected
    rows=[]
    for i in range(5):
        times={}
        for k in (calls if i%2==0 else reversed(calls)):
            start=time.perf_counter_ns()
            for _ in range(30): result=calls[k]()
            times[k]=(time.perf_counter_ns()-start)/1e6
            assert result==expected
        rows.append(times)
    print(json.dumps(dict(scope='20x20 seeded hydraulic face operator, 30 calls per sample, five alternating warm samples',digest=digest(expected),samples_ms=rows,median_ms={k:statistics.median(r[k] for r in rows) for k in calls}),indent=2))
if __name__=='__main__':main()

"""Warm bounded row proposal benchmark; no overall runtime performance claim."""
import json, platform, statistics, time
from unittest.mock import patch
from src import civil_partition as cp, road_villages as v
from src.m0 import canonical
import importlib.util
from pathlib import Path

def main():
    rows=v.genesis()['villages']; keys=rows.keys(); shares=dict.fromkeys(keys,1); caps=dict.fromkeys(keys,2); zeros=dict.fromkeys(keys,0)
    args=(rows,shares,caps,zeros,zeros,frozenset(),0,(2,1)); before=canonical(rows); original=cp._row; expected=canonical(cp.propose(*args));
    spec=importlib.util.spec_from_file_location("full_copy_candidate",Path(__file__).resolve().parents[1]/"historical/m0r20-parent/civil_partition_full_copy.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    full=module._row
    timings={'extra_full_copy':[],'narrow_copy':[],'threaded':[]}
    for i in range(5):
        for name in (('extra_full_copy','narrow_copy','threaded') if i%2==0 else ('threaded','narrow_copy','extra_full_copy')):
            policy=(2,2) if name=='threaded' else (2,1)
            with patch.object(cp,'_row',full if name=='extra_full_copy' else original):
                a=time.perf_counter_ns()
                for _ in range(200):
                    assert canonical(cp.propose(*args[:-1],policy))==expected
                timings[name].append((time.perf_counter_ns()-a)/200/1e6)
    assert canonical(rows)==before
    print(json.dumps(dict(samples_ms=timings,medians_ms={k:statistics.median(x) for k,x in timings.items()},iterations_per_sample=200,python=platform.python_version(),platform=platform.platform()),indent=2))
if __name__=='__main__':main()

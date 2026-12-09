"""Reproduce observation intake, diagnostic strip, and bounded cache comparison."""
import json,hashlib,statistics,time,platform
from pathlib import Path
from src import observation_intake as o

def main():
    rows=o.read_observations();cases=[o.strip(s,d,candidate=c) for s in (1000,500,250) for d in (160,320) for c in (False,True)]
    assert all(x['water_residual_ng']==0 and x['min_water_ng']>0 for x in cases)
    assert all(x['max_relative_error']<=1e-6 for x in cases if x['candidate'])
    pairs=[]
    def batch(cached):return [o.strip(250,160,candidate=True,cached=cached) for _ in range(100)]
    expected=batch(True);assert expected==batch(False)
    for i in range(5):
        pair={}
        for c in ([True,False] if i%2 else [False,True]):
            t=time.perf_counter_ns();result=batch(c);pair['cached_ms' if c else 'uncached_ms']=(time.perf_counter_ns()-t)/1e6;assert result==expected
        pairs.append(pair)
    output=dict(scope='measured intake plus separate synthetic one-step fully wet strip; not matched physical validation',python=platform.python_version(),observation_sha256=hashlib.sha256(o.DATA.read_bytes()).hexdigest(),observations=o.summary(rows),synthetic_reference_unit_width_m2_s=float(o.REFERENCE),dt_ns=o.DT,strip_cases=cases,benchmark=dict(pairs=pairs,uncached_median_ms=statistics.median(p['uncached_ms'] for p in pairs),cached_median_ms=statistics.median(p['cached_ms'] for p in pairs),repetitions_per_mode=100,exact=True))
    p=Path('evidence');(p/'M0R31-experiment.json').write_text(json.dumps(output,indent=2)+'\n');(p/'M0R31-observations.svg').write_text(o.render_observations(rows));print(json.dumps({k:v for k,v in output.items() if k!='strip_cases'},indent=2))
if __name__=='__main__':main()

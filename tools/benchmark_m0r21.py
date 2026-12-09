"""Measure clean-process launch configuration only; exact result required."""
import json, os, subprocess, sys, time, statistics
from pathlib import Path
root=Path(__file__).resolve().parents[1]
rows={'site':[], 'no_site':[]}; expected=None
for i in range(5):
    for mode in (('site','no_site') if i%2==0 else ('no_site','site')):
        cmd=[sys.executable,'-I','-B']+(['-S'] if mode=='no_site' else [])+[str(root/'tools/lc07_reproduce.py')]
        start=time.perf_counter_ns()
        p=subprocess.run(cmd,env={'PATH':os.defpath,'LC_ALL':'C'},capture_output=True,text=True,timeout=60,check=True)
        elapsed=(time.perf_counter_ns()-start)/1e6
        d=json.loads(p.stdout);assert not p.stderr and d['status']=='PASS'
        if expected is None:expected=d['result']
        assert d['result']==expected
        rows[mode].append(elapsed)
print(json.dumps({'samples_ms':rows,'median_ms':{k:statistics.median(v) for k,v in rows.items()},'scope':'fresh process launch plus small fixture; same host; not engine throughput'},indent=2))

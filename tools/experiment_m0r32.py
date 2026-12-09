from fractions import Fraction as F
from src.uniform_flow_reference import mass_ng,strip
import json, math, platform, statistics, time
from pathlib import Path
cases=[]
for h in (F(4,25),F(8,25)):
    for n in (F(3,200),F(3,100)):
        for dx in (F(1),F(1,2),F(1,4)):
            a=strip(dx,h,n); assert a==strip(dx,h,n,optimized=False)
            d=float(h); ref=d*(d/(1+2*d))**(2/3)*math.sqrt(.0005)/float(n)/256*1e15
            a.update(discharge_m3_s=a['face_mass_ng']*256/1e15,formula_error_ng=abs(a['face_mass_ng']-ref)); cases.append(a)
args=[(1,h,F(1,2000),n,F(1,256)) for h in (F(4,25),F(8,25)) for n in (F(3,200),F(3,100))]
for mode in (True,False): [mass_ng(*a,optimized=mode) for a in args]
trials={False:[],True:[]}
for i in range(5):
    outputs={}
    for mode in ((False,True) if i%2==0 else (True,False)):
        t=time.perf_counter_ns(); outputs[mode]=[mass_ng(*a,optimized=mode) for _ in range(100) for a in args]; trials[mode].append((time.perf_counter_ns()-t)/1e6)
    assert outputs[True]==outputs[False]
result=dict(python=platform.python_version(),platform=platform.platform(),cases=cases,benchmark={'repetitions_per_mode':400,'binary_ms':trials[False],'composed_ms':trials[True],'binary_median_ms':statistics.median(trials[False]),'composed_median_ms':statistics.median(trials[True])},scientific_status='PASS_BOUNDED_FORMULA_ONLY',field_status='NOT_RUN',activation='NOT_ACTIVATED')
Path('evidence/M0R32-experiment.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2)); print([(a['depth_m'],a['n'],a['discharge_m3_s'],a['formula_error_ng']) for a in cases if a['dx_m']=='1'])

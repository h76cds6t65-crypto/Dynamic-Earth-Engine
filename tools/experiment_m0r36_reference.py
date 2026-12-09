from dataclasses import asdict
import json
from src.swe_reference_candidate import Case,run,compare,ritter_cell_averages

def experiment():
    rows=[]
    for n in (100,200,400):
        c=Case(n); r=run(c); h,q=ritter_cell_averages(c)
        rows.append(dict(case=asdict(c),candidate=asdict(r),reference=dict(h_m=h,hu_m2_s=q),metrics=compare(c,r)))
    errors=[[r['metrics'][k] for r in rows] for k in ('depth_l1','discharge_l1')]
    screen=all(e[0]>e[1]>e[2] and e[2]<=.15 for e in errors) and all(abs(r['candidate']['volume_residual_m2'])<=1e-12 and abs(r['candidate']['momentum_residual_m3_s'])<=1e-12 and r['candidate']['min_depth_m']>=0 for r in rows)
    return dict(scope='offline analytic SWE preflight, not field or ANUGA',screen='PASS_BOUNDED' if screen else 'FAIL_BOUNDED',rows=rows)
if __name__=='__main__': print(json.dumps(experiment(),indent=2,allow_nan=False))

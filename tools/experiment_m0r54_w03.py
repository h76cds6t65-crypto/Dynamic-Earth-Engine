import json
from math import fsum,hypot
from src.swe_2d_candidate import run
from tools.experiment_m0r53_w03 import shear


def trial(n,scheme):
    u=shear(n); r=run(n,n,(0.,)*(n*n),u,10/n,10/n,.1,scheme=scheme)
    err=fsum(hypot(a[1]-b[1],a[2]-b[2]) for a,b in zip(u,r.states))/fsum(hypot(a[1],a[2]) for a in u)
    depth=fsum(abs(v[0]-1) for v in r.states)/(n*n)
    return dict(n=n,steps=r.steps,face_evals=2*n*n*r.steps*(2 if 'rk2' in scheme else 1),vector_l1=err,depth_mae=depth,min_h=r.min_h,residual=r.residual)


def screen(rows):
    return all(a['vector_l1']>b['vector_l1'] for a,b in zip(rows,rows[1:])) and rows[-1]['vector_l1']<=.02 and rows[-1]['depth_mae']<=.002 and all(r['min_h']>0 and max(map(abs,r['residual']))<=1e-10 for r in rows)


def experiment():
    cases={s:[trial(n,s) for n in (16,32,64)] for s in ('first','rk2','muscl','muscl_rk2')}
    return dict(cases=cases,pass_by_scheme={s:screen(v) for s,v in cases.items()},primary='muscl_rk2',screen='PASS_BOUNDED' if screen(cases['muscl_rk2']) else 'FAIL_BOUNDED')

if __name__=='__main__':
    print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))

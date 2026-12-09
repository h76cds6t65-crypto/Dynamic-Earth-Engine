"""Post-failure diagnostic, not a replacement acceptance criterion."""
import json
from math import fsum, hypot
from src.swe_2d_candidate import run
from tools.experiment_m0r53_w03 import shear


def diagnose(n):
    u=shear(n); r=run(n,n,(0.,)*(n*n),u,10/n,10/n,.1)
    # Project along exact tangent (.8,.6) and its perpendicular (-.6,.8).
    a=tuple(.8*x+.6*y-.5 for h,x,y in u)
    b=tuple(.8*x+.6*y-.5 for h,x,y in r.states)
    cross=tuple(-.6*x+.8*y for h,x,y in r.states)
    return dict(n=n,projection_retained=fsum(x*y for x,y in zip(a,b))/fsum(x*x for x in a),
                cross_mae=fsum(map(abs,cross))/(n*n), max_cross=max(map(abs,cross)),
                mean_along=fsum(v+.5 for v in b)/(n*n))

if __name__=='__main__':
    print(json.dumps(dict(status='POST_HOC_DIAGNOSTIC',rows=[diagnose(n) for n in (16,32,64)]),sort_keys=True,separators=(',',':'),allow_nan=False))

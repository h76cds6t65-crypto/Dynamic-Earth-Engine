import json
from math import sin,pi,fsum,hypot
from src.swe_2d_candidate import run


def shear(n):
    dx=10/n; a=3*pi/n; b=4*pi/n
    scale=sin(a)/a*sin(b)/b
    return tuple((1.,.4*f,.3*f) for j in range(n) for i in range(n)
                 for f in (1+.2*scale*sin(2*pi*(3*(i+.5)-4*(j+.5))/n),))


def trial(n):
    u=shear(n); r=run(n,n,(0.,)*(n*n),u,10/n,10/n,.1)
    error=fsum(hypot(a[1]-b[1],a[2]-b[2]) for a,b in zip(u,r.states))/fsum(hypot(a[1],a[2]) for a in u)
    depth=fsum(abs(v[0]-1) for v in r.states)/(n*n)
    return dict(n=n,steps=r.steps,vector_l1=error,depth_mae=depth,min_h=r.min_h,residual=r.residual,bed_impulse=r.bed_impulse)


def experiment():
    rows=[trial(n) for n in (16,32,64)]
    ok=all(a['vector_l1']>b['vector_l1'] for a,b in zip(rows,rows[1:])) and rows[-1]['vector_l1']<=.02 and rows[-1]['depth_mae']<=.002 and all(r['min_h']>=0 and max(map(abs,r['residual']))<=1e-10 for r in rows)
    return dict(rows=rows,screen='PASS_BOUNDED' if ok else 'FAIL_BOUNDED')

if __name__=='__main__':
    print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))

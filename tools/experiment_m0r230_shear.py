import json
from math import sin, cos, pi, hypot, fsum, atan2
from statistics import median
from time import perf_counter
import tracemalloc
from src.translating_shear_reference import reference, L, A
from src.swe_2d_candidate import run

KS=((1,2),(2,-1))

def quadrature(n,k,sign,t,i,j):
    x,y=k; u,v=sign*.3,-sign*.1; norm=hypot(x,y); m=128
    f=A*fsum(sin(2*pi*(x*(i+(a+.5)/m)/n+y*(j+(b+.5)/m)/n-(x*u+y*v)*t/L)) for a in range(m) for b in range(m))/(m*m)
    return 1.,u+y/norm*f,v-x/norm*f

def metrics(n,k,sign,scheme,t=.3):
    initial=reference(n,k,sign,0); exact=reference(n,k,sign,t)
    r=run(n,n,(0.,)*(n*n),initial,L/n,L/n,t,cfl=.2,scheme=scheme)
    x,y=k; u,v=sign*.3,-sign*.1; norm=hypot(x,y)
    err=fsum(hypot(a[1]-b[1],a[2]-b[2]) for a,b in zip(r.states,exact))/fsum(hypot(a[1]-u,a[2]-v) for a in exact)
    phases=[2*pi*((x*i+y*j+.5*(x+y))/n-(x*u+y*v)*t/L) for j in range(n) for i in range(n)]
    proj=[((a[1]-u)*y-(a[2]-v)*x)/norm for a in r.states]
    s=2*fsum(p*sin(f) for p,f in zip(proj,phases))/(n*n); c=2*fsum(p*cos(f) for p,f in zip(proj,phases))/(n*n)
    a,b=pi*x/n,pi*y/n; expected=A*sin(a)/a*sin(b)/b
    return dict(n=n,steps=r.steps,vector_l1=err,depth_mae=fsum(abs(a[0]-1) for a in r.states)/(n*n),amplitude_ratio=hypot(s,c)/expected,phase_rad=atan2(c,s),min_h=r.min_h,residual=r.residual)

def science(small=False):
    q=[]; rows=[]
    for k in KS:
        for sign in (-1,1):
            ref=reference(16,k,sign,.3)
            for i,j in ((0,0),(7,4),(15,15)):
                q.append(max(abs(a-b) for a,b in zip(ref[j*16+i],quadrature(16,k,sign,.3,i,j))))
            for scheme in ('first','muscl_rk2'):
                runs=[metrics(n,k,sign,scheme,.03 if small else .3) for n in ((8,16,32) if small else (16,32,64))]
                passed=all(a['vector_l1']>b['vector_l1'] for a,b in zip(runs,runs[1:])) and runs[-1]['vector_l1']<=.15 and runs[-1]['depth_mae']<=.002 and all(a['min_h']>0 and max(map(abs,a['residual']))<=1e-10 for a in runs)
                rows.append(dict(k=k,sign=sign,scheme=scheme,runs=runs,passed=passed))
    return dict(small=small,quadrature_max=max(q),quadrature_pass=max(q)<=2e-5,rows=rows)

def cost():
    def work(c):return tuple(reference(64,k,s,.3,cached=c) for k in KS for s in (-1,1))
    assert work(False)==work(True)
    pairs=[]
    for i in range(5):
        times={}
        for c in (False,True) if i%2==0 else (True,False):
            start=perf_counter();work(c);times[c]=perf_counter()-start
        pairs.append([times[False],times[True]])
    peaks=[]
    for c in (False,True):
        tracemalloc.start();work(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[b/a for a,b in pairs]
    return dict(pairs=pairs,median_ratio=median(ratios),wins=sum(x<1 for x in ratios),peaks=peaks,adopt=median(ratios)<=.95 and sum(x<1 for x in ratios)>=4)

if __name__=='__main__':
    import sys
    print(json.dumps(cost() if '--cost' in sys.argv else science("--small" in sys.argv),sort_keys=True,allow_nan=False))

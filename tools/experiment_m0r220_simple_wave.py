"""Offline characteristic reference; fixed-step wrapper of existing SWE stages."""
from math import sin, cos, pi, fsum, isfinite
from statistics import median
from time import perf_counter_ns
import json, sys, tracemalloc
from src.swe_2d_candidate import step, speeds
G=9.81; K=2*pi; C0=1.; T=.125
# 8-point Gauss-Legendre on [-1,1]
GX=(.1834346424956498,.5255324099163290,.7966664774136267,.9602898564975363)
GW=(.3626837833783620,.3137066458778873,.2223810344533745,.1012285362903763)
def valid(a,t):
    if not isfinite(a) or not isfinite(t) or abs(a)>=C0 or t<0 or 3*abs(a)*K*t>=1: raise ValueError('outside smooth domain')
def c(x,a): return C0+a*sin(K*x)
def inverse(x,t,a):
    valid(a,t)
    if t==0: return x
    lo=x-(C0+3*abs(a))*t; hi=x-(C0-3*abs(a))*t
    for _ in range(56):
        m=(lo+hi)/2
        if m+(3*c(m,a)-2*C0)*t<x: lo=m
        else: hi=m
    return (lo+hi)/2
def point(x,t,a):
    v=c(inverse(x,t,a),a); h=v*v/G
    return h,2*h*(v-C0)
def prim(x,t,a):
    z=K*x; s=sin(z); co=cos(z); v=c(x,a)
    i1=-co/K; i2=x/2-sin(2*z)/(4*K); i3=(-co+co**3/3)/K
    p2=C0*C0*x+2*C0*a*i1+a*a*i2
    p3=C0**3*x+3*C0*C0*a*i1+3*C0*a*a*i2+a**3*i3
    return (p2+t*v**3)/G, 2*(p3-C0*p2+3*t*(v**4/4-C0*v**3/3))/G
def averages(n,t,a,shared=False):
    valid(a,t)
    if type(n) is not int or n<2: raise ValueError('grid')
    def edge(i):return prim(inverse(i/n,t,a),t,a)
    es=[edge(i) for i in range(n+1)] if shared else None
    out=[]
    for i in range(n):
        l,r=(es[i],es[i+1]) if shared else (edge(i),edge(i+1))
        out.append(tuple((y-x)*n for x,y in zip(l,r)))
    return tuple(out)
def newton(x,t,a):
    valid(a,t); y=x-C0*t
    for _ in range(24):
        f=y+(3*c(y,a)-2*C0)*t-x
        y-=f/(1+3*t*a*K*cos(K*y))
    assert abs(y+(3*c(y,a)-2*C0)*t-x)<=1e-13
    assert abs(y-inverse(x,t,a))<=1e-13
    v=c(y,a); h=v*v/G
    return h,2*h*(v-C0)
def gauss(n,t,a):
    return tuple(tuple(fsum(w*newton((i+.5+sgn*x/2)/n,t,a)[k]/2 for x,w in zip(GX,GW) for sgn in (-1,1)) for k in range(2)) for i in range(n))
def flux(v):h,q=v;return q,q*q/h+.5*G*h*h
def reference_checks(a):
    dif=max(abs(x-y) for p,q in zip(averages(24,T,a),gauss(24,T,a)) for x,y in zip(p,q)); d=1e-5; pde=0.
    for i in range(16):
        x=(i+.3)/16;t=T/2
        up,um=point(x,t+d,a),point(x,t-d,a);fp,fm=flux(point(x+d,t,a)),flux(point(x-d,t,a))
        pde=max(pde,*[abs((up[k]-um[k]+fp[k]-fm[k])/(2*d)) for k in range(2)])
    mass=max(abs(fsum(v[k] for v in averages(24,T,a))/24-fsum(v[k] for v in averages(24,0,a))/24) for k in range(2))
    assert dif<=2e-10 and pde<=1e-7 and mass<=1e-12,(dif,pde,mass)
    return dict(quadrature_max=dif,pde_max=pde,integral_residual=mass)
def integrate(n,count,a):
    ini=tuple((h,q,0.) for h,q in averages(n,0,a))*2; u=ini; bed=(0.,)*(2*n); dx=1/n; dy=.5; dt=T/count; cs=[]; low=min(v[0] for v in u); maxledger=0.
    init=tuple(fsum(v[k] for v in ini)*dx*dy for k in range(3))
    for _ in range(count):
        old=u
        v,b=step(n,2,bed,u,dx,dy,dt,G,muscl=True,strict=True,courant_log=cs)
        w,b2=step(n,2,bed,v,dx,dy,dt,G,muscl=True,strict=True,courant_log=cs)
        assert b==b2==(0.,0.)
        u=tuple(tuple(.5*(x+y) for x,y in zip(p,q)) for p,q in zip(old,w))
        for stage in (v,w,u):
            low=min(low,min(z[0] for z in stage)); assert low>0
            for z in stage:speeds(z,G)
            maxledger=max(maxledger,*[abs(fsum(z[k] for z in stage)*dx*dy-init[k]) for k in range(3)])
        assert u[:n]==u[n:]
    assert maxledger<=1e-11 and max(cs)<=.5
    return dict(n=n,steps=count,min_h=low,max_cfl=max(cs),max_ledger=maxledger,final=u[:n])
def errors(u,ref):
    return tuple(fsum(abs(p[k]-q[k]) for p,q in zip(u,ref))/fsum(abs(q[k]) for q in ref) for k in range(2))
def experiment():
    out=[]
    for a in (.1,-.1):
        checks=reference_checks(a); sp=[]; te=[]
        for n in (24,48,96):
            r=integrate(n,96,a);r['error']=errors(r['final'],averages(n,T,a));sp.append(r)
        fine=integrate(48,384,a)
        for nsteps in (24,48,96):
            r=integrate(48,nsteps,a);r['error']=errors(r['final'],fine['final']);r['continuum']=errors(r['final'],averages(48,T,a));te.append(r)
        spatial=[all(sp[i]['error'][k]>sp[i+1]['error'][k] for i in range(2)) and sp[-1]['error'][k]<=(.02,.05)[k] for k in range(2)]
        temporal=[all(te[i]['error'][k]>=2*te[i+1]['error'][k]>0 for i in range(2)) and te[-1]['error'][k]<=.01 for k in range(2)]
        out.append(dict(amplitude=a,reference=checks,spatial=sp,temporal=te,temporal_reference=fine,spatial_pass=spatial,temporal_pass=temporal))
    return out
def cost():
    def work(shared):return tuple(averages(96,t,a,shared) for a in (.1,-.1) for t in (0,T/2,T))
    assert work(False)==work(True); pairs=[]
    for i in range(5):
        d={}
        for b in (False,True) if i%2==0 else (True,False):
            t=perf_counter_ns();r=work(b);d[str(b)]=perf_counter_ns()-t
        pairs.append(d)
    peaks=[]
    for b in (False,True):
        tracemalloc.start();r=work(b);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratio=median(d['True']/d['False'] for d in pairs);wins=sum(d['True']<d['False'] for d in pairs)
    return dict(pairs=pairs,median_ratio=ratio,wins=wins,peak_bytes=peaks,pass_screen=ratio<=.95 and wins>=4)
if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else experiment(),sort_keys=True,indent=2))

"""Independent separating-state vacuum reference and unchanged W04 stages."""
import json, sys, math, time, statistics, tracemalloc
from src.swe_2d_candidate import step, speeds
from src.swe_stage_retry import retry_pair
from src.swe_wetdry_limits import diagnostics
G=9.81; H=1/G; T=.04

def point(x,t):
    s=1 if x>=0 else -1
    if t==0: return H,s*3*H
    z=abs(x)/t
    if z<=1: return 0.,0.
    c=min(1.,(z-1)/3); h=c*c/G
    return h,s*h*(1+2*c)

def positive_integral(a,b,t):
    if not 0<=a<=b or t<0: raise ValueError('interval')
    if not t: return H*(b-a),3*H*(b-a)
    l=max(a,t); r=min(b,4*t); h=q=0.
    if r>l:
        c,d=(l/t-1)/3,(r/t-1)/3
        h=t/G*(d**3-c**3); q=h+1.5*t/G*(d**4-c**4)
    w=max(0.,b-max(a,4*t))
    return h+H*w,q+3*H*w

def integral(a,b,t):
    if b<=0:
        h,q=positive_integral(-b,-a,t);return h,-q
    if a>=0:return positive_integral(a,b,t)
    h,q=positive_integral(0,-a,t);j,k=positive_integral(0,b,t)
    return h+j,k-q

def averages(n,t,width=1.,mirror=False):
    dx=width/n
    def at(i):return tuple(v/dx for v in integral(i*dx-width/2,(i+1)*dx-width/2,t))
    if mirror:
        if n%2:raise ValueError('even grid')
        right=tuple(at(i) for i in range(n//2,n))
        return tuple((h,-q) for h,q in reversed(right))+right
    return tuple(at(i) for i in range(n))

def checks():
    err=0.; pde=0.; sym=0.
    for i in range(128):
        a=i/128-.5;b=(i+1)/128-.5
        cuts=sorted({a,b,*[v for v in (-4*T,-T,0.,T,4*T) if a<v<b]})
        pieces=[((l+r)/2,(r-l)/2) for l,r in zip(cuts,cuts[1:])]
        g=tuple(math.fsum(d*point(m+s*d/math.sqrt(3),T)[k] for m,d in pieces for s in (-1,1)) for k in range(2))
        err=max(err,*[abs(x-y) for x,y in zip(g,integral(a,b,T))])
    def flux(x,t):
        h,q=point(x,t);return q,q*q/h+G*h*h/2 if h else 0.
    d=1e-7
    for s in (-1,1):
        for z in (1.25,2.,3.,3.75,5.):
            x=s*z*T; a,b=point(x,T+d),point(x,T-d);c,e=flux(x+d,T),flux(x-d,T)
            pde=max(pde,*[abs((a[k]-b[k]+c[k]-e[k])/(2*d)) for k in (0,1)])
            h,q=point(x,T);j,k=point(-x,T);sym=max(sym,abs(h-j),abs(q+k))
    assert err<1e-14 and pde<1e-7 and sym==0
    assert point(T,T)==(0.,0.) and point(4*T,T)==(H,3*H)
    return dict(quadrature=err,pde=pde,symmetry=sym)

def run(n,width=1.):
    dx=width/n;dy=.5;bed=(0.,)*(2*n)
    u=tuple((h,q,0.) for h,q in averages(n,0,width))*2
    init=tuple(math.fsum(v[k] for v in u)*dx*dy for k in range(3));t=0.;history=[]; ledger=0.;low=H; maxc=0.;caps=0;rejections=0
    while t<T:
        rate=max(speeds(v,G)[0] for v in u)/dx+max(speeds(v,G)[1] for v in u)/dy
        dt=min(T-t,.1/rate);old=u;log=[];stage_states=[]
        def stage(state,delta,a,c):
            out,imp=step(n,2,bed,state,dx,dy,delta,G,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=c)
            stage_states.append(out);return out,imp
        u,imp,dt,a,hmin=retry_pair(old,dt,stage,log)
        assert imp==(0.,0.) and t+dt>t and len(history)<10000
        for st in (*stage_states[-2:],u):
            diagnostics(st);assert st[:n]==st[n:]
            ledger=max(ledger,*[abs(math.fsum(v[k] for v in st)*dx*dy-init[k]) for k in range(3)])
        low=min(low,hmin);maxc=max(maxc,*log[-1][2]);caps+=sum(v[1] for v in a);rejections+=len(log)-1
        t+=dt;history.append(dict(t=t,dt=dt,retry=log,audit=a))
    assert low>=0 and ledger<=1e-11 and maxc<=.5
    ids=[i for i in range(n) if abs((i+.5)*dx-width/2)<.25]
    core=tuple(u[i][:2] for i in ids);fullref=averages(n,T,width);ref=tuple(fullref[i] for i in ids)
    errors=norm(core,ref)
    return dict(n=n,width=width,steps=len(history),history=history,core=core,ref=ref,errors=errors,ledger=ledger,min_h=low,max_cfl=maxc,caps=caps,rejections=rejections,threshold_dry_width=dx*sum(v[0]<=1e-4*H for v in core),exact_dry=sum(v[0]==0 for v in core))

def norm(u,r):return tuple(math.fsum(abs(a[k]-b[k]) for a,b in zip(u,r))/math.fsum(abs(b[k]) for b in r) for k in (0,1))
def experiment():
    c=checks();runs=[run(n) for n in (32,64,128)];double=run(256,2.)
    spatial=[all(runs[i]['errors'][k]>runs[i+1]['errors'][k] for i in range(2)) and runs[-1]['errors'][k]<=(.15,.20)[k] for k in (0,1)]
    boundary=norm(double['core'],runs[-1]['core'])
    return dict(reference=c,runs=runs,double=double,spatial_pass=spatial,boundary_difference=boundary,boundary_pass=max(boundary)<=1e-6)

def cost():
    def work(m):return tuple(averages(1024,t,mirror=m) for t in (0,T/4,T/2,T))
    assert work(False)==work(True);pairs=[]
    for i in range(5):
        a={}
        for m in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();r=work(m);a[str(m)]=time.perf_counter_ns()-t
        pairs.append(a)
    peaks=[]
    for m in (False,True):
        tracemalloc.start();r=work(m);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratio=statistics.median(p['True']/p['False'] for p in pairs);wins=sum(p['True']<p['False'] for p in pairs)
    return dict(pairs=pairs,median_ratio=ratio,wins=wins,peak_bytes=peaks,pass_screen=ratio<=.95 and wins>=4)
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else experiment(),sort_keys=True,indent=2))

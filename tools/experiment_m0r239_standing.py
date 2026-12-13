import json, sys, tracemalloc
from math import fsum, hypot, cos, sin, pi
from time import perf_counter
from statistics import median
from src.standing_wave_reference import reference,cached_phases,L,H,G,C
from src.swe_2d_candidate import step
KS=((1,0),(1,1)); T=.2

def error(a,b,eps):
    return fsum(abs(x[0]-y[0])+hypot(x[1]-y[1],x[2]-y[2])/C for x,y in zip(a,b))/(len(a)*eps)

def run(n,k,eps,m,scheme):
    init=reference(n,k,0,eps); u=init; bed=(0.,)*(n*n); dt=T/m; dx=L/n; cs=[]; low=1.
    for _ in range(m):
        v,_=step(n,n,bed,u,dx,dx,dt,G,strict=True,courant_log=cs)
        low=min(low,min(x[0] for x in v))
        if scheme=='rk2':
            w,_=step(n,n,bed,v,dx,dx,dt,G,strict=True,courant_log=cs); low=min(low,min(x[0] for x in w)); v=tuple(tuple(.5*(a+b) for a,b in zip(x,y)) for x,y in zip(u,w))
        u=v
    res=tuple((fsum(x[i] for x in u)-fsum(x[i] for x in init))*dx*dx for i in range(3))
    assert low>0 and max(cs)<=.5 and max(map(abs,res))<=1e-10
    return dict(n=n,k=k,eps=eps,steps=m,scheme=scheme,low=low,cfl=max(cs),residual=res,continuum=error(u,reference(n,k,T,eps),eps),semi=error(u,reference(n,k,T,eps,'semi'),eps),discrete=error(u,reference(n,k,T,eps,'discrete',m,scheme),eps),states=u)

def dec(a): return all(x>y for x,y in zip(a,a[1:]))
def science():
    q=[]; rows=[]; spatial=[]; time=[]; linear=[]
    for k in KS:
        ref=reference(8,k,T,.001)
        for i,j in ((0,0),(4,2),(7,7)):
            v=fsum(cos(2*pi*(k[0]*(i+(a+.5)/64)+k[1]*(j+(b+.5)/64))/8) for a in range(64) for b in range(64))/4096
            q.append(abs((ref[j*8+i][0]-H)/.001-v*cos(C*hypot(*k)*2*pi/L*T)))
        semi=[error(reference(n,k,T,1e-5,'semi'),reference(n,k,T,1e-5),1e-5) for n in (8,16,32)]
        for scheme in ('first','rk2'):
            ss=[run(n,k,1e-5,16,scheme) for n in (8,16,32)]; rows+=ss; a=[r['continuum'] for r in ss]; spatial.append(dict(k=k,scheme=scheme,semi=semi,actual=a,passed=dec(semi) and semi[-1]<=.2 and dec(a) and a[-1]<=.2))
            tt=[run(16,k,1e-7,m,scheme) for m in (8,16,32)]; rows+=tt; a=[r['semi'] for r in tt]; time.append(dict(k=k,scheme=scheme,errors=a,passed=dec(a) and min(x/y for x,y in zip(a,a[1:]))>=1.5 and a[-1]<=.02))
            ll=[run(16,k,e,16,scheme) for e in (1e-2,1e-3,1e-4)]; rows+=ll; a=[r['discrete'] for r in ll]; linear.append(dict(k=k,scheme=scheme,errors=a,passed=dec(a) and a[-1]<=.002))
    return dict(quadrature_max=max(q),quadrature_pass=max(q)<=.001,spatial=spatial,time=time,linear=linear,runs=rows)

def cost():
    def work(c): return tuple(reference(32,k,t,.0001,cached=c) for k in KS for t in [i*.01 for i in range(24)])
    cached_phases.cache_clear(); assert work(False)==work(True)
    pairs=[]
    for i in range(5):
        times={}
        for c in ((False,True) if i%2==0 else (True,False)):
            cached_phases.cache_clear(); start=perf_counter();work(c);times[c]=perf_counter()-start
        pairs.append([times[False],times[True]])
    peaks=[]
    for c in (False,True):
        cached_phases.cache_clear();tracemalloc.start();work(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[b/a for a,b in pairs];return dict(pairs=pairs,median_ratio=median(ratios),wins=sum(r<1 for r in ratios),peaks=peaks,adopt=median(ratios)<=.95 and sum(r<1 for r in ratios)>=4 and peaks[1]<=1.05*peaks[0])
if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,allow_nan=False))

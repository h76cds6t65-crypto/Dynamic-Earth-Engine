"""Independent exact radial resistance oracle; unchanged M134 evolution."""
from fractions import Fraction as F
from bisect import bisect_right
from math import pi, fsum
import json, random, statistics, sys, time
from src.interior_heat_candidate import evolve


def resistance(a,b,k):
    return (1/a-1/b)/k


def validate(r,k,t):
    if len(r)!=len(k)+1 or not k or len(t)!=2 or any(type(x) is not int for x in [*r,*k,*t]):
        raise ValueError('integer synthetic declaration')
    if r[0]<1 or any(b<=a for a,b in zip(r,r[1:])) or any(not 1<=x<=1000 for x in k) or any(not 0<=x<=10000 for x in t):
        raise ValueError('domain')
    return tuple(map(F,r)),tuple(map(F,k)),tuple(map(F,t))


def reference(r,k,t,points,*,prefix=True):
    r,k,t=validate(r,k,t)
    segments=[resistance(a,b,c) for a,b,c in zip(r,r[1:],k)]
    total=sum(segments,F(0)); delta=(t[0]-t[1])/total
    accum=[F(0)]
    if prefix:
        for s in segments:accum.append(accum[-1]+s)
    values=[]
    for x in points:
        x=F(x)
        if not r[0]<=x<=r[-1]:raise ValueError('query outside shell')
        if prefix:
            i=min(bisect_right(r,x)-1,len(k)-1)
            part=accum[i]+resistance(r[i],x,k[i])
        else:
            part=sum((resistance(a,min(b,x),c) for a,b,c in zip(r,r[1:],k) if a<x),F(0))
        values.append(t[0]-delta*part)
    return delta,values


def fixtures():
    yield [100,140,200],[2,40],[450,280]
    yield [100,125,170,200],[30,1,15],[280,450]
    yield [100,120,200],[1,100],[300,300]
    # 1000:1 is within the integer reference declaration; native permits 0.01 but not used here.
    yield [100,110,190,200],[1,1000,1],[900,200]
    rng=random.Random(189)
    for _ in range(30):
        n=rng.randint(2,5); r=[rng.randint(20,100)]
        for i in range(n):r.append(r[-1]+rng.randint(8,60))
        yield r,[rng.randint(1,1000) for i in range(n)],[rng.randint(200,900),rng.randint(200,900)]


def one(r,k,t,n):
    edges=[F(r[0])]; ks=[]; caps=[]
    for a,b,c in zip(r,r[1:],k):
        edges.extend(F(a)+F(b-a)*i/n for i in range(1,n+1));ks.extend([c]*n);caps.extend([1000+100*c]*n)
    mid=[(a+b)/2 for a,b in zip(edges,edges[1:])]
    qstar,exact=reference(r,k,t,mid);q=4*pi*float(qstar)
    assert (qstar,exact)==reference(r,k,t,mid,prefix=False)
    _,interfaces=reference(r,k,t,edges)
    # Independent half-shell conductance bound for each cell: actual face G is <= half-shell G.
    bounds=[]
    for a,b,m,c,cv in zip(edges,edges[1:],mid,ks,caps):
        cap=float(F(4,3)*(b**3-a**3)*cv)
        g=1/resistance(a,m,F(c))+1/resistance(m,b,F(c))
        bounds.append(cap/float(g))
    dt=min(1,.05*min(bounds)); init=list(map(float,exact)); ed=list(map(float,edges)); args=(ed,ks,caps,init,[0]*len(ks),t,dt,20)
    v=evolve(*args,cached=True); assert v==evolve(*args,cached=False)
    scale=max(abs(q),1); ts=max(*t,1); initial=max(v['initial_j'],1)
    drift=flux=iface=step=0.; sign=True; prev=init
    for s in v['steps']:
        temp=s['temperature_k']; f=s['flux_w']; drift=max(drift,max(abs(a-b)/ts for a,b in zip(temp,init)))
        flux=max(flux,max(abs(a-q)/scale for a in f))
        # M134 receipt temperatures are AFTER the step, whereas flux is from BEFORE it.
        # Reconstruct with prior centers and signed flux, for both sides of each face.
        for i in range(len(mid)):
            before=prev[i]
            left=before+f[i]*float(resistance(edges[i],mid[i],F(ks[i])))/(4*pi)
            right=before-f[i+1]*float(resistance(mid[i],edges[i+1],F(ks[i])))/(4*pi)
            iface=max(iface,abs(left-float(interfaces[i]))/ts,abs(right-float(interfaces[i+1]))/ts)
        prev=temp
        step=max(step,abs(s['residual_j'])/initial)
        sign=sign and all((x*q>=0 if q else abs(x)<=1e-10) for x in f)
    cumulative=abs(v['residual_j'])/initial
    # Preserve actual receipts and exact analytical face values for independent reinspection.
    return dict(layers=r,k=k,boundary=t,cells_per_layer=n,heat_rate_w=q,face_reference_k=[str(x) for x in interfaces],flux_density_w_m2=[q/(4*pi*float(x*x)) for x in edges],drift=drift,flux_error=flux,interface_error=iface,step_residual=step,cumulative_residual=cumulative,sign=sign,receipt=v)


def science():
    results=[one(r,k,t,n) for r,k,t in fixtures() for n in (1,2,4,8)]
    fields=('drift','flux_error','interface_error','step_residual','cumulative_residual')
    maxima={f:max(x[f] for x in results) for f in fields}
    assert all(x['sign'] for x in results)
    assert maxima['drift']<=1e-12 and maxima['flux_error']<=1e-10 and maxima['interface_error']<=1e-10 and maxima['step_residual']<=1e-12 and maxima['cumulative_residual']<=1e-12,maxima
    return dict(cases=results,maxima=maxima)


def cost():
    r=list(range(100,357)); k=[1+i%100 for i in range(256)]; t=[450,280]; points=[F(2*x+1,2) for x in r[:-1]]
    expected=reference(r,k,t,points,prefix=False);assert expected==reference(r,k,t,points,prefix=True)
    rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns()
            for _ in range(10):reference(r,k,t,points,prefix=mode)
            row[str(mode)]=time.perf_counter_ns()-start
        rows.append(row)
    ratios=[x['True']/x['False'] for x in rows]; med=statistics.median(ratios); wins=sum(x<1 for x in ratios)
    return dict(pairs_ns=rows,median_ratio=med,faster_pairs=wins,adopted=med<=.90 and wins>=4,calls_per_side=10,queries_per_call=256)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))

"""Independent heterogeneous transient references, unchanged M134 solver."""
import json, math, statistics, sys, time, gc, tracemalloc
from fractions import Fraction as F
from src.interior_heat_candidate import evolve


def cap(a,b,c): return 4*math.pi*float(F(1,3)*(F(b)**3-F(a)**3)*c)
def resistance(a,b,k): return float((1/F(a)-1/F(b))/k)/(4*math.pi)
def closed(k,cv,init):
    r=[100,125,150]; c=[cap(a,b,x) for a,b,x in zip(r,r[1:],cv)]
    g=1/(resistance(F(225,2),125,k[0])+resistance(125,F(275,2),k[1]))
    lam=g*sum(1/x for x in c); mean=math.fsum(x*y for x,y in zip(c,init))/sum(c)
    duration=.5/lam; rows=[]
    for n in (4,8,16,32):
        dt=duration/n; v=evolve(r,k,cv,init,[0,0],[None,None],dt,n)
        exact=[mean+(x-mean)*math.exp(-.5) for x in init]
        err=max(abs(x-y) for x,y in zip(exact,v['steps'][-1]['temperature_k']))
        disc=max(abs(x-(mean+(y-mean)*(1-dt*lam)**n)) for x,y in zip(v['steps'][-1]['temperature_k'],init))
        prev=init; local=0
        for row in v['steps']:
            f=row['flux_w']; t=row['temperature_k']; expected=g*(prev[0]-prev[1]); scale=max(abs(expected*dt),1)
            local=max(local,abs(f[1]-expected)*dt/scale,*[abs(c[i]*(t[i]-prev[i])-sign*dt*expected)/scale for i,sign in enumerate((-1,1))]);prev=t
        rows.append(dict(n=n,error_k=err,discrete_error_k=disc,local_exchange_error=local,receipt=v))
    errors=[r['error_k'] for r in rows]
    assert all(a>b for a,b in zip(errors,errors[1:])),errors
    assert errors[-1]/errors[0]<.14 and max(x['discrete_error_k'] for x in rows)<1e-9 and max(x['local_exchange_error'] for x in rows)<1e-10
    return dict(k=k,cv=cv,initial=init,duration=duration,rows=rows)


def spatial(r,k,cv,n):
    edges=[100+50*i/n for i in range(2*n+1)]; mids=[(a+b)/2 for a,b in zip(edges,edges[1:])]
    ks=[k[0]]*n+[k[1]]*n; cs=[cv[0]]*n+[cv[1]]*n
    return edges,mids,ks,cs


def shape(x,k):
    # Interface at r=150 is a node. k*A constant, so T and k*dT/dr continuous.
    return 5000*min(k)/k[0 if x<=150 else 1]*math.sin(math.pi*(x-100)/50)/x


def reference(points,k,cv,times,*,cached=False):
    lam=k[0]/cv[0]*(math.pi/50)**2
    shapes=[shape(x,k) for x in points] if cached else None
    return [[300+s*math.exp(-lam*t) for s in (shapes if cached else [shape(x,k) for x in points])] for t in times]


def continuum(k,cv):
    # Same diffusivity both sides; homogeneous Dirichlet and a continuous interface flux.
    assert k[0]*cv[1]==k[1]*cv[0]
    duration=.15/(k[0]/cv[0]*(math.pi/50)**2); rows=[]
    for n in (4,8,16,32):
        edges,mids,ks,cs=spatial(None,k,cv,n); initial=reference(mids,k,cv,[0])[0]
        # independent conservative step bound, each half-face resistance <= conductance bound
        limit=min(cap(a,b,c)/(1/resistance(a,m,z)+1/resistance(m,b,z)) for a,m,b,z,c in zip(edges,mids,edges[1:],ks,cs))
        steps=math.ceil(duration/(.15*limit)); dt=duration/steps
        v=evolve(edges,ks,cs,initial,[0]*len(ks),[300,300],dt,steps)
        exact=reference(mids,k,cv,[duration])[0]; err=max(abs(x-y) for x,y in zip(exact,v['steps'][-1]['temperature_k']))
        # Analytic interface heat rate at r=150 (derivative of sin term at node).
        q=4*math.pi*150*5000*min(k)*(math.pi/50)
        prev=initial; maxflux=0; balance=0
        leftcap=[cap(a,b,c) for a,b,c in zip(edges,edges[1:],cs)]
        for i,row in enumerate(v['steps']):
            f=row['flux_w']; t=row['temperature_k']; exactq=q*math.exp(-.15*i/steps)
            maxflux=max(maxflux,abs(f[n]-exactq)/q)
            delta=math.fsum(leftcap[j]*(t[j]-prev[j]) for j in range(n)); expected=dt*(f[0]-f[n]);balance=max(balance,abs(delta-expected)/max(v['initial_j'],1)); prev=t
        rows.append(dict(n=n,steps=steps,error_k=err,interface_flux_rel=maxflux,left_energy_rel=balance,cumulative_rel=abs(v['residual_j'])/v['initial_j'],receipt=v))
    return dict(k=k,cv=cv,duration=duration,rows=rows,spatial_pass=all(a['error_k']>b['error_k'] for a,b in zip(rows,rows[1:])) and rows[-1]['error_k']<.2*rows[0]['error_k'],flux_pass=all(a['interface_flux_rel']>b['interface_flux_rel'] for a,b in zip(rows,rows[1:])) and rows[-1]['interface_flux_rel']<.05)


def science():
    c=[closed(k,cv,t) for k,cv in [([1,40],[1000,3000]),([80,2],[3000,1000]),([1,1000],[1000,8000])] for t in ([400,250],[250,400])]
    s=[continuum(k,cv) for k,cv in [([1,10],[1000,10000]),([10,1],[10000,1000]),([1,100],[1000,100000])]]
    assert max(max(r['left_energy_rel'],r['cumulative_rel']) for x in s for r in x['rows'])<=1e-12
    return dict(closed=c,continuum=s)


def cost():
    pts=[100+100*i/255 for i in range(256)];times=[i*12.5 for i in range(256)];k=[1,10];cv=[1000,10000]
    expected=reference(pts,k,cv,times); assert expected==reference(pts,k,cv,times,cached=True)
    rows=[];peaks={}
    for i in range(5):
        row={}
        for mode in ((False,True) if i%2==0 else (True,False)):
            gc.collect(); t=time.perf_counter_ns();got=reference(pts,k,cv,times,cached=mode);row[str(mode)]=time.perf_counter_ns()-t;assert got==expected;del got
        rows.append(row)
    for mode in (False,True):
        gc.collect();tracemalloc.start();got=reference(pts,k,cv,times,cached=mode);peaks[str(mode)]=tracemalloc.get_traced_memory()[1];tracemalloc.stop();assert got==expected;del got
    ratios=[r['True']/r['False'] for r in rows];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(pairs_ns=rows,peak_bytes=peaks,median_ratio=med,wins=wins,adopt=med<=.95 and wins>=4 and peaks['True']<=1.05*peaks['False'])

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

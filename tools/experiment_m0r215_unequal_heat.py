"""Independent first eigenmode for spherical two-material unequal diffusivity."""
import math as m
import json,sys,time,statistics,gc,tracemalloc
from tools.experiment_m0r207_transient import cap,resistance
from src.interior_heat_candidate import evolve

R=150.; L=50.

def mode(k,cv):
    al,ar=[a/b for a,b in zip(k,cv)]
    if al==ar: raise ValueError('distinct diffusivities required')
    ratio=m.sqrt(al/ar)
    def fun(x):
        y=x*ratio
        return k[0]*x/m.tan(x)/L+k[1]*y/m.tan(y)/L+(k[1]-k[0])/R
    lo=1e-10; hi=min(m.pi,m.pi/ratio)*(1-1e-12)
    assert fun(lo)>0>fun(hi)
    for _ in range(100):
        x=(lo+hi)/2
        if fun(x)>0:lo=x
        else:hi=x
    x=(lo+hi)/2; a=x/L; b=x*ratio/L
    A=3000.; B=A*m.sin(a*L)/m.sin(b*L)
    lam=al*a*a
    return a,b,A,B,lam

def shape(r,p):
    a,b,A,B,_=p
    return (A*m.sin(a*(r-100)) if r<=R else B*m.sin(b*(200-r)))/r

def rate(r,k,p,i):
    a,b,A,B,_=p
    u,du=(A*m.sin(a*(r-100)),A*a*m.cos(a*(r-100))) if i==0 else (B*m.sin(b*(200-r)),-B*b*m.cos(b*(200-r)))
    return -4*m.pi*k[i]*(r*du-u)

def reference(points,p,times,sign=1,*,fast=False):
    shapes=[sign*shape(r,p) for r in points]; lam=p[-1]
    if fast:return [[300+s*f for s in shapes] for t in times for f in [m.exp(-lam*t)]]
    return [[300+s*m.exp(-lam*t) for s in shapes] for t in times]

def independent(k,cv,p):
    a,b,A,B,lam=p
    # Direct determinant of interface equations, avoiding cotangent representation.
    s,t=m.sin(a*L),m.sin(b*L)
    f=k[0]*(a*m.cos(a*L)-s/R); g=k[1]*(-b*m.cos(b*L)-t/R)
    det=abs(s*g-t*f)/max(abs(s*g),abs(t*f),1e-30)
    ql,qr=rate(R,k,p,0),rate(R,k,p,1)
    # Integral of r*u over each layer, exact primitive in local coordinate.
    def integ(w,start,direction):return start*(1-m.cos(w*L))/w+direction*(m.sin(w*L)/w**2-L*m.cos(w*L)/w)
    E=4*m.pi*(cv[0]*A*integ(a,100,1)+cv[1]*B*integ(b,200,-1))
    bal=abs(-lam*E-(rate(100,k,p,0)-rate(200,k,p,1)))/max(lam*E,1)
    assert abs(s*A-t*B)<1e-10 and det<1e-10 and abs(ql-qr)/max(abs(ql),1)<1e-10 and bal<1e-10
    assert abs(k[1]/cv[1]*b*b-lam)/lam<1e-12
    return dict(determinant=det,energy_balance=bal,interface_rate=ql,interface_right=qr)

def case(k,cv,sign):
    p=mode(k,cv); check=independent(k,cv,p); duration=.1/p[-1]; rows=[]
    for n in (4,8,16,32):
        e=[100+50*i/n for i in range(2*n+1)]; mid=[(a+b)/2 for a,b in zip(e,e[1:])]; ks=[k[0]]*n+[k[1]]*n; cs=[cv[0]]*n+[cv[1]]*n
        initial=reference(mid,p,[0],sign)[0]
        limit=min(cap(a,b,c)/(1/resistance(a,x,z)+1/resistance(x,b,z)) for a,x,b,z,c in zip(e,mid,e[1:],ks,cs))
        steps=m.ceil(duration/(.12*limit)); dt=duration/steps
        v=evolve(e,ks,cs,initial,[0]*len(mid),[300,300],dt,steps)
        exact=reference(mid,p,[duration],sign)[0]; error=max(abs(x-y) for x,y in zip(exact,v['steps'][-1]['temperature_k']))
        q=sign*check['interface_rate']; flux=max(abs(row['flux_w'][n]-q*m.exp(-p[-1]*i*dt))/abs(q) for i,row in enumerate(v['steps']))
        caps=[cap(a,b,c) for a,b,c in zip(e,e[1:],cs)]; prev=initial; closure=0.
        for row in v['steps']:
            t=row['temperature_k']; f=row['flux_w']; delta=m.fsum(c*(b-a) for c,a,b in zip(caps[:n],prev[:n],t[:n])); closure=max(closure,abs(delta-dt*(f[0]-f[n]))/v['initial_j']);prev=t
        rows.append(dict(n=n,steps=steps,error_k=error,flux_rel=flux,left_energy_rel=closure,cumulative_rel=abs(v['residual_j'])/v['initial_j'],receipt=v))
    es=[r['error_k'] for r in rows]; fs=[r['flux_rel'] for r in rows]
    return dict(k=k,cv=cv,sign=sign,mode=p,independent=check,duration=duration,rows=rows,temperature_pass=all(a>b for a,b in zip(es,es[1:])) and es[-1]/es[0]<=.2,flux_pass=all(a>b for a,b in zip(fs,fs[1:])) and fs[-1]<=.05,ledger_pass=max(max(r['left_energy_rel'],r['cumulative_rel']) for r in rows)<=1e-12)

def science():return [case(k,c,s) for k,c in [([1,4],[1000,2000]),([4,1],[2000,1000]),([1,10],[1000,2000]),([2,1],[1000,4000])] for s in (-1,1)]

def cost():
    p=mode([1,4],[1000,2000]);pts=[100+100*i/255 for i in range(256)];ts=[i*10 for i in range(256)];want=reference(pts,p,ts); rows=[];peaks={}
    for i in range(5):
        r={}
        for mode_ in ([False,True] if i%2==0 else [True,False]):
            gc.collect();t=time.perf_counter_ns();got=reference(pts,p,ts,fast=mode_);r[str(mode_)]=time.perf_counter_ns()-t;assert got==want;del got
        rows.append(r)
    for mode_ in (False,True):
        gc.collect();tracemalloc.start();got=reference(pts,p,ts,fast=mode_);peaks[str(mode_)]=tracemalloc.get_traced_memory()[1];tracemalloc.stop();assert got==want;del got
    rs=[r['True']/r['False'] for r in rows]; med=statistics.median(rs);wins=sum(x<1 for x in rs)
    return dict(pairs_ns=rows,peak_bytes=peaks,median_ratio=med,wins=wins,adopt=med<=.95 and wins>=4 and peaks['True']<=1.05*peaks['False'])
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

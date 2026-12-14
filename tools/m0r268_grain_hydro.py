"""Offline class-wise suspended sediment on original hydrostatic face flux."""
from math import exp, expm1, sqrt, fsum, sin, cos, pi, isfinite
from functools import lru_cache
import json, sys, time, statistics, tracemalloc
from src.swe_topography_candidate import face
from src.swe_reference_candidate import physical
G=9.81
D=(.000063,.000125,.00025,.0005,.001)
W=tuple(1.65*G*d*d/(18e-6+sqrt(.75*1.65*G*d**3)) for d in D)
TC=tuple(.045*1650*G*d for d in D)

def need(x,m):
    if not x:raise ValueError(m)

def coeff(a,b,dt):
    k=a+b;f=-expm1(-k*dt)/k if k else 0.
    return a*f,b*f

def shear(h,q,n):return 1000*G*n*n*(q/h)**2/h**(1/3) if h else 0.

def friction(h,q,n,dt):return q/(1+dt*G*n*n*abs(q)/h**(7/3)) if h else 0.

def transfer(V,S,moves):
    # Destination -1 denotes an open export. Use opening water and suspension only.
    N=len(V);K=len(S[0]);need(len(S)==N and all(isfinite(v) and v>=0 for v in V),'volume')
    need(all(len(s)==K and all(isfinite(x) and x>=0 for x in s) and (v>0 or not any(s)) for v,s in zip(V,S)),'stock')
    out=[[] for _ in V];dv=[[] for _ in V];ds=[[[] for _ in range(K)] for _ in V];export=[[] for _ in range(K)];seen=set()
    for a,b,w in moves:
        need(0<=a<N and -1<=b<N and a!=b and isfinite(w) and w>0 and V[a]>0,'move')
        key=tuple(sorted((a,b)));need(key not in seen,'duplicate');seen.add(key)
        out[a].append(w);dv[a].append(-w)
        if b>=0:dv[b].append(w)
        for k,x in enumerate(S[a]):
            m=x*(w/V[a]);ds[a][k].append(-m)
            (ds[b][k] if b>=0 else export[k]).append(m)
    need(all(fsum(w)<=v for w,v in zip(out,V)),'opening overdraw')
    v=tuple(x+fsum(d) for x,d in zip(V,dv));s=tuple(tuple(x+fsum(d) for x,d in zip(row,delta)) for row,delta in zip(S,ds))
    need(all(x>=0 for x in v) and all(x>=0 for r in s for x in r),'post stock')
    return v,s,tuple(fsum(x) for x in export)

def run(n,kind,cap=.005,cached=True):
    need(n>=2 and cap>0 and isfinite(cap),'parameters')
    L=4.;dx=L/n;T=.5 if kind in ('advect','friction') else .4
    periodic=kind in ('advect','friction');rough=0. if kind=='advect' else .025
    z=[0. if periodic else .125*(i%4) for i in range(n)]
    H=[.5 if periodic else 1. if kind=='rest' or i<n//2 else .6 for i in range(n)]
    h=tuple(a-b for a,b in zip(H,z));q=tuple(x*(.4 if kind=='advect' else .8 if kind=='friction' else 0.) for x in h)
    def sine(i,t):
        a=2*pi*(i*dx-.4*t)/L;b=a+2*pi*dx/L
        return .01*(1+.5*(cos(a)-cos(b))/(b-a))
    S=tuple(tuple(dx*(sine(i,0) if kind=='advect' else .003*(1+(i%3)/2)) for _ in D) for i in range(n))
    B=tuple(tuple(dx*.02 for _ in D) for _ in range(n));init=tuple(fsum(b[k]+s[k] for b,s in zip(B,S)) for k in range(5));v0=fsum(h)*dx;p0=fsum(q)*dx
    cache=lru_cache(maxsize=256)(coeff);get=cache if cached else coeff
    time_s=0.;steps=faces=0;imp=[0.,0.,0.];res=[0.,0.,0.];eros=[0]*5;depos=[0]*5;max_tau=0.;nonzero_moves=0;drift=0.;h0=h;peak_q=0.
    def exchange(B,S,h,q,dt):
        nonlocal max_tau
        bb=[];ss=[]
        for b,s,d,p in zip(B,S,h,q):
            tau=shear(d,p,rough);max_tau=max(max_tau,tau)
            x=[];y=[]
            for k,(v,m) in enumerate(zip(b,s)):
                if not d:nb,ns=v+m,0.
                else:
                    a=.1*max(0.,tau/TC[k]-1);rate=W[k]/d;f,e=get(a,rate,dt);nb=v-v*f+m*e;ns=m-m*e+v*f
                need(nb>=0 and ns>=0,'exchange stock');eros[k]+=int(ns>m);depos[k]+=int(ns<m);x.append(nb);y.append(ns)
            bb.append(tuple(x));ss.append(tuple(y))
        return tuple(bb),tuple(ss)
    while time_s<T:
        u=tuple(zip(h,q));speed=max(physical(*v,G)[2] for v in u);dt=min(T-time_s,cap,.2*dx/speed) if speed else min(T-time_s,cap)
        need(dt>0 and time_s+dt>time_s and steps<100000,'clock')
        B,S=exchange(B,S,h,q,dt/2)
        F=[face(u[-1],u[0],z[-1],z[0],G) if periodic else face((h[0],-q[0]),u[0],z[0],z[0],G)]
        F.extend(face(u[i],u[i+1],z[i],z[i+1],G) for i in range(n-1));F.append(F[0] if periodic else face(u[-1],(h[-1],-q[-1]),z[-1],z[-1],G));faces+=n if periodic else n+1
        if not periodic:need(F[0][0]==F[-1][0]==0.,'wall')
        moves=[]
        for i in range(0 if periodic else 1,n):
            m=F[i][0]*dt;l=(i-1)%n;r=i
            if m:moves.append((l,r,m) if m>0 else (r,l,-m))
        nonzero_moves+=len(moves);v,S,out=transfer(tuple(x*dx for x in h),S,moves);need(not any(out),'closed')
        hn=tuple(x/dx for x in v);qn=tuple(q[i]+dt/dx*(F[i][2]-F[i+1][1]) for i in range(n));qr=tuple(friction(d,p,rough,dt) for d,p in zip(hn,qn))
        for x,y in zip(hn,qr):physical(x,y,G)
        imp[0]+=0. if periodic else dt*(F[0][2]-F[-1][1]);imp[1]+=dt*fsum(r-l for _,l,r in (F[:-1] if periodic else F[1:-1]));imp[2]+=fsum(y-x for x,y in zip(qn,qr))*dx
        B,S=exchange(B,S,hn,qr,dt/2);h,q=hn,qr;time_s+=dt;steps+=1
        r=(abs(fsum(h)*dx-v0),abs(fsum(q)*dx-p0-fsum(imp)),max(abs(fsum(b[k]+s[k] for b,s in zip(B,S))-init[k]) for k in range(5)))
        res=[max(x,y) for x,y in zip(res,r)];need(max(res)<=1e-10,'ledger')
        drift=max(drift,max(abs(x-y) for x,y in zip(h,h0)));peak_q=max(peak_q,max(map(abs,q)))
    err=[]
    if kind=='advect':
        for k,w in enumerate(W):
            ref=[dx*sine(i,T)*exp(-w*T/.5) for i in range(n)];err.append(fsum(abs(s[k]-x) for s,x in zip(S,ref))/fsum(ref))
    if kind=='friction':need(max(abs(x-friction(.5,.4,rough,T)) for x in q)<=1e-12,'friction analytic')
    if kind=='rest':
        need(max(drift,peak_q)<=1e-12 and not any(eros),'rest')
        need(max(abs(s[k]-dx*.003*(1+(i%3)/2)*exp(-W[k]*T/h0[i])) for i,s in enumerate(S) for k in range(5))<=1e-12,'rest settling')
    if kind=='dynamic':need(sum(eros)>0 and sum(depos)>0 and nonzero_moves>0 and imp[2]!=0.,'active coupling')
    return dict(kind=kind,n=n,cap=cap,steps=steps,faces=faces,moves=nonzero_moves,res=res,imp=imp,eros=eros,depos=depos,max_tau=max_tau,err=err,drift=drift,peak_q=peak_q,h=h,q=q,B=B,S=S)

def science():
    old=(.0032541438352681955,.01105907783823699,.031840486844610195,.07104963526271746,.12627836618496305)
    need(max(abs(a-b) for a,b in zip(W,old))<1e-15,'prior coefficient')
    rows=[run(n,'advect') for n in (32,64,128,256)]
    need(all(all(y<x for x,y in zip(a['err'],b['err'])) for a,b in zip(rows,rows[1:])),'refinement')
    rows+= [run(32,'friction'),run(32,'rest'),run(32,'dynamic'),run(32,'dynamic',.0025),run(64,'dynamic')]
    V=(2.,0.,1.);S=((.2,.6),(0.,0.),(.4,.1));v,s,e=transfer(V,S,[(0,1,2.),(2,-1,1.)]);need(v==(0.,2.,0.) and s==((0.,0.),(.2,.6),(0.,0.)) and e==(.4,.1),'drain export')
    rejects=0
    for f in (lambda:transfer(V,S,[(0,1,2.),(1,2,1.)]),lambda:transfer(V,S,[(0,1,3.)]),lambda:transfer(V,((.2,.6),(1.,0.),(.4,.1)),[]),lambda:run(32,'rest',0)):
        try:f()
        except ValueError:rejects+=1
    need(rejects==4 and V==(2.,0.,1.),'reject')
    return dict(W=W,TC=TC,rows=rows,rejects=rejects,drain=[v,s,e])

def cost():
    pairs=[];peaks=[]
    for i in range(5):
        t={};r={}
        for c in ([False,True] if i%2==0 else [True,False]):
            a=time.perf_counter_ns();r[c]=run(128,'advect',cached=c);t[c]=time.perf_counter_ns()-a
        need(r[False]==r[True],'cache equality');pairs.append([t[False],t[True]])
    for c in (False,True):
        tracemalloc.start();run(128,'advect',cached=c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs=pairs,peaks=peaks,ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

"""Fixed-bed joint gross sediment budgets on original hydrostatic fluxes."""
from math import fsum, exp, expm1, sqrt, isfinite
import hashlib,json,statistics,sys,time,tracemalloc
from src.swe_topography_candidate import face
from src.swe_reference_candidate import physical
from tools.m0r268_grain_hydro import D,W,TC,G,shear,friction,need
K=len(D)

def pay(stock,requests):
    need(isfinite(stock) and stock>=0 and all(isfinite(x) and x>=0 for x in requests),'budget')
    demand=fsum(requests);scale=stock/demand if demand>stock else 1.
    rem=stock;paid=[]
    for x in requests:
        y=min(rem,x*scale);rem-=y;paid.append(y)
    return rem,paid,demand>stock

def capacity(tau,k):
    d=D[k]
    return 2650*3.97*max(0.,abs(tau)/(1650*G*d)-.0495)**1.5*sqrt(1.65*G*d**3) if k>=3 else 0.

def exchange(A,B,S,h,q,F,dx,dt,rough,target,cached):
    N=len(A);need(all(x>0 for x in h),'wet fixture')
    tau0=[shear(x,y,rough)*(1 if y>=0 else -1) for x,y in zip(h,q)] if cached else None
    def tau(i):return tau0[i] if cached else shear(h[i],q[i],rough)*(1 if q[i]>=0 else -1)
    ar=[[] for _ in A];sr=[[] for _ in A]
    for i in range(N):
        for k in range(K):
            e=A[i][k]*(-expm1(-.1*max(0.,abs(tau(i))/TC[k]-1)*dt))
            d=S[i][k]*(-expm1(-W[k]/h[i]*dt))
            ar[i].append((k,'E',i,e));sr[i].append((k,'D',i,d))
    for i in range(1,N):
        t=(tau(i-1)+tau(i))/2;a,b=(i-1,i) if t>=0 else (i,i-1);m=fsum(A[a])
        if m:
            for k in (3,4):ar[a].append((k,'B',b,dt*capacity(t,k)*A[a][k]/m))
        w=dt*F[i][0];a,b=(i-1,i) if w>=0 else (i,i-1)
        for k in range(K):sr[a].append((k,'T',b,abs(w)*S[a][k]/(h[a]*dx)))
    ra=[list(x) for x in A];rs=[list(x) for x in S];bb=[list(x) for x in B];ia=[[0.]*K for _ in A];ss=[[0.]*K for _ in A]
    gross={x:[0.]*K for x in ('E','D','B','T','fill','bury')};limits=[0,0];comp=0;receipts=[]
    for i in range(N):
        for p,rows,rem in ((0,ar[i],ra),(1,sr[i],rs)):
            for k in range(K):
                r=[x for x in rows if x[0]==k];rest,paid,limited=pay(rem[i][k],[x[3] for x in r]);rem[i][k]=rest;limits[p]+=limited
                comp+=int(p==0 and limited and any(x[1]=='E' and x[3]>0 for x in r) and any(x[1]=='B' and x[3]>0 for x in r))
                for (_,kind,j,requested),m in zip(r,paid):
                    (ss if kind in ('E','T') else ia)[j][k]+=m;gross[kind][k]+=m;receipts.append((i,k,kind,j,requested,m))
    for i in range(N):
        ra[i]=[a+b for a,b in zip(ra[i],ia[i])];rs[i]=[a+b for a,b in zip(rs[i],ss[i])]
        m=fsum(ra[i]);b=fsum(bb[i]);delta=target[i]-m
        if delta>0 and b:
            f=min(1.,delta/b)
            for k in range(K):x=bb[i][k]*f;bb[i][k]-=x;ra[i][k]+=x;gross['fill'][k]+=x
        elif delta<0 and m:
            f=min(1.,-delta/m)
            for k in range(K):x=ra[i][k]*f;ra[i][k]-=x;bb[i][k]+=x;gross['bury'][k]+=x
        need(abs(fsum(ra[i])-min(target[i],fsum(ra[i])+fsum(bb[i])))<=1e-10,'active target')
    need(all(isfinite(x) and x>=0 for rows in (ra,rs,bb) for r in rows for x in r),'stock')
    return ra,bb,rs,gross,limits,comp,receipts

def run(n,kind,cap=.005,cached=True):
    dx=4/n;T=.1 if kind=='thin' else .4;rough=.025
    z=[.125*(i%4) for i in range(n)];h=[(1. if kind=='rest' or i<n//2 else .6)-v for i,v in enumerate(z)];q=[v*(.8 if kind=='thin' else 0.) for v in h]
    A=[[dx*(.0001 if kind=='thin' else .02)]*K for _ in h];B=[[dx*.04]*K for _ in h];S=[[dx*.003*(1+i%3/2)]*K for i in range(n)];target=[fsum(a) for a in A]
    def stock():return [fsum(A[i][k]+B[i][k]+S[i][k] for i in range(n)) for k in range(K)]
    init=stock();v0=fsum(h)*dx;p0=fsum(q)*dx;h0=h[:];S0=[r[:] for r in S];t=0.;steps=faces=comp=count=0;lim=[0,0];imp=[0.,0.,0.];res=[0.,0.,0.];gross={x:[0.]*K for x in ('E','D','B','T','fill','bury')};digest=hashlib.sha256();drift=peak=0.
    while t<T:
        u=list(zip(h,q));speed=max(physical(*x,G)[2] for x in u);dt=min(T-t,cap,.2*dx/speed) if speed else min(T-t,cap)
        need(dt>0 and t+dt>t,'clock')
        F=[face((h[0],-q[0]),u[0],z[0],z[0],G)]+[face(u[i],u[i+1],z[i],z[i+1],G) for i in range(n-1)]+[face(u[-1],(h[-1],-q[-1]),z[-1],z[-1],G)]
        need(F[0][0]==F[-1][0]==0.,'wall')
        hn=[h[i]+dt/dx*(F[i][0]-F[i+1][0]) for i in range(n)];qn=[q[i]+dt/dx*(F[i][2]-F[i+1][1]) for i in range(n)];need(min(hn)>0,'wet')
        for i in range(n):need(dt*(max(0.,-F[i][0])+max(0.,F[i+1][0]))<=h[i]*dx,'water opening')
        A,B,S,g,l,c,r=exchange(A,B,S,h,q,F,dx,dt,rough,target,cached)
        qr=[friction(a,b,rough,dt) for a,b in zip(hn,qn)]
        for x,y in zip(hn,qr):physical(x,y,G)
        imp[0]+=dt*(F[0][2]-F[-1][1]);imp[1]+=dt*fsum(p-l for _,l,p in F[1:-1]);imp[2]+=dx*fsum(y-x for x,y in zip(qn,qr))
        h,q=hn,qr;t+=dt;steps+=1;faces+=len(F);comp+=c;count+=len(r);lim=[x+y for x,y in zip(lim,l)]
        for k in gross:gross[k]=[x+y for x,y in zip(gross[k],g[k])]
        e=[abs(fsum(h)*dx-v0),abs(fsum(q)*dx-p0-fsum(imp)),max(abs(x-y) for x,y in zip(stock(),init))];res=[max(x,y) for x,y in zip(res,e)];need(max(res)<=1e-10,'ledger')
        drift=max(drift,max(abs(x-y) for x,y in zip(h,h0)));peak=max(peak,max(map(abs,q)));digest.update(repr((t,h,q,A,B,S,r)).encode())
    err=None
    if kind=='rest':
        err=max(abs(s[k]-S0[i][k]*exp(-W[k]*T/h0[i])) for i,s in enumerate(S) for k in range(K));need(max(err,drift,peak)<=1e-12 and not any(gross['E']+gross['B']),'rest analytic')
    else:need(all(x>0 for x in gross['E']) and sum(gross['B'])>0 and sum(gross['D'])>0,'active physics')
    if kind=='thin':need(comp>0,'competition not exercised')
    need(gross['B'][:3]==[0.]*3,'fine bedload disabled')
    return dict(n=n,kind=kind,cap=cap,steps=steps,faces=faces,competition=comp,receipts=count,limits=lim,res=res,imp=imp,gross=gross,analytic=err,trace=digest.hexdigest(),h=h,q=q,A=A,B=B,S=S)

def science():
    r,p,l=pay(10.,[8.,8.]);need(r==0 and p==[5.,5.] and l,'hand')
    need(pay(0.,[3.])==(0.,[0.],True),'no credit')
    rows=[run(32,'rest'),run(32,'dynamic'),run(32,'dynamic',.0025),run(64,'dynamic'),run(32,'thin')]
    for x in rows:need(x==run(x['n'],x['kind'],x['cap'],False),'cache equality')
    a,b=rows[1:3];err=[fsum(abs(x-y) for x,y in zip(a[k],b[k]))/max(1e-30,fsum(abs(x) for x in b[k])) for k in ('h','q')]
    sed=[fsum(abs(x[k]-y[k]) for x,y in zip(a['S'],b['S']))/fsum(x[k] for x in b['S']) for k in range(K)]
    def summary(x):return {k:v for k,v in x.items() if k not in ('h','q','A','B','S')}
    return dict(rows=[summary(x) for x in rows],sensitivity=err+sed,controls=2)

def cost():
    pairs=[];peaks=[]
    for i in range(5):
        t={};r={}
        for c in ([False,True] if i%2==0 else [True,False]):
            a=time.perf_counter_ns();r[c]=run(64,'dynamic',cached=c);t[c]=time.perf_counter_ns()-a
        need(r[False]==r[True],'cost equality');pairs.append([t[False],t[True]])
    for c in (False,True):tracemalloc.start();run(64,'dynamic',cached=c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs=pairs,peaks=peaks,ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

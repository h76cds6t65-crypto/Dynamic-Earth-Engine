"""Offline layered Exner bridge: paid joint sediment receipts, saturated local pores."""
from math import fsum, exp, isfinite
import json, sys, time, statistics, tracemalloc
from tools.m0r268_joint_hydro import exchange, face, physical, friction, need, G, W, K
R=(2650.,2650.,2650.,2700.,3000.)
PHI=(.25,.4,.5)
WEIGHTS=tuple(tuple((1/r,1/r/(1-p)) for r in R) for p in PHI)
EPS=1e-10

def mass(stack):return fsum(x for _,m in stack for x in m)
def bins(stack):return [fsum(m[k] for _,m in stack) for k in range(K)]
def geometry(stack,cached):
    if cached:
        s=fsum(x*WEIGHTS[p][k][0] for p,m in stack for k,x in enumerate(m))
        b=fsum(x*WEIGHTS[p][k][1] for p,m in stack for k,x in enumerate(m))
    else:
        s=fsum(x/R[k] for p,m in stack for k,x in enumerate(m))
        b=fsum(fsum(x/R[k] for k,x in enumerate(m))/(1-PHI[p]) for p,m in stack)
    return s,b-s,b

def split(l,n):
    p,m=l;v=fsum(m);need(0<n<=v,'split')
    if n==v:return l,None
    x=tuple(a*(n/v) for a in m);y=tuple(a-b for a,b in zip(m,x))
    return (p,x),(p,y)

def layered(A,B,withdraw,deposit,target,cached):
    old=geometry(A+B,cached);opening=bins(A);need(all(0<=v<=x+EPS for v,x in zip(withdraw,opening)),'opening bed')
    rem=list(withdraw);a=[];removed=[]
    for p,m in A:
        x=tuple(min(v,r) for v,r in zip(m,rem));rem=[r-v for r,v in zip(rem,x)];y=tuple(v-w for v,w in zip(m,x))
        if any(x):removed.append((p,x))
        if any(y):a.append((p,y))
    need(max(rem)<=1e-14,'unpaid receipt')
    incoming=[(1,tuple(deposit))] if any(deposit) else []
    a=incoming+a;b=list(B);mid=geometry(a+b,cached)
    for j,(x,y,z) in enumerate(zip(old,geometry(removed,cached),geometry(incoming,cached))):need(abs(mid[j]-(x-y+z))<=EPS,'geometry delta')
    while b and target-mass(a)>1e-14:
        l=b.pop(0);x,y=split(l,min(target-mass(a),mass([l])));a.append(x)
        if y:b.insert(0,y)
    while mass(a)-target>1e-14:
        l=a.pop();n=min(mass([l]),mass(a)+mass([l])-target);keep=mass([l])-n
        if keep>0:x,y=split(l,keep);a.append(x);b.insert(0,y)
        else:b.insert(0,l)
    new=geometry(a+b,cached)
    need(max(abs(x-y) for x,y in zip(mid,new))<=EPS,'reclassification volume')
    need(all(abs(x-y+w-d)<=EPS for x,y,w,d in zip(bins(a+b),bins(A+B),withdraw,deposit)),'layer class ledger')
    need(abs(mass(a)-min(target,mass(a+b)))<=EPS,'active target')
    return a,b,new

def pore(h,q,dx,delta):
    v=h*dx;need(v-delta>0,'insufficient surface water')
    impulse=-max(0.,delta)*q/h
    return (v-delta)/dx,q+impulse/dx,impulse

def run(n,kind,cap=.005,moving=True,cached=True):
    dx=4/n;T=cap if kind=='one' else .1 if kind=='thin' else .4;rough=.025
    z0=[0. if kind in ('one','rest') else .125*(i%4) for i in range(n)];z=z0[:]
    h=[(1. if kind in ('one','rest') or i<n//2 else .6)-v for i,v in enumerate(z)];q=[v*(.8 if kind=='thin' else 0.) for v in h]
    A=[[(1,tuple([dx*(.0001 if kind=='thin' else .02)]*K))] for _ in h]
    B=[[(0,tuple([dx*.02]*K)),(2,tuple([dx*.02]*K))] for _ in h]
    S=[[dx*.003*(1 if kind in ('one','rest') else 1+i%3/2)]*K for i in range(n)]
    targets=[mass(a) for a in A];geo=[geometry(a+b,cached) for a,b in zip(A,B)];base=[v-g[2]/dx for v,g in zip(z,geo)];p0=[g[1] for g in geo];pores=p0[:]
    def stock():return [fsum(bins(A[i]+B[i])[k]+S[i][k] for i in range(n)) for k in range(K)]
    init=stock();v0=fsum(h)*dx+fsum(pores);m0=fsum(q)*dx;t=0.;steps=faces=receipts=comp=0;imp=[0.]*4;res=[0.]*3;rise=fall=0.;peak=0.;max_packets=0
    while t<T:
        u=list(zip(h,q));speed=max(physical(*v,G)[2] for v in u);dt=min(T-t,cap,.2*dx/speed)
        need(dt>0 and t+dt>t,'clock')
        F=[face((h[0],-q[0]),u[0],z[0],z[0],G)]+[face(u[i],u[i+1],z[i],z[i+1],G) for i in range(n-1)]+[face(u[-1],(h[-1],-q[-1]),z[-1],z[-1],G)]
        need(F[0][0]==F[-1][0]==0.,'wall')
        hn=[h[i]+dt/dx*(F[i][0]-F[i+1][0]) for i in range(n)];qn=[q[i]+dt/dx*(F[i][2]-F[i+1][1]) for i in range(n)];need(min(hn)>0,'wet')
        for i in range(n):need(dt*(max(0.,-F[i][0])+max(0.,F[i+1][0]))<=h[i]*dx,'water opening')
        _,_,Sn,_,_,c,r=exchange([bins(a) for a in A],[bins(b) for b in B],S,h,q,F,dx,dt,rough,targets,True)
        out=[[[] for _ in R] for _ in h];inc=[[[] for _ in R] for _ in h]
        for i,k,mode,j,requested,paid in r:
            if mode in ('E','B'):out[i][k].append(paid)
            if mode in ('D','B'):inc[j][k].append(paid)
        qr=[friction(a,b,rough,dt) for a,b in zip(hn,qn)]
        imp[0]+=dt*(F[0][2]-F[-1][1]);imp[1]+=dt*fsum(p-l for _,l,p in F[1:-1]);imp[2]+=dx*fsum(y-x for x,y in zip(qn,qr))
        for i in range(n):
            A[i],B[i],g=layered(A[i],B[i],[fsum(x) for x in out[i]],[fsum(x) for x in inc[i]],targets[i],cached)
            if moving:
                hn[i],qr[i],p=pore(hn[i],qr[i],dx,g[1]-pores[i]);imp[3]+=p;pores[i]=g[1];z[i]=base[i]+g[2]/dx
            rise=max(rise,base[i]+g[2]/dx-z0[i]);fall=min(fall,base[i]+g[2]/dx-z0[i]);max_packets=max(max_packets,len(A[i])+len(B[i]))
        h,q,S=hn,qr,Sn;t+=dt;steps+=1;faces+=len(F);receipts+=len(r);comp+=c;peak=max(peak,max(map(abs,q)))
        e=[abs(fsum(h)*dx+fsum(pores)-v0),abs(fsum(q)*dx-m0-fsum(imp)),max(abs(x-y) for x,y in zip(stock(),init))];res=[max(x,y) for x,y in zip(e,res)];need(max(res)<=EPS,'global ledger')
    analytic=None
    if kind=='one':
        d=[dx*.003*(1-exp(-w*T)) for w in W];solid=fsum(x/r for x,r in zip(d,R));bulk=solid/.6;pv=bulk-solid
        analytic=max(max(abs(x-bulk/dx) for x in z),max(abs(x-(1-pv/dx)) for x in h),max(abs(s[k]-dx*.003*exp(-W[k]*T)) for s in S for k in range(K)))
        need(steps==1 and analytic<=1e-12,'analytic deposition')
    if kind in ('one','rest'):need(peak<=1e-12 and max(h)-min(h)<=1e-12,'uniform rest')
    if kind=='thin':need(comp>0,'joint competition')
    return dict(n=n,kind=kind,cap=cap,moving=moving,steps=steps,faces=faces,receipts=receipts,competition=comp,res=res,imp=imp,rise=rise,fall=fall,peak=peak,packets=max_packets,analytic=analytic,pore_delta=fsum(pores)-fsum(p0),h=h,q=q,z=z,S=S)

def science():
    rows=[run(32,'one'),run(32,'rest'),run(32,'dynamic'),run(32,'dynamic',.0025),run(64,'dynamic'),run(32,'thin'),run(32,'dynamic',moving=False)]
    x=run(32,'dynamic',cached=False);a=rows[2];diff=max(abs(v-w) for k in ('h','q','z') for v,w in zip(x[k],a[k]));need(diff<=1e-12,'weights comparison')
    need(pore(1.,.5,1.,-.1)==(1.1,.5,0.),'pore release');hit=False
    try:pore(.1,0.,1.,.2)
    except ValueError:hit=True
    need(hit,'pore overdraw')
    def delta(a,b):return {k:fsum(abs(v-w) for v,w in zip(a[k],b[k]))/max(1e-30,fsum(abs(v) for v in b[k])) for k in ('h','q','z')}
    return dict(rows=[{k:v for k,v in r.items() if k not in ('h','q','z','S')} for r in rows],weights_difference=diff,fixed_difference=delta(a,rows[-1]),time_difference=delta(a,rows[3]),controls=2)

def cost():
    beds=[[(j%3,tuple((1+(i+j+k)%37)*1e-4 for k in range(K))) for j in range(32)] for i in range(128)]
    def work(c):return [geometry(b,c) for _ in range(8) for b in beds]
    pairs=[];peaks=[];diff=0.
    for i in range(5):
        t={};r={}
        for c in ([False,True] if i%2==0 else [True,False]):
            a=time.perf_counter_ns();r[c]=work(c);t[c]=time.perf_counter_ns()-a
        diff=max(diff,max(abs(x-y) for a,b in zip(r[False],r[True]) for x,y in zip(a,b)));need(diff<=1e-12,'cost equality');pairs.append([t[False],t[True]])
    for c in (False,True):tracemalloc.start();work(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs=pairs,ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks=peaks,max_difference=diff)
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

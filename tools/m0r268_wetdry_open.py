"""Moving-bed wet/dry research: actual shared faces, bounded pore water, open ledger."""
from math import fsum, expm1, isfinite
import hashlib,json,statistics,sys,time,tracemalloc
from tools.m0r268_exner_pore import geometry, layered, bins, mass, R, EPS
from tools.m0r268_joint_hydro import pay,capacity,face,physical,friction,need,G,W,K
from tools.m0r268_grain_hydro import shear,TC

def equilibrate(A,B,S,h,q,dx,p,target,g):
    # Retain pore water up to new capacity; release excess with zero momentum.
    release=max(0.,p-g[1]);p-=release;v=h*dx+release
    uptake=min(v,max(0.,g[1]-p));imp=-q*dx*(uptake/v) if v else 0.
    q=q*(1-uptake/v) if v else 0.;v-=uptake;p+=uptake
    dried=0
    if v==0.:
        dried=int(any(S));A,B,g=layered(A,B,[0.]*K,S,target,True);S=[0.]*K
    need(0<=p<=g[1]+EPS,'pore capacity');physical(v/dx,q,G)
    return A,B,S,v/dx,q,p,g,imp,dried,uptake,release

def trial(s,dx,dt,stage,conc,indexed):
    h,q,z,A,B,S,p,base,target=s;N=len(h);u=list(zip(h,q))
    ghost=None if stage is None else (max(0.,stage-z[-1]),0.)
    speed=max(physical(*x,G)[2] for x in u+([] if ghost is None else [ghost]))
    need(dt>0 and dt*speed<=.2*dx*(1+1e-12),'CFL')
    F=[face((h[0],-q[0]),u[0],z[0],z[0],G)]+[face(u[i],u[i+1],z[i],z[i+1],G) for i in range(N-1)]+[face(u[-1],(h[-1],-q[-1]) if ghost is None else ghost,z[-1],z[-1],G)]
    need(F[0][0]==0. and (stage is not None or F[-1][0]==0.),'wall')
    hn=[h[i]+dt/dx*(F[i][0]-F[i+1][0]) for i in range(N)]
    qn=[q[i]+dt/dx*(F[i][2]-F[i+1][1]) for i in range(N)]
    for i in range(N):
        need(dt*(max(0.,-F[i][0])+max(0.,F[i+1][0]))<=h[i]*dx,'opening water');physical(hn[i],qn[i],G)
    a0=[bins(a) for a in A];tau=[shear(x,y,.025)*(1 if y>=0 else -1) for x,y in u]
    req=[[[] for _ in range(2*K)] for _ in h] if indexed else [[] for _ in h]
    def add(i,k,mode,j,v):
        r=(k,mode,j,v)
        if indexed:req[i][k+(K if mode in ('D','T') else 0)].append(r)
        else:req[i].append(r)
    for i in range(N):
        if h[i]:
            for k in range(K):
                add(i,k,'E',i,a0[i][k]*(-expm1(-.1*max(0.,abs(tau[i])/TC[k]-1)*dt)))
                add(i,k,'D',i,S[i][k]*(-expm1(-W[k]/h[i]*dt)))
        else:need(not any(S[i]),'dry suspension')
    imported=[0.]*K;exported=[0.]*K
    for i in range(1,N+1):
        if i<N:
            t=(tau[i-1]+tau[i])/2;a,b=(i-1,i) if t>=0 else (i,i-1);m=fsum(a0[a])
            if m and h[a]:
                for k in (3,4):add(a,k,'B',b,dt*capacity(t,k)*a0[a][k]/m)
        w=dt*F[i][0]
        if not w:continue
        if i==N and w<0:
            imported=[-w*c for c in conc];continue
        a,b=(i-1,i if i<N else -1) if w>0 else (i,i-1)
        need(h[a]>0,'dry donor')
        for k in range(K):add(a,k,'T',b,abs(w)*S[a][k]/(h[a]*dx))
    out=[[[] for _ in R] for _ in h];inc=[[[] for _ in R] for _ in h];ss=[[[] for _ in R] for _ in h];remain=[r[:] for r in S];receipts=[];limits=[0,0]
    for i in range(N):
        for j in range(2*K):
            k=j%K;p0=j//K
            rows=req[i][j] if indexed else [r for r in req[i] if r[0]==k and (r[1] in ('D','T'))==bool(p0)]
            rem,paid,limited=pay((S if p0 else a0)[i][k],[r[3] for r in rows]);limits[p0]+=limited
            if p0:remain[i][k]=rem
            for (_,mode,b,w),m in zip(rows,paid):
                if mode in ('E','B'):out[i][k].append(m)
                if mode in ('D','B'):inc[b][k].append(m)
                elif b<0:exported[k]+=m
                else:ss[b][k].append(m)
                receipts.append((i,k,mode,b,w,m))
    for k in range(K):ss[-1][k].append(imported[k])
    qr=[friction(x,y,.025,dt) for x,y in zip(hn,qn)];imp=[dt*(F[0][2]-F[-1][1]),dt*fsum(r-l for _,l,r in F[1:-1]),dx*fsum(y-x for x,y in zip(qn,qr)),0.]
    An=[];Bn=[];Sn=[];pn=[];zn=[];dry=wet=deposited=0;uptake=release=0.
    for i in range(N):
        a,b,g=layered(A[i],B[i],[fsum(x) for x in out[i]],[fsum(x) for x in inc[i]],target[i],True)
        m=[x+fsum(y) for x,y in zip(remain[i],ss[i])]
        a,b,m,hn[i],qr[i],pv,g,im,d,up,rel=equilibrate(a,b,m,hn[i],qr[i],dx,p[i],target[i],g)
        imp[3]+=im;deposited+=d;uptake+=up;release+=rel;dry+=int(h[i]>0 and hn[i]==0);wet+=int(h[i]==0 and hn[i]>0)
        need(all(isfinite(x) and x>=0 for x in m) and (hn[i]>0 or not any(m)),'suspension')
        An.append(a);Bn.append(b);Sn.append(m);pn.append(pv);zn.append(base[i]+g[2]/dx)
    return (hn,qr,zn,An,Bn,Sn,pn,base,target),dict(imp=imp,water=-dt*F[-1][0],imported=imported,exported=exported,dry=dry,wet=wet,dry_deposits=deposited,uptake=uptake,release=release,limits=limits,receipts=receipts)

def fixture(n,kind):
    dx=4/n;z=[0. if kind=='rest' else .025*(i%4) for i in range(n)]
    H=[.5 if kind in ('rest','out') else .3 if kind=='reverse' else .1 if kind=='in' else .5 if i<n//2 else 0. for i in range(n)]
    h=[max(0.,x-y) for x,y in zip(H,z)];q=[0.]*n
    A=[[(1,(dx*.02,)*K)] for _ in h];B=[[(0,(dx*.02,)*K),(2,(dx*.02,)*K)] for _ in h];geo=[geometry(a+b,True) for a,b in zip(A,B)]
    S=[[dx*.003 if x else 0.]*K for x in h];p=[g[1] if x else 0. for x,g in zip(h,geo)];base=[x-g[2]/dx for x,g in zip(z,geo)]
    return (h,q,z,A,B,S,p,base,[mass(a) for a in A])

def totals(s,dx):
    h,q,z,A,B,S,p,_,_=s
    return fsum(h)*dx+fsum(p),fsum(q)*dx,[fsum(bins(a+b)[k]+m[k] for a,b,m in zip(A,B,S)) for k in range(K)]

def run(n,kind,cap=.005,indexed=True,T=.2,force=False):
    dx=4/n;s=fixture(n,kind);initial=totals(s,dx);t=0.;steps=retry=dry=wet=deposited=count=0;win=wout=uptake=release=0.;imp=[0.]*4;mi=[0.]*K;mo=[0.]*K;res=[0.]*3;trace=hashlib.sha256();z0=s[2][:];peak=0.
    while t<T:
        stage=None if kind in ('rest','front') else .1 if kind=='out' or (kind=='reverse' and t<T/2) else .8
        dt=min(cap,T-t);dt=1. if force and steps==0 else dt
        for _ in range(30):
            try:
                need(t+dt<=T+1e-15,'duration');a,r=trial(s,dx,dt,stage,[.01*(k+1) for k in range(K)],indexed);break
            except ValueError:retry+=1;dt*=.5
        else:raise ArithmeticError('retry limit')
        s=a;t+=dt;steps+=1;dry+=r['dry'];wet+=r['wet'];deposited+=r['dry_deposits'];count+=len(r['receipts']);uptake+=r['uptake'];release+=r['release'];win+=max(0.,r['water']);wout+=max(0.,-r['water']);imp=[x+y for x,y in zip(imp,r['imp'])];mi=[x+y for x,y in zip(mi,r['imported'])];mo=[x+y for x,y in zip(mo,r['exported'])]
        v,p,m=totals(s,dx);e=[abs(v-initial[0]-win+wout),abs(p-initial[1]-fsum(imp)),max(abs(x-y-i+o) for x,y,i,o in zip(m,initial[2],mi,mo))];res=[max(x,y) for x,y in zip(res,e)];need(max(res)<=EPS,'ledger')
        peak=max(peak,max(map(abs,s[1])));trace.update(repr((s,r)).encode());need(steps<10000,'steps')
    return dict(n=n,kind=kind,cap=cap,steps=steps,retries=retry,dry=dry,wet=wet,dry_deposits=deposited,receipts=count,water_in=win,water_out=wout,sediment_in=mi,sediment_out=mo,uptake=uptake,release=release,res=res,imp=imp,peak=peak,bed_change=max(abs(x-y) for x,y in zip(s[2],z0)),trace=trace.hexdigest(),h=s[0],q=s[1],z=s[2],S=s[5])

def science():
    rows=[run(16,'rest'),run(32,'front'),run(32,'front',.0025),run(16,'out'),run(16,'in'),run(16,'reverse'),run(16,'out',force=True)]
    need(rows[0]['peak']<=1e-12 and not rows[0]['water_in'],'rest');need(rows[1]['wet']>0,'wet front');need(rows[3]['water_out']>0 and sum(rows[3]['sediment_out'])>0,'export');need(rows[4]['water_in']>0 and sum(rows[4]['sediment_in'])>0,'import');need(rows[5]['water_in']>0 and rows[5]['water_out']>0,'reversal');need(rows[6]['retries']>0,'retry')
    s=fixture(16,'out');before=repr(s);hit=False
    try:trial(s,.25,1.,.1,[0.]*K,True)
    except ValueError:hit=True
    need(hit and repr(s)==before,'rollback');trial(s,.25,.005,.1,[0.]*K,True)
    a,b=s[3][0],s[4][0];g=geometry(a+b,True);v=g[1]/2
    x=equilibrate(a,b,[1e-6]*K,v/.25,.01,.25,0.,s[8][0],g);need(x[3]==x[4]==0. and not any(x[2]) and x[8]==1,'pore dry')
    y=equilibrate(x[0],x[1],x[2],1.,0.,.25,x[5],s[8][0],x[6]);need(y[3]>0 and y[5]<=y[6][1]+EPS,'rewet')
    need(rows[3]==run(16,'out',indexed=False),'index equality')
    a,b=rows[1:3];err=[fsum(abs(x-y) for x,y in zip(a[k],b[k]))/max(1e-30,fsum(abs(x) for x in b[k])) for k in ('h','q','z')]
    return dict(rows=[{k:v for k,v in r.items() if k not in ('h','q','z','S')} for r in rows],sensitivity=err,controls=3)

def cost():
    pairs=[];peaks=[]
    for i in range(5):
        t={};r={}
        for c in ([False,True] if i%2==0 else [True,False]):
            a=time.perf_counter_ns();r[c]=run(16,'out',indexed=c,T=.04);t[c]=time.perf_counter_ns()-a
        need(r[False]==r[True],'cost equality');pairs.append([t[False],t[True]])
    for c in (False,True):tracemalloc.start();run(16,'out',indexed=c,T=.04);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs=pairs,peaks=peaks,ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

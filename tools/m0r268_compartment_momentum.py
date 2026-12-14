"""Offline fixed longitudinal compartment bridge, original hydrostatic flux."""
from math import fsum, sqrt, isfinite
from collections import defaultdict
import hashlib, json, statistics, sys, time, tracemalloc
from src.swe_topography_candidate import face, run as original
G=9.81
DX=.25

def need(x,m):
    if not x: raise ValueError(m)

def geometry(cols, crests):
    K=len(cols[0]); n=len(cols)
    need(n>=2 and K>0 and all(len(c)==K for c in cols),'shape')
    need(len(crests)==n-1 and all(len(c)==K for c in crests),'crests')
    beds={}; location={}; edges=[]
    for i,col in enumerate(cols):
        for a,z in col:
            need(isfinite(z) and (a not in location or location[a]==i),'owner/bed')
            location[a]=i; beds.setdefault(a,[]).append(z)
    need(set(beds)==set(range(len(beds))),'owner ids')
    for i in range(n+1):
        L=cols[max(0,i-1)]; R=cols[min(n-1,i)]
        for j,((a,z),(b,w)) in enumerate(zip(L,R)):
            s=max(z,w) if i in (0,n) else max(z,w,crests[i-1][j])
            need(isfinite(s),'crest'); edges.append((i,a,b,z,w,s))
    return tuple(tuple(sorted(beds[i])) for i in range(len(beds))),tuple(edges),n

def volume(b,H): return DX*fsum(max(0.,H-z) for z in b)
def head(b,V):
    if not V:return b[0]
    s=0.
    for k,z in enumerate(b,1):
        s+=z; H=(V/DX+s)/k
        if k==len(b) or H<=b[k]:return H
    raise ArithmeticError('inverse')

def capacity(b,V,requests):
    # Independent nested opening-stock inequalities; no incoming credit.
    groups=defaultdict(list)
    for s,x in requests:groups[s].append(x)
    total=0.
    for s in sorted(groups,reverse=True):
        total+=fsum(groups[s])
        if total>max(0.,V-volume(b,s))+1e-12:return False
    return total<=V+1e-12

def fluxes(g,U,cached):
    beds,edges,n=g; H=[head(b,v[0]) for b,v in zip(beds,U)]
    u=[q/v if v else 0. for v,q,m in U]; c=[m/v if v else 0. for v,q,m in U]
    speed=max(abs(u[i])+sqrt(G*max(0.,H[i]-z)) for i,b in enumerate(beds) for z in b)
    rows=[]; memo={}; calls=0
    for i,a,b,z,w,s in edges:
        h=max(0.,H[a]-z); k=max(0.,H[b]-w); x=max(0.,H[a]-s); y=max(0.,H[b]-s)
        ul=-u[a] if i==0 else u[a]; ur=-u[b] if i==n else u[b]
        key=(x,y,ul,ur)
        if cached and key in memo: m,p,_=memo[key]
        else:
            m,p,r=face((x,x*ul),(y,y*ur),0.,0.,G); calls+=1
            if cached:memo[key]=(m,p,r)
        pl=p+.5*G*(h*h-x*x); pr=p+.5*G*(k*k-y*y)
        rows.append((i,a,b,s,m,pl,pr,m*(c[a] if m>=0 else c[b])))
    return rows,speed,calls

def trial(g,U,F,speed,dt,cfl,lo,hi):
    beds,_,n=g
    if dt<=0 or dt*speed>cfl*DX*(1+1e-12):return None,'CFL'
    outgoing=[[] for _ in U]; delta=[[[],[],[]] for _ in U]; wall=[]; bed=[]
    for i,a,b,s,m,p,r,f in F:
        if i==0 or i==n:
            need(m==f==0.,'wall leakage'); imp=dt*(r if i==0 else -p)
            delta[a][1].append(imp); wall.append(imp);continue
        if m:outgoing[a if m>0 else b].append((s,dt*abs(m)))
        for j,v in enumerate((-dt*m,-dt*p,-dt*f)):delta[a][j].append(v)
        for j,v in enumerate((dt*m,dt*r,dt*f)):delta[b][j].append(v)
        bed.append(dt*(r-p))
    if not all(capacity(b,v[0],r) for b,v,r in zip(beds,U,outgoing)):return None,'crest'
    V=tuple(tuple(v[j]+fsum(d[j]) for j in range(3)) for v,d in zip(U,delta))
    if not all(all(isfinite(x) for x in v) and v[0]>=0 and v[2]>=0 and (v[0]>0 or v[1]==v[2]==0) and lo*v[0]-1e-12<=v[2]<=hi*v[0]+1e-12 for v in V):return None,'stock'
    return (V,fsum(wall),fsum(bed)),None

def run(cols,crests,H,u,C,T,cfl,cached):
    g=geometry(cols,crests); beds=g[0]; N=len(beds)
    need(len(H)==len(u)==len(C)==N and all(0<=x<=1 for x in C),'initial')
    U=tuple((v,v*vel,v*c) for v,vel,c in zip([volume(b,h) for b,h in zip(beds,H)],u,C)); init=U
    totals=lambda U:[fsum(v[j] for v in U) for j in range(3)]
    start=totals(U); t=0.; steps=calls=wet=0; rejects={}; impulse=[0.,0.]; res=[0.,0.,0.]; drift=peak=uniform=0.; digest=hashlib.sha256()
    while t<T:
        F,speed,k=fluxes(g,U,cached); calls+=k; dt=min(T-t,cfl*DX/speed) if speed else T-t
        for _ in range(21):
            a,reason=trial(g,U,F,speed,dt,cfl,min(C),max(C))
            if a is not None:break
            rejects[reason]=rejects.get(reason,0)+1;dt*=.5
        need(a is not None and t+dt>t and steps<10000,'retry/clock')
        V,w,b=a; wet+=sum(x[0]==0<y[0] for x,y in zip(U,V));U=V;t+=dt;steps+=1
        impulse[0]+=w;impulse[1]+=b
        e=[x-y for x,y in zip(totals(U),start)];e[1]-=fsum(impulse)
        res=[max(x,abs(y)) for x,y in zip(res,e)];need(max(res)<=1e-10,'ledger')
        drift=max(drift,max(abs(a[0]-b[0]) for a,b in zip(U,init)));peak=max(peak,max(abs(v[1]) for v in U))
        if min(C)==max(C):uniform=max(uniform,max(abs(v[2]-C[0]*v[0]) for v in U));need(uniform<=1e-12,'uniform')
        digest.update(json.dumps([t,U,F,impulse],separators=(',',':')).encode())
    return dict(U=U,steps=steps,rejects=rejects,wet=wet,res=res,impulse=impulse,drift=drift,peak=peak,uniform=uniform,trace=digest.hexdigest()),calls

def fixture(rep=1):
    cols=[[(0,0.),(0,.25),(1,.5),(1,1.)]*rep,[(2,0.),(3,.5),(2,.25),(3,1.)]*rep,[(4,.25),(4,.5),(5,0.),(5,1.)]*rep]
    crests=[[0.,1.5,.75,2.5]*rep,[.5,1.,0.,2.5]*rep]
    return cols,crests

def science():
    rows=[]
    def check(name,cols,crest,H,u,C,T,cfl=.2,rest=False):
        a,x=run(cols,crest,H,u,C,T,cfl,False);b,y=run(cols,crest,H,u,C,T,cfl,True);need(a==b,'cache equality')
        if rest:need(max(a['drift'],a['peak'])<=1e-12,'rest')
        rows.append(dict(name=name,**a,calls=[x,y]));return a
    cols,crest=fixture(); zero=[0.]*6; H=[2.,1.5,.5,0.,.25,0.]; C=[.8,.1,.3,.4,.5,.6]
    check('equal stage',cols,crest,[1.25]*6,zero,C,2.,rest=True)
    check('all dry',cols,crest,[-1.]*6,zero,C,2.,rest=True)
    isolated=[[(0,0.),(1,0.)],[(2,0.),(3,0.)]]
    check('isolated unequal',isolated,[[0.,0.]],[2.,1.,2.,1.],[0.]*4,[.8,.1,.4,.7],2.,rest=True)
    check('blocked crest',isolated,[[3.,3.]],[2.,1.,.5,.25],[0.]*4,[.8,.1,.4,.7],2.,rest=True)
    a=check('branch',cols,crest,H,zero,C,.2)
    check('uniform',cols,crest,H,zero,[.25]*6,.2)
    b=check('mirror',cols[::-1],crest[::-1],H,zero,C,.2)
    mirror=max(abs(x-y) for v,w in zip(a['U'],b['U']) for x,y in zip(v,(w[0],-w[1],w[2])));need(mirror<=1e-12,'mirror')
    temporal=[]
    for cfl in [.1,.05]:
        r=check('CFL '+str(cfl),cols,crest,H,zero,C,.2,cfl)
        temporal.append(max(abs(x-y) for v,w in zip(a['U'],r['U']) for x,y in zip(v,w)))
    single=[[(0,0.)],[(1,0.)],[(2,.125)],[(3,.125)]];hh=[1.,1.,.125,.125]
    r=check('original',single,[[0.]]*3,hh,[0.]*4,[.25]*4,.2)
    old=original((0.,0.,.125,.125),(1.,1.,0.,0.),(0.,)*4,DX,.2,cfl=.2)
    err=max(abs(x-y) for v,h,q in zip(r['U'],old.h,old.q) for x,y in [(v[0]/DX,h),(v[1]/DX,q)]);need(err<=1e-12 and r['steps']==old.steps,'original')
    g=geometry(cols,crest);U=tuple((volume(b,h),0.,volume(b,h)*c) for b,h,c in zip(g[0],H,C));before=repr(U);F,speed,_=fluxes(g,U,True)
    need(trial(g,U,F,speed,10.,.2,0.,1.)==(None,'CFL') and repr(U)==before,'unsafe rollback')
    need(not capacity((0.,),2.5,[(8.,.6)]) and capacity((0.,),2.5,[(8.,.5),(0.,1.5)]) and not capacity((0.,),2.5,[(8.,.5),(0.,2.1)]),'nested')
    return dict(rows=rows,mirror=mirror,original=err,temporal=temporal,controls=4)

def cost():
    cols,crest=fixture(32);H=[2.,1.5,.5,0.,.25,0.]; C=[.8,.1,.3,.4,.5,.6]
    def work(c):return run(cols,crest,H,[0.]*6,C,.2,.2,c)
    pairs=[];peaks=[];calls=[]
    for i in range(5):
        t={};r={}
        for c in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns();r[c]=work(c);t[c]=time.perf_counter_ns()-start
        need(r[False][0]==r[True][0],'cost equality');pairs.append([t[False],t[True]]);calls=[r[False][1],r[True][1]]
    for c in [False,True]:
        tracemalloc.start();work(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs=pairs,calls=calls,peaks=peaks,ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

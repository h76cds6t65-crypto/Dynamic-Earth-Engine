"""Fixed mixed-owner, two-rate hydrostatic predictor and transactional receipts."""
from math import fsum,sqrt,isfinite
import hashlib,json,statistics,sys,time,tracemalloc
from src.swe_topography_candidate import face
from tools.m0r268_adaptive_hydro import take,rebin,profile,need,DX,G,EPS


def unpack(z,o):
    a,b,V,P,S=o;zz,p=profile(z[a:b]);H=zz[0]
    if V:
        for k in range(1,len(zz)+1):
            H=(V/DX+p[k])/k
            if k==len(zz) or H<=zz[k]:break
    return H,tuple(DX*max(0.,H-x) for x in z[a:b]),P/V if V else 0.


def totals(A):return tuple(fsum(v) for v in ([o[2] for o in A],[o[3] for o in A],[s for o in A for s in o[4]]))

def remap(z,A,widths):
    p=[(v,v*u,s) for o in A for _,w,u in [unpack(z,o)] for v,s in zip(w,o[4])]
    B=[];a=0
    for w in widths:
        b=a+w;need(w in (1,2,4) and a%w==0 and b<=len(z),'layout')
        V,P,S=tuple(fsum(x) for x in zip(*p[a:b]));o=(a,b,V,P,tuple(x[2] for x in p[a:b]));_,d,u=unpack(z,o)
        need(max(abs(v-x[0])+abs(v*u-x[1]) for v,x in zip(d,p[a:b]))<=EPS,'non-equilibrium remap')
        B.append(o);a=b
    need(a==len(z) and max(abs(x-y) for x,y in zip(totals(A),totals(B)))<=EPS,'remap ledger')
    return tuple(B)


def audit(rows,epoch,sub,N,before,after,wall,bed):
    need(len(rows)==N+1 and {r[0] for r in rows}=={(epoch,sub,i) for i in range(N+1)},'receipt identity')
    W=[0.]*N;P=[0.]*N;S=[0.]*N
    for (_,_,i),w,p,q,s in rows:
        if i:W[i-1]-=w;P[i-1]-=p;S[i-1]-=s
        if i<N:W[i]+=w;P[i]+=q;S[i]+=s
    need(abs(fsum(P)+fsum(bed)-wall)<=1e-10,'impulse ledger')
    for i,(a,b) in enumerate(zip(before,after)):
        actual=(b[2]-a[2],b[3]-a[3],fsum(b[4])-fsum(a[4]));expected=(W[i],P[i]+bed[i],S[i])
        need(max(abs(x-y) for x,y in zip(actual,expected))<=1e-10,'owner receipt ledger')


def macro(z,A,epoch,dt,ratio,cached,inject=None):
    # No changes to authoritative tuple until all microsteps validate.
    N=len(A);old=A;coarse=[o[1]-o[0]>1 for o in A];frozen=[unpack(z,o) if ratio==2 and c else None for o,c in zip(A,coarse)]
    calls=0;recon=sum(d is not None for d in frozen);receipts=0;wall_total=bed_total=0.;memo={};trace=[]
    for sub in range(2):
        shadow=[unpack(z,o) for o in A];D=[d if d is not None else s for d,s in zip(frozen,shadow)];recon+=sum(d is None for d in frozen)
        for o,d,s in zip(A,D,shadow):
            for _,w,u in (d,s):need(dt*(abs(u)+sqrt(G*max(w)/DX))<=.2*DX*(o[1]-o[0])*(1+1e-12),'CFL')
        F=[];p=[list(zip(d[1],o[4])) for o,d in zip(A,shadow)]
        for i in range(N+1):
            l=max(0,i-1);r=min(N-1,i);h,x,v=D[l];j,y,q=D[r]
            zl=z[A[l][1]-1 if i else A[l][0]];zr=z[A[r][0] if i<N else A[r][1]-1]
            if cached and frozen[l] is not None and frozen[r] is not None and i in memo:m,pl,pr=memo[i]
            else:
                hl=max(0.,h-zl);hr=max(0.,j-zr);m,pl,pr=face((hl,hl*(-v if i==0 else v)),(hr,hr*(-q if i==N else q)),zl,zr,G);calls+=1
                if cached and frozen[l] is not None and frozen[r] is not None:memo[i]=(m,pl,pr)
            if i in (0,N):need(m==0.,'wall');s=0.
            else:s=take(p[l if m>=0 else r],dt*abs(m),right=m>=0)*(1 if m>=0 else -1)
            F.append(((epoch,sub,i),dt*m,dt*pl,dt*pr,s))
        B=[];internal=[]
        for i,o in enumerate(A):
            a,b,V,P,S=o;_,l,_,lp,ls=F[i];_,r,rp,_,rs=F[i+1];v=V+l-r;_,w,_=D[i]
            force=dt*.5*G*((w[-1]/DX)**2-(w[0]/DX)**2);internal.append(force);q=P+lp-rp+force
            need(v>=0 and isfinite(q) and (v>0 or q==0),'stock')
            if l>0:p[i].insert(0,(l,ls))
            if r<0:p[i].append((-r,-rs))
            _,nw,_=unpack(z,(a,b,v,q,()));s=rebin(p[i],nw)
            need(all(-EPS<=m<=x+EPS and (x>0 or m==0) for x,m in zip(nw,s)),'tracer')
            B.append((a,b,v,q,s))
        B=tuple(B);wall=F[0][3]-F[-1][2];bed=fsum(q-p for _,_,p,q,_ in F[1:-1])+fsum(internal)
        rows=F[:]
        if sub==1 and inject=='duplicate':rows[-1]=rows[0]
        if sub==1 and inject=='missing':rows.pop()
        if sub==1 and inject=='stale':rows[0]=((epoch-1,sub,0),*rows[0][1:])
        audit(rows,epoch,sub,N,A,B,wall+bed,internal)
        e=[x-y for x,y in zip(totals(B),totals(A))];e[1]-=wall+bed;need(max(map(abs,e))<=1e-10,'macro ledger')
        A=B;wall_total+=wall;bed_total+=bed;receipts+=len(F);trace.append((F,A,wall,bed))
    return A,wall_total,bed_total,calls,recon,receipts,trace


def fixture(name,n=32):
    z=[0.]*n;H=[1.]*n;C=[.125 if i%2==0 else .875 for i in range(n)]
    if name=='nonflat rest':z=[(i%4)*.125 for i in range(n)]
    if name=='ridge rest':z=[0.]*(n//2-4)+[2.]*8+[0.]*(n//2-4);H=[1.]*(n//2-4)+[2.]*8+[.5]*(n//2-4)
    if name in ('alternating','pulse'):H=[1.]*(n//2)+[.5]*(n//2)
    if name=='pulse':C=[.875 if n//2-4<=i<n//2+4 else .125 for i in range(n)]
    if name=='dam':H=[1.]*(n//2)+[0.]*(n//2);C=[.25]*n
    A=tuple((i,i+1,v,0.,(v*C[i],)) for i in range(n) for v in [DX*max(0.,H[i]-z[i])]);widths=[4]*(n//8-1)+[1]*8+[4]*(n//8-1)
    return z,A,widths


def run(name,dt,ratio,cached,n=32,switch=False):
    z,A,widths=fixture(name,n);A=remap(z,A,widths);initial=totals(A);start=A;imp=[0.,0.];res=[0.,0.,0.];calls=recon=receipts=changes=0;digest=hashlib.sha256();peak=0.;uniform=0.
    epochs=round(.2/(2*dt))
    for e in range(epochs):
        if switch and e in (5,10):A=remap(z,A,[1]*n if e==5 else widths);changes+=1
        A,w,b,k,r,j,trace=macro(z,A,e,dt,ratio,cached);imp[0]+=w;imp[1]+=b;calls+=k;recon+=r;receipts+=j
        d=[x-y for x,y in zip(totals(A),initial)];d[1]-=fsum(imp);res=[max(x,abs(y)) for x,y in zip(res,d)];need(max(res)<=1e-10,'global ledger')
        peak=max(peak,max(abs(o[3]) for o in A))
        if name=='dam':uniform=max(uniform,max(abs(fsum(o[4])-.25*o[2]) for o in A));need(uniform<=EPS,'uniform')
        digest.update(repr(trace).encode())
    p=[(v,v*u,s) for o in A for _,w,u in [unpack(z,o)] for v,s in zip(w,o[4])]
    if 'rest' in name:need(max(abs(x[1]) for x in p)<=EPS,'rest momentum')
    return dict(project=p,epochs=epochs,calls=calls,recon=recon,receipts=receipts,res=res,imp=imp,peak=peak,uniform=uniform,changes=changes,trace=digest.hexdigest())


def science():
    rows=[]
    for name in ('flat rest','nonflat rest','ridge rest','alternating','pulse','dam'):
        for dt in (.005,.0025):
            f=run(name,dt,1,False);a=run(name,dt,2,False);b=run(name,dt,2,True)
            need({k:v for k,v in a.items() if k!='calls'}=={k:v for k,v in b.items() if k!='calls'},'cache equality')
            err=[fsum(abs(x[k]-y[k]) for x,y in zip(f['project'],a['project']))/max(EPS,fsum(abs(x[k]) for x in f['project'])) for k in (0,2)]
            if 'rest' in name:need(max(err)<=EPS,'rest difference')
            rows.append(dict(name=name,dt=dt,sync=f,async_direct=a,async_cached_calls=b['calls'],relative_l1=err))
    s=run('nonflat rest',.005,2,True,switch=True);need(s['changes']==2 and s['peak']<=EPS,'sync remap')
    z,A,widths=fixture('alternating');A=remap(z,A,widths);before=repr(A);reject=[]
    for key in ('duplicate','missing','stale','CFL'):
        try:macro(z,A,0,1. if key=='CFL' else .005,2,True,key)
        except ValueError as e:reject.append(str(e))
    need(len(reject)==4 and repr(A)==before,'rollback');macro(z,A,0,.005,2,True)
    return dict(rows=rows,switch=s,rejects=reject)


def cost():
    pairs=[];peaks=[]
    def work(c):return run('alternating',.005,2,c,n=128)
    for i in range(5):
        t={};r={}
        for c in ([False,True] if i%2==0 else [True,False]):
            a=time.perf_counter_ns();r[c]=work(c);t[c]=time.perf_counter_ns()-a
        need({k:v for k,v in r[False].items() if k!='calls'}=={k:v for k,v in r[True].items() if k!='calls'},'cost equality');pairs.append([t[False],t[True]])
    for c in (False,True):
        tracemalloc.start();work(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs=pairs,peaks=peaks,ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),calls=[r[False]['calls'],r[True]['calls']])
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

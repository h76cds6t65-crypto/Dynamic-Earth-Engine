"""Bounded longitudinal AMR with original hydrostatic faces and ordered tracer parcels."""
from math import fsum, sqrt, isfinite
from functools import lru_cache
import hashlib, json, statistics, sys, time, tracemalloc
from src.swe_topography_candidate import face
G=9.81
DX=.25
EPS=1e-12

def need(x,m):
    if not x: raise ValueError(m)

def take(p,w,right=False):
    """Consume old parcels from a boundary; return concentration-weighted stock."""
    need(w>=0 and w<=fsum(x[0] for x in p)+EPS,'overdraw')
    if right:p.reverse()
    m=0.
    while w>0 and p:
        v,s=p[0]
        if w>=v:
            m+=s;w-=v;p.pop(0)
        else:
            q=s*(w/v);m+=q;p[0]=(v-w,s-q);w=0.
    need(w<=EPS,'parcel volume')
    if right:p.reverse()
    return m

def rebin(p,vol):
    p=[(v,s) for v,s in p if v>0];old=fsum(s for v,s in p);r=[]
    need(abs(fsum(v for v,s in p)-fsum(vol))<=EPS,'rebin volume')
    last=max((i for i,v in enumerate(vol) if v>0),default=-1)
    for i,v in enumerate(vol):
        r.append(0. if not v else fsum(s for _,s in p) if i==last else take(p,v))
    need(abs(fsum(r)-old)<=EPS,'rebin tracer')
    return tuple(r)

def profile(z):
    a=sorted(z);p=[0.]
    for x in a:p.append(p[-1]+x)
    return tuple(a),tuple(p)

def run(z,H,u,C,T,mode,cached=True):
    n=len(z);need(n%4==0 and all(len(a)==n for a in (H,u,C)),'shape')
    need(all(isfinite(v) for a in (z,H,u,C) for v in a) and all(0<=c<=1 for c in C),'input')
    @lru_cache(None)
    def cache(a,b):return profile(z[a:b])
    def depths(a,b,V):
        zz,p=cache(a,b) if cached else profile(z[a:b])
        if V==0:return zz[0],(0.,)*(b-a)
        for k in range(1,len(zz)+1):
            h=(V/DX+p[k])/k
            if k==len(zz) or h<=zz[k]:return h,tuple(DX*max(0.,h-x) for x in z[a:b])
        raise ArithmeticError('head')
    def unpack(o):
        a,b,V,P,S=o;h,w=depths(a,b,V);return h,w,P/V if V else 0.
    def energy(o):
        a,b,V,P,S=o;h,w,_=unpack(o)
        return ((.5*P*P/V if V else 0.),G*fsum(v*(z[i]+v/(2*DX)) for i,v in zip(range(a,b),w)))
    def merge(a,b):
        l,r,V,P,S=a;_,rr,W,Q,R=b;h,w,_=unpack(a);j,x,_=unpack(b)
        v=V+W;q=P+Q;_,nw=depths(l,rr,v);m=rebin(list(zip(w+x,S+R)),nw)
        o=(l,rr,v,q,m)
        de=tuple(x-y-z for x,y,z in zip(energy(o),energy(a),energy(b)))
        need(abs(fsum(m)-fsum(S+R))<=EPS,'merge ledger')
        return o,de
    def split(o):
        a,b,V,P,S=o;k=(a+b)//2;h,w,vel=unpack(o);v=fsum(w[:k-a]);q=v*vel
        return [(a,k,v,q,S[:k-a]),(k,b,V-v,P-q,S[k-a:])]
    def project(A):
        return [tuple(v) for o in A for v in zip(unpack(o)[1],(unpack(o)[2]*x for x in unpack(o)[1]),o[4])]
    def totals(A):return [fsum(o[2] for o in A),fsum(o[3] for o in A),fsum(x for o in A for x in o[4])]
    def adapt(A):
        nonlocal merges,splits,energy_delta,energy_abs
        D=[unpack(o) for o in A];out=[];fresh=set()
        for i,o in enumerate(A):
            a,b,V,P,S=o;h,w,vel=D[i]
            jump=any(abs(h-D[j][0])>.06 or abs(vel-D[j][2])>.06 for j in (i-1,i+1) if 0<=j<len(A))
            if b-a>1 and (jump or (V>0 and min(w)==0)):
                out.extend(split(o));fresh.add(a);fresh.add((a+b)//2);splits+=1
            else:out.append(o)
        A=out;out=[];i=0
        while i<len(A):
            o=A[i];a,b,V,P,S=o;w=b-a
            if i+1<len(A) and w<4 and a%(2*w)==0 and a not in fresh and b not in fresh:
                r=A[i+1];h,x,vel=unpack(o);j,y,v=unpack(r)
                if r[0]==b and r[1]-b==w and ((V==r[2]==0) or (min(x+y)>0 and abs(h-j)<=.03 and abs(vel-v)<=.03 and min(h,j)>max(z[a:r[1]]))):
                    o,de=merge(o,r);merges+=1;i+=1
                    energy_delta=[x+y for x,y in zip(energy_delta,de)];energy_abs=[x+abs(y) for x,y in zip(energy_abs,de)]
            out.append(o);i+=1
        return out
    A=[(i,i+1,v,v*u[i],(v*C[i],)) for i in range(n) for v in [DX*max(0.,H[i]-z[i])]]
    init=totals(A);initial=project(A);merges=splits=steps=calls=rejects=ownersteps=0;energy_delta=[0.,0.];energy_abs=[0.,0.];imp=[0.,0.];res=[0.,0.,0.];peak=n;low=n;drift=0.;peakP=0.;uniform=0.;t=0.;digest=hashlib.sha256()
    if mode=='coarse':
        A=[merge(*A[i:i+2])[0] for i in range(0,n,2)]
    while t<T:
        if mode=='adaptive':A=adapt(A)
        D=[unpack(o) for o in A];N=len(A);peak=max(peak,N);low=min(low,N);ownersteps+=N
        F=[];speed=max(abs(v)+sqrt(G*max(w)/DX) for _,w,v in D)
        for i in range(N+1):
            l=max(0,i-1);r=min(N-1,i);h,x,v=D[l];j,y,q=D[r];zl=z[A[l][1]-1 if i else A[l][0]];zr=z[A[r][0] if i<N else A[r][1]-1]
            hl=max(0.,h-zl);hr=max(0.,j-zr)
            F.append(face((hl,hl*(-v if i==0 else v)),(hr,hr*(-q if i==N else q)),zl,zr,G));calls+=1
        dt=min(T-t,.2*min((o[1]-o[0])*DX for o in A)/speed) if speed else T-t
        for trial in range(21):
            try:
                need(dt>0 and t+dt>t,'clock');p=[list(zip(d[1],o[4])) for o,d in zip(A,D)];receipts=[]
                for i,(m,pl,pr) in enumerate(F):
                    if i in (0,N):need(m==0.,'wall');receipts.append((0.,0.));continue
                    w=dt*abs(m);a=i-1 if m>=0 else i
                    s=take(p[a],w,right=m>=0);receipts.append((dt*m,s if m>=0 else -s))
                B=[];internal=[]
                for i,o in enumerate(A):
                    a,b,V,P,S=o;left,right=receipts[i:i+2];v=V+left[0]-right[0];h,w,vel=D[i]
                    bed=.5*G*((w[-1]/DX)**2-(w[0]/DX)**2);internal.append(dt*bed)
                    q=P+dt*(F[i][2]-F[i+1][1]+bed)
                    need(v>=0 and (v>0 or q==0) and isfinite(q),'stock')
                    if left[0]>0:p[i].insert(0,left)
                    if right[0]<0:p[i].append((-right[0],-right[1]))
                    _,nw=depths(a,b,v);s=rebin(p[i],nw)
                    need(all(-EPS<=m<=x+EPS and (x>0 or m==0) for x,m in zip(nw,s)),'tracer bounds')
                    B.append((a,b,v,q,s))
                break
            except ValueError:
                rejects+=1;dt*=.5
        else:raise ArithmeticError('retry limit')
        w=dt*(F[0][2]-F[-1][1]);b=dt*fsum(r-l for _,l,r in F[1:-1])+fsum(internal);imp[0]+=w;imp[1]+=b
        A=B;t+=dt;steps+=1;need(steps<10000,'step budget')
        e=[x-y for x,y in zip(totals(A),init)];e[1]-=fsum(imp);res=[max(x,abs(y)) for x,y in zip(res,e)];need(max(res)<=1e-10,'ledger')
        p=project(A);drift=max(drift,max(abs(x[0]-y[0]) for x,y in zip(p,initial)));peakP=max(peakP,max(abs(x[1]) for x in p))
        if min(C)==max(C):uniform=max(uniform,max(abs(x[2]-C[0]*x[0]) for x in p));need(uniform<=EPS,'uniform')
        digest.update(repr((t,A,receipts,imp)).encode())
    return dict(project=project(A),steps=steps,calls=calls,ownersteps=ownersteps,merges=merges,splits=splits,low=low,peak=peak,rejects=rejects,res=res,imp=imp,energy_delta=energy_delta,energy_abs=energy_abs,drift=drift,peakP=peakP,uniform=uniform,trace=digest.hexdigest())

def science():
    n=32;flat=[0.]*n;bed=[(i%4)*.125 for i in range(n)];C=[.75 if i<n//2 else .125 for i in range(n)];zero=[0.]*n;rows=[]
    for name,z,H,c,T,rest in [('wet rest',bed,[1.]*n,C,.2,True),('partial rest',bed,[.25]*n,C,.2,True),('ridge rest',[0.]*12+[2.]*8+[0.]*12,[1.]*12+[2.]*8+[.5]*12,C,.2,True),('dam',flat,[1.]*16+[0.]*16,C,.4,False),('uniform dam',flat,[1.]*16+[0.]*16,[.25]*n,.4,False)]:
        f=run(z,H,zero,c,T,'fine');a=run(z,H,zero,c,T,'adaptive');b=run(z,H,zero,c,T,'adaptive',False);need(a==b,'cache equality')
        if rest:need(max(a['drift'],a['peakP'])<=EPS,'rest')
        err=[fsum(abs(x[k]-y[k]) for x,y in zip(f['project'],a['project']))/max(EPS,fsum(abs(x[k]) for x in f['project'])) for k in (0,2)]
        coarse=run(z,H,zero,c,T,'coarse') if name=='wet rest' else None
        rows.append(dict(name=name,fine=f,adaptive=a,coarse=coarse,relative_l1=err))
    p=[(2.,0.),(2.,2.)];need(rebin(p[:],[2.,2.])==(0.,2.),'contrast')
    hit=False
    try:take(p[:],5.)
    except ValueError:hit=True
    need(hit and p==[(2.,0.),(2.,2.)],'rollback')
    return dict(rows=rows,controls=2)

def cost():
    n=128;z=[(i%4)*.125 for i in range(n)];H=[1.]*n;u=[0.]*n;C=[(i%7)/8 for i in range(n)]
    def work(c):return run(z,H,u,C,1.,'adaptive',c)
    pairs=[];peaks=[]
    for i in range(5):
        t={};r={}
        for c in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns();r[c]=work(c);t[c]=time.perf_counter_ns()-start
        need(r[False]==r[True],'cost equality');pairs.append([t[False],t[True]])
    for c in [False,True]:
        tracemalloc.start();work(c);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(pairs=pairs,peaks=peaks,ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs))
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

"""M243 dry-bed tangential boost diagnostic; no solver modification."""
import json, math, sys, time, statistics, tracemalloc
from src.swe_2d_candidate import run
from tools.experiment_m0r90_accuracy import area, integral
G=9.81; H=.05; C=math.sqrt(G*H); L=2.; T=.18

def point(s,p,t):
    s=s%p
    if s<p/4: x,sign=-s,-1
    elif s>3*p/4: x,sign=p-s,-1
    else: x,sign=s-p/2,1
    if not t: return (H,0.) if x<0 else (0.,0.)
    z=x/t
    if z<=-C:return H,0.
    if z>=2*C:return 0.,0.
    h=((2*C-z)/3)**2/G
    return h,sign*h*2*(C+z)/3

def cuts(p,t,lo,hi):
    if 2*C*t>=p/4: raise ValueError('fans overlap')
    b=(0.,p/4,p/2-C*t,p/2+2*C*t,3*p/4,p-2*C*t,C*t)
    return sorted({lo,hi,*[x+j*p for x in b for j in range(math.floor(lo/p)-1,math.ceil(hi/p)+1) if lo<x+j*p<hi]})

def band(n,k,i,t):
    p=L/math.sqrt(1+k*k); d=p/n; lo=i*d; hi=lo+(1+k)*d
    b=sorted(set(cuts(p,t,lo,hi)+([lo+d] if k else [])))
    ans=[[],[]]
    for a,z in zip(b,b[1:]):
        m=(a+z)/2; w=(z-a)/2
        for r,v in ((-math.sqrt(3/5),5/9),(0.,8/9),(math.sqrt(3/5),5/9)):
            s=m+r*w; density=1/d if not k else min(s-lo,hi-s)/d**2
            for j,q in enumerate(point(s,p,t)):ans[j].append(w*v*density*q)
    return tuple(math.fsum(a) for a in ans)

def reference(n,k,t,b=0.,reuse=False):
    norm=math.sqrt(1+k*k)
    def one(i):
        h,q=band(n,k,i,t);return h,(q-k*b*h)/norm,(k*q+b*h)/norm
    if reuse:
        row=tuple(one(i) for i in range(n));return tuple(row[(i+k*j)%n] for j in range(n) for i in range(n))
    return tuple(one((i+k*j)%n) for j in range(n) for i in range(n))

def clip(poly,k,b,above):
    norm=math.sqrt(1+k*k); out=[]
    for a,z in zip(poly,poly[1:]+poly[:1]):
        da=(a[0]+k*a[1])/norm-b; dz=(z[0]+k*z[1])/norm-b
        if da>=0 if above else da<=0:out.append(a)
        if da*dz<0:
            f=da/(da-dz);out.append(tuple(x+f*(y-x) for x,y in zip(a,z)))
    return out

def polygon_reference(n,k,i,j,t):
    d=L/n;norm=math.sqrt(1+k*k);p=L/norm
    x=i*d;y=j*d;poly=[(x,y),(x+d,y),(x+d,y+d),(x,y+d)]
    lo=(x+k*y)/norm;hi=lo+(1+k)*d/norm; b=cuts(p,t,lo,hi)
    ans=[[],[]]
    for a,z in zip(b,b[1:]):
        q=clip(clip(poly,k,a,True),k,z,False)
        if len(q)<3 or area(q)<1e-18:continue
        for m in (0,1):ans[m].append(integral(q,lambda v:point((v[0]+k*v[1])/norm,p,t)[m]))
    return tuple(math.fsum(a)/d**2 for a in ans)

def checks():
    mx=0.;ledger=0.;observations=0
    for n in (8,16,32):
        for k in (0,1):
            for t in (0.,T):
                r=reference(n,k,t,reuse=True);norm=math.sqrt(1+k*k)
                for j in range(n):
                    for i in range(n):
                        v=r[j*n+i];h,q=polygon_reference(n,k,i,j,t)
                        mx=max(mx,abs(h-v[0]),abs(q-(v[1]+k*v[2])/norm));observations+=1
                ledger=max(ledger,abs(math.fsum(v[0] for v in r)*(L/n)**2-H*L**2/2),abs(math.fsum(v[1] for v in r)*(L/n)**2),abs(math.fsum(v[2] for v in r)*(L/n)**2))
    assert mx<=1e-12 and ledger<=1e-12,(mx,ledger)
    return dict(polygon_comparisons=observations,max_discrepancy=mx,reference_ledger=ledger)

def projected(u,k):
    norm=math.sqrt(1+k*k);return tuple((h,(x+k*y)/norm,(-k*x+y)/norm) for h,x,y in u)

def norms(a,b):
    return tuple(math.fsum(abs(x[j]-y[j]) for x,y in zip(a,b))/len(a)/v for j,v in enumerate((H,H*C,H*C)))

def trial(n,k,b):
    d=L/n;ini=reference(n,k,0.,b,reuse=True);audit=[];retries=[]
    r=run(n,n,(0.,)*(n*n),ini,d,d,T,cfl=.2,scheme='adaptive_rk2',audit=audit,retry_log=retries)
    assert r.min_h>=0 and max(map(abs,r.residual))<=1e-10 and r.elapsed_s==T and len(audit)==2*r.steps
    u=projected(r.states,k);ref=projected(reference(n,k,T,b,reuse=True),k)
    return dict(n=n,k=k,boost=b,steps=r.steps,errors=norms(u,ref),ledger=r.residual,min_h=r.min_h,caps=sum(x[1] for x in audit),rejections=len(retries)-r.steps,exact_dry=sum(v[0]==0 for v in u),reference_dry=sum(v[0]==0 for v in ref),wet_mask_disagreement=sum((x[0]>.01*H)!=(y[0]>.01*H) for x,y in zip(u,ref)),tangent_residual=math.fsum(abs(v[2]-b*v[0]) for v in u)/len(u)/(H*C),state=u)

def experiment():
    c=checks();runs=[];series=[]
    for k in (0,1):
        for n in (8,16,32):
            group=[trial(n,k,b) for b in (0.,C,-C)]
            for r in group:r['normal_boost_defect']=norms(r['state'],group[0]['state'])[:2]
            # Swap axes for diagonal; reflect y for axial (normal component unchanged).
            p,m=group[1]['state'],group[2]['state'];a=[]
            for j in range(n):
                for i in range(n):
                    z=m[i*n+j] if k else m[(n-1-j)*n+i];a.append((z[0],z[1],-z[2]))
            group[1]['signed_symmetry']=norms(p,a)
            runs.extend(group)
        for b in (C,-C):
            rows=[r for r in runs if r['k']==k and r['boost']==b]
            values=[[*r['errors'],*r['normal_boost_defect'],r['tangent_residual']] for r in rows]
            passlist=[values[0][j]>values[1][j]>values[2][j] and values[2][j]<=.15 for j in range(6)]
            series.append(dict(k=k,boost=b,values=values,strict_screens=passlist))
    return dict(reference=c,runs=runs,series=series,screen='PASS_BOUNDED' if all(all(r['strict_screens']) for r in series) else 'PARTIAL_FAIL_BOUNDED')

def cost():
    def work(reuse):return tuple(reference(32,k,t,b,reuse) for k in (0,1) for t in (0.,T) for b in (0.,C,-C))
    assert work(False)==work(True);pairs=[]
    for i in range(5):
        a={}
        for m in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();r=work(m);a[str(m)]=time.perf_counter_ns()-t
        pairs.append(a)
    peaks=[]
    for m in (False,True):
        tracemalloc.start();r=work(m);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratio=statistics.median(p['True']/p['False'] for p in pairs);wins=sum(p['True']<p['False'] for p in pairs)
    return dict(pairs=pairs,median_ratio=ratio,wins=wins,peak_bytes=peaks,pass_screen=ratio<=.95 and wins>=4 and peaks[1]<=1.1*peaks[0])
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else experiment(),sort_keys=True,indent=2,allow_nan=False))

"""Offline cross-section bridge to the original hydrostatic face operator."""
from math import fsum, isfinite, sqrt
import hashlib, json, statistics, sys, time, tracemalloc
from src.swe_topography_candidate import face, run as original

G = 9.81

def need(ok, why):
    if not ok:
        raise ValueError(why)

def section(bed, A):
    z = sorted(bed); K = len(z)
    if not A:
        return z[0], tuple(0. for _ in bed)
    s = 0.
    for i, b in enumerate(z, 1):
        s += b
        H = (A*K+s)/i
        if i == K or H <= z[i]:
            return H, tuple(max(0., H-v) for v in bed)
    raise ArithmeticError('storage inversion')

def area(bed, H):
    return fsum(max(0., H-z) for z in bed)/len(bed)

def run(beds, heads, velocities, concentrations, duration, cached, dx=.25):
    n=len(beds); K=len(beds[0]); need(n>=2 and K>0 and all(len(b)==K for b in beds), 'geometry')
    need(all(isfinite(z) for b in beds for z in b), 'bed')
    need(all(len(v)==n for v in (heads,velocities,concentrations)) and duration>0 and dx>0, 'shape')
    need(all(isfinite(x) for v in (heads,velocities,concentrations) for x in v) and all(0<=c<=1 for c in concentrations), 'initial')
    A=[area(b,H) for b,H in zip(beds,heads)]; Q=[a*u for a,u in zip(A,velocities)]; S=[a*c for a,c in zip(A,concentrations)]
    ini=[fsum(v)*dx for v in (A,Q,S)]; start=A[:]; t=0.; steps=0; calls=0; impulses=[0.,0.]; residual=[0.,0.,0.]; drift=peak=uniform=0.; wet=0
    digest=hashlib.sha256(); lo=min(concentrations); hi=max(concentrations)
    while t<duration:
        depth=[section(b,a)[1] for b,a in zip(beds,A)]; u=[q/a if a else 0. for a,q in zip(A,Q)]; c=[s/a if a else 0. for a,s in zip(A,S)]
        speed=max(abs(v)+sqrt(G*h) for v,d in zip(u,depth) for h in d)
        dt=min(duration-t,.2*dx/speed) if speed else duration-t
        need(dt>0 and t+dt>t and steps<10000,'clock')
        F=[]
        for i in range(n+1):
            l=max(0,i-1); r=min(n-1,i); ul=-u[l] if i==0 else u[l]; ur=-u[r] if i==n else u[r]
            memo={}; rows=[]
            for k in range(K):
                zl,zr=beds[l][k],beds[r][k]; hl,hr=depth[l][k],depth[r][k]; key=(zl,zr,hl,hr)
                if cached and key in memo:
                    m,pL,pR=memo[key]
                else:
                    m,pL,pR=face((hl,hl*ul),(hr,hr*ur),zl,zr,G); calls+=1
                    if cached: memo[key]=(m,pL,pR)
                rows.append((m,pL,pR,m*(c[l] if m>=0 else c[r])))
            F.append(tuple(fsum(v[j] for v in rows)/K for j in range(4)))
        need(F[0][0]==F[-1][0]==F[0][3]==F[-1][3]==0.,'wall flux')
        a,b,s=[[] for _ in range(3)]; k=dt/dx
        for i in range(n):
            x=A[i]+k*(F[i][0]-F[i+1][0]); y=Q[i]+k*(F[i][2]-F[i+1][1]); z=S[i]+k*(F[i][3]-F[i+1][3])
            need(all(isfinite(v) for v in (x,y,z)) and x>=0 and z>=0 and (x>0 or y==z==0),'invalid stock')
            need(lo*x-1e-12<=z<=hi*x+1e-12,'tracer bound')
            wet+=int(A[i]==0 and x>0); a.append(x); b.append(y); s.append(z)
        A,Q,S=a,b,s; t+=dt; steps+=1
        impulses[0]+=dt*(F[0][2]-F[-1][1]); impulses[1]+=dt*fsum(v[2]-v[1] for v in F[1:-1])
        e=[fsum(A)*dx-ini[0],fsum(Q)*dx-ini[1]-fsum(impulses),fsum(S)*dx-ini[2]]
        residual=[max(x,abs(y)) for x,y in zip(residual,e)]; need(max(residual)<=1e-10,'ledger')
        drift=max(drift,max(abs(x-y) for x,y in zip(A,start))); peak=max(peak,max(map(abs,Q)))
        if lo==hi: uniform=max(uniform,max(abs(z-lo*x) for x,z in zip(A,S)))
        digest.update(json.dumps([t,A,Q,S,F,impulses],separators=(',',':')).encode())
    need(uniform<=1e-12,'uniform')
    return dict(A=A,Q=Q,S=S,steps=steps,wet=wet,residual=residual,impulses=impulses,drift=drift,peak=peak,uniform=uniform,trace=digest.hexdigest()),calls

def science():
    beds=[tuple((i%4)/4+z for z in (0.,0.,.5,1.)) for i in range(8)]; rows=[]
    def check(name,b,H,u,c,T,rest=False):
        a,x=run(b,H,u,c,T,False); r,y=run(b,H,u,c,T,True); need(a==r,'cached mismatch')
        if rest: need(max(r['drift'],r['peak'])<=1e-12,'lake rest')
        rows.append(dict(name=name,**r,calls=[x,y])); return r
    for H in (2.,.625,-1.): check('rest '+str(H),beds,[H]*8,[0.]*8,[.25]*8,2.,True)
    check('ridge',[(0.,0.,1.,1.),(3.,3.,3.,3.),(0.,0.,2.,2.)],[2.,3.,1.],[0.]*3,[.2,.5,.8],2.,True)
    flat=[(z,)*4 for z in (0.,0.,.125,.125)]; H=[1.,1.,.125,.125]
    r=check('replicated original',flat,H,[0.]*4,[.25]*4,.2)
    old=original(tuple(b[0] for b in flat),tuple(area(b,h) for b,h in zip(flat,H)),(0.,)*4,.25,.2,cfl=.2)
    d=max(abs(x-y) for a,b in ((r['A'],old.h),(r['Q'],old.q)) for x,y in zip(a,b)); need(d<=1e-12 and r['steps']==old.steps,'original reduction')
    H=[2.]*4+[.25]*4; u=[0.]*8
    a=check('dynamic uniform',beds,H,u,[.25]*8,.2)
    r=check('dynamic nonuniform',beds,H,u,[.8]*4+[.1]*4,.2)
    mirror=check('mirror',beds[::-1],H[::-1],u,[.1]*4+[.8]*4,.2)
    sym=max(abs(x-y) for a,b in ((r['A'],mirror['A'][::-1]),(r['Q'],[-x for x in mirror['Q'][::-1]]),(r['S'],mirror['S'][::-1])) for x,y in zip(a,b)); need(sym<=1e-12,'mirror')
    # Equal stage across different bed strips: direct pressure and aperture integrals.
    l=(0.,0.,1.,2.); rr=(1.,0.,.5,3.); H=1.5
    f=[face((max(0.,H-z),0.),(max(0.,H-w),0.),z,w,G) for z,w in zip(l,rr)]
    p=[fsum(v[k] for v in f)/4 for k in (1,2)]; expected=[.5*G*fsum(max(0.,H-z)**2 for z in b)/4 for b in (l,rr)]
    aperture=fsum(max(0.,H-max(z,w)) for z,w in zip(l,rr))/4
    need(all(v[0]==0 for v in f) and max(abs(x-y) for x,y in zip(p,expected))<=1e-12 and aperture==.625,'pressure aperture')
    return dict(rows=rows,original_difference=d,mirror_difference=sym,pressure=p,pressure_reference=expected,aperture=aperture)

def cost():
    beds=[tuple((i%4)/4+z for z in (0.,0.,.5,1.)*16) for i in range(32)]
    def work(c): return run(beds,[2.]*16+[.25]*16,[0.]*32,[.25]*32,.2,c)
    pairs=[]; peaks=[]; counts=[]
    for i in range(5):
        t={}; r={}
        for c in ((False,True) if i%2==0 else (True,False)):
            start=time.perf_counter_ns(); r[c]=work(c); t[c]=time.perf_counter_ns()-start
        need(r[False][0]==r[True][0],'cost equality'); pairs.append([t[False],t[True]]); counts=[r[False][1],r[True][1]]
    for c in (False,True):
        tracemalloc.start(); work(c); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop()
    return dict(pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),calls=counts,peaks=peaks)

if __name__=='__main__':
    print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

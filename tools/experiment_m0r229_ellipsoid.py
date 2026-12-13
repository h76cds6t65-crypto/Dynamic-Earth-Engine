import json,math,random,sys,time,statistics,tracemalloc,platform
import mpmath as mp
from src.ellipsoid_area_candidate import area,batch,band,seam_parts
U=1_000_000

def independent(r):
    s,n,w,span=r
    with mp.workdps(50):
        a=mp.mpf(6378137); b=a*(1-1/mp.mpf('298.257223563'))
        def beta(x):
            p=mp.pi*x/(180*U)
            return mp.atan2(b*mp.sin(p),a*mp.cos(p))
        return float(mp.pi*span/(180*U)*mp.quad(lambda x:a*mp.cos(x)*mp.sqrt(b*b*mp.cos(x)**2+a*a*mp.sin(x)**2),[beta(s),beta(n)]))

def grid(step):
    return [(s,s+step*U,w,step*U) for s in range(-90*U,90*U,step*U) for w in range(-180*U,180*U,step*U)]

def rel(x,y): return abs(x-y)/y

def science():
    rng=random.Random(229)
    explicit=[(-90*U,90*U,-180*U,360*U),(-90*U,-90*U+1,179*U,2*U),(90*U-1,90*U,179999999,2),(-1,1,-1,1),(-90*U,0,0,360*U),(0,90*U,0,360*U),(89*U,90*U,179*U,20*U),(-90*U,-89*U,-180*U,1),(0,1,179999999,360*U),(-45*U,45*U,170*U,30*U)]
    def rect():
        s=rng.randrange(-90*U,90*U); n=rng.randrange(s+1,90*U+1)
        return s,n,rng.randrange(-180*U,180*U),rng.randrange(1,360*U+1)
    rows=[]
    for r in explicit+[rect() for _ in range(100)]:
        v=area(*r); ref=independent(r); err=rel(v,ref); assert math.isfinite(v) and v>0 and err<=2e-8,(r,v,ref,err)
        rows.append([r,v,ref,err])
    whole=area(-90*U,90*U,-180*U,360*U)
    with mp.workdps(50):
        a=mp.mpf(6378137); f=1/mp.mpf('298.257223563'); e=mp.sqrt(f*(2-f)); closed=float(2*mp.pi*a*a*(1+(1-e*e)*mp.atanh(e)/e))
    assert rel(whole,closed)<=2e-13
    sphere=band(-90*U,90*U,a=1,e2=0)*2*math.pi; assert rel(sphere,4*math.pi)<=2e-13
    splits=[]
    for _ in range(80):
        s,n,w,k=rect(); mid=(s+n)//2; cut=k//2
        if s==mid or cut==0: continue
        r=(s,n,w,k); w2=(w+cut+180*U)%(360*U)-180*U
        pieces=[(s,mid,w,cut),(mid,n,w,cut),(s,mid,w2,k-cut),(mid,n,w2,k-cut)]
        errors=[rel(math.fsum(area(*p) for p in pieces),area(*r)),rel(math.fsum(area(*p) for p in seam_parts(*r)),area(*r))]; assert max(errors)<=2e-13; splits.append([r,errors])
    grids=[]
    for step in (10,2):
        cells=grid(step); vals=batch(cells); assert vals==batch(cells,cached=True); err=rel(math.fsum(vals),closed); assert err<=2e-13; grids.append([step,len(cells),err])
    parents=[]
    for s,n,w,k in grid(10):
        children=[(ss,ss+2*U,ww,2*U) for ss in range(s,n,2*U) for ww in range(w,w+k,2*U)]
        err=rel(math.fsum(batch(children)),area(s,n,w,k)); assert err<=2e-13; parents.append(err)
    return dict(reference_rows=rows,split_rows=splits,global_area_m2=whole,closed_ref_m2=closed,closed_rel=rel(whole,closed),sphere_rel=rel(sphere,4*math.pi),grids=grids,parent_errors=parents,max_ref=max(r[3] for r in rows),max_split=max(max(r[1]) for r in splits),max_parent=max(parents))

def cost():
    g=grid(2); baseline=batch(g); assert baseline==batch(g,cached=True); pairs=[]
    for i in range(5):
        times={}
        for flag in (False,True) if i%2==0 else (True,False):
            t=time.perf_counter_ns(); result=batch(g,cached=flag); times[flag]=time.perf_counter_ns()-t; assert result==baseline
        pairs.append([times[False],times[True]])
    peaks=[]
    for flag in (False,True):
        tracemalloc.start(); result=batch(g,cached=flag); peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert result==baseline
    return dict(pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks=peaks,python=platform.python_version(),mpmath=mp.__version__)
if __name__=='__main__': print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,allow_nan=False))

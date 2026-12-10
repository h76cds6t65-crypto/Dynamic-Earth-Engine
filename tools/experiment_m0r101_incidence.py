"""Equal-output phase profiling with actual T03 and optional exact M97/M98 ledger."""
import argparse,gzip,hashlib,json,resource,sys,time,tracemalloc
from math import fsum
from fractions import Fraction as F
from src.mixed_mesh_candidate import cells
from src.mixed_exchange_candidate import geometry,rates,advance
from src.mixed_incidence_candidate import compile_incidence,advance_indexed
from src.mixed_bed_candidate import Column,area
from src.mixed_sediment_candidate import volumes
from src.mixed_shear_candidate import coupled
from src.mixed_ledger_candidate import Ledger,line
from tools.experiment_m0r98_cost import validate

def workload(n,maskname,exact,indexed):
    phase={k:0 for k in ('geometry','incidence','rates','advance','coupled','ledger')}
    def timed(k,fn,*a,**kw):
        t=time.perf_counter_ns();r=fn(*a,**kw);phase[k]+=time.perf_counter_ns()-t;return r
    mask={(r,c) for r in range(n) for c in range(n) if (r+c)%2==0} if maskname=='checker' else set()
    p=timed('geometry',cells,n,n,500,mask); mesh=timed('geometry',geometry,n,n,500,mask)
    idx=timed('incidence',compile_incidence,mesh) if indexed else None
    u=[]
    for _,poly in p.values():
        r=-sum(y for x,y in poly)//(len(poly)*1000);c=sum(x for x,y in poly)//(len(poly)*1000)
        h=.1+.002*((r+c)%3);u.append((h,h*.12,h*-.07))
    u=tuple(u);initial=u;dt=.005;stats=[];digests=[];ledger=Ledger(True) if exact else None
    if exact:
        cs={k:Column(area(p[k][1]),F(v[0]),F(1,10),2*w,F(-2),F(1600),F(0)) for k,v,w in zip(mesh.keys,u,volumes(mesh,u))}
        total=sum(c.bed+c.suspended for c in cs.values());timed('ledger',ledger.append,dict(kind='genesis',keys=mesh.keys,areas=mesh.areas,geometry=[(i,j,L,f.nx,f.ny) for i,j,L,f in mesh.faces],water=u,columns=cs))
    for tick in range(4):
        rate,flux=timed('rates',rates,mesh,u,9.81)
        new,tr=timed('advance',advance_indexed,idx,u,dt,rate,flux) if indexed else timed('advance',advance,mesh,u,dt,rate,flux)
        delta=[[] for _ in u]
        for i,j,v in tr:
            delta[i].append(tuple(-x for x in v))
            if j is not None:delta[j].append(v)
        local=max(abs((b[0]-a[0])*A-fsum(v[0] for v in d)) for a,b,A,d in zip(u,new,mesh.areas,delta))
        residual=[abs(fsum((b[k]-a[k])*A for a,b,A in zip(u,new,mesh.areas))+fsum(v[k] for i,j,v in tr if j is None)) for k in range(3)]
        assert local<=1e-12 and max(residual)<=1e-10 and dt*rate<=.4 and all(v[0]>=0 for v in new)
        stat=dict(tick=tick+1,cfl=dt*rate,local_water_residual=local,residual=residual)
        digests.append(hashlib.sha256(line((u,new,tr))).hexdigest())
        if exact:
            result,decisions,_=timed('coupled',coupled,mesh,u,new,tr,cs,F(dt),cached=True)
            out,face,rec,ops,water,unsafe=result
            assert water<=F(1,10**12) and sum(c.bed+c.suspended for c in out.values())==total and all(min(c.bed,c.suspended)>=0 for c in out.values())
            raw_size=timed('ledger',ledger.append,dict(kind='step',tick=tick,dt=dt,cfl=dt*rate,old=u,new=new,water_faces=tr,solid_faces=face,source=rec,stress=decisions,unsafe=unsafe))
            f=[v for c in out.values() for v in (c.bed,c.suspended)]
            stat.update(denominator_max_bits=max(v.denominator.bit_length() for v in f),ledger_line_bytes=raw_size,water_residual=float(water));cs=out
        stats.append(stat);u=new
    science=dict(n=n,mask=maskname,cells=len(u),faces=len(mesh.faces),steps=4,stats=stats,water_sha256=digests,initial_water_sha=hashlib.sha256(line(initial)).hexdigest(),final_water_sha=hashlib.sha256(line(u)).hexdigest())
    data=None
    if exact:
        data,sha,size=timed('ledger',ledger.finish);science.update(solid_residual_kg=0,final_columns_sha=hashlib.sha256(line(cs)).hexdigest(),ledger_sha256=sha,raw_bytes=size,gzip_bytes=len(data),gzip_sha256=hashlib.sha256(data).hexdigest())
    return science,phase,data

def measure(n,mask,exact,indexed,heap=False,verify=False):
    if heap:tracemalloc.start()
    t=time.perf_counter_ns();s,p,d=workload(n,mask,exact,indexed);elapsed=time.perf_counter_ns()-t
    peak=tracemalloc.get_traced_memory()[1] if heap else None
    if heap:tracemalloc.stop()
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if verify and exact:assert validate(d,s)
    return dict(science=s,phase_ns=p,elapsed_ns=elapsed,peak_rss_kib=rss,heap_peak_bytes=peak)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('n',type=int);a.add_argument('mask',choices=['coarse','checker']);a.add_argument('exact',type=int);a.add_argument('indexed',type=int);a.add_argument('--heap',action='store_true');a.add_argument('--pairs',action='store_true');a.add_argument('--verify',action='store_true');v=a.parse_args()
    if v.pairs:
        for i in (0,1):measure(v.n,v.mask,v.exact,i)
        out=[]
        for i in range(3):
            pair={str(k):measure(v.n,v.mask,v.exact,k) for k in ([0,1] if i%2==0 else [1,0])};assert pair['0']['science']==pair['1']['science'];out.append(pair)
    else:out=measure(v.n,v.mask,v.exact,v.indexed,v.heap,v.verify)
    print(json.dumps(out,sort_keys=True))

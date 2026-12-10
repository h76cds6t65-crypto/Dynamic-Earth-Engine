"""Frozen cost experiment; no new physics."""
import argparse,gzip,hashlib,json,resource,time,tracemalloc
from fractions import Fraction as F
from src.mixed_mesh_candidate import cells
from src.mixed_exchange_candidate import geometry,rates,advance
from src.mixed_bed_candidate import Column,area
from src.mixed_sediment_candidate import volumes
from src.mixed_shear_candidate import coupled
from src.mixed_ledger_candidate import Ledger,decode,line


def workload(n,maskname,steps,cache,stream,*,ledger_path=None):
    if n not in (4,6,8) or maskname not in ('coarse','checker') or not 1<=steps<=8:raise ValueError('fixture')
    mask={(r,c) for r in range(n) for c in range(n) if (r+c)%2==0} if maskname=='checker' else set()
    p=cells(n,n,500,mask); mesh=geometry(n,n,500,mask)
    # parent id format is not relied on: centroid floor in physical parent grid.
    u=[]
    for _,poly in p.values():
        r=int(-sum(y for x,y in poly)//(len(poly)*1000)); c=int(sum(x for x,y in poly)//(len(poly)*1000))
        h=.1+.002*((r+c)%3);u.append((h,h*.12,h*-.07))
    u=tuple(u); initial=u
    cs={k:Column(area(p[k][1]),F(v[0]),F(1,10),2*w,F(-2),F(1600),F(0)) for k,v,w in zip(mesh.keys,u,volumes(mesh,u))}
    total=sum(c.bed+c.suspended for c in cs.values()); ledger=Ledger(stream)
    ledger.append(dict(kind='genesis',keys=mesh.keys,areas=mesh.areas,geometry=[(i,j,L,f.nx,f.ny) for i,j,L,f in mesh.faces],water=u,columns=cs))
    stats=[];counts=[1,0,0,0,0];dt=.005
    for tick in range(steps):
        if tick and not cache:mesh=geometry(n,n,500,mask);counts[0]+=1
        rate,fluxes=rates(mesh,u,9.81);new,tr=advance(mesh,u,dt,rate,fluxes)
        result,decisions,stress_n=coupled(mesh,u,new,tr,cs,F(dt),cached=cache)
        out,face,rec,ops,water,unsafe=result
        assert dt*rate<=.4 and water<=F(1,10**12) and sum(c.bed+c.suspended for c in out.values())==total
        assert all(min(c.bed,c.suspended)>=0 for c in out.values())
        counts[1]+=stress_n
        for i,v in enumerate(ops,2):counts[i]+=v
        raw_size=ledger.append(dict(kind='step',tick=tick,dt=dt,cfl=dt*rate,old=u,new=new,water_faces=tr,solid_faces=face,source=rec,stress=decisions,unsafe=unsafe))
        f=[v for c in out.values() for v in (c.bed,c.suspended)]
        stats.append(dict(tick=tick+1,denominator_max_bits=max(v.denominator.bit_length() for v in f),denominator_sum_bits=sum(v.denominator.bit_length() for v in f),numerator_max_bits=max(abs(v.numerator).bit_length() for v in f),ledger_line_bytes=raw_size,cfl=dt*rate,water_residual=float(water)))
        cs=out;u=new
    compressed,sha,size=ledger.finish()
    if ledger_path:
        with open(ledger_path,'wb') as f:f.write(compressed)
    # No full inflate in timing / memory measurement. Separate verifier below.
    science=dict(n=n,mask=maskname,cells=len(u),faces=len(mesh.faces),steps=steps,stats=stats,solid_residual_kg=0,initial_water_sha=hashlib.sha256(line(initial)).hexdigest(),final_water_sha=hashlib.sha256(line(u)).hexdigest(),final_columns_sha=hashlib.sha256(line(cs)).hexdigest(),ledger_sha256=sha,raw_bytes=size,gzip_bytes=len(compressed),gzip_sha256=hashlib.sha256(compressed).hexdigest())
    return science,dict(counts=counts,max_pending_raw_bytes=ledger.max_pending),compressed


def validate(data,science):
    assert len(data)==science['gzip_bytes'] and hashlib.sha256(data).hexdigest()==science['gzip_sha256']
    raw=gzip.decompress(data);assert hashlib.sha256(raw).hexdigest()==science['ledger_sha256'] and len(raw)==science['raw_bytes']
    rows=[json.loads(l,object_hook=decode) for l in raw.splitlines()]
    assert len(rows)==science['steps']+1 and rows[0]['kind']=='genesis'
    # Exact round trip, including fractions; independent receiver and local source ledger.
    assert b''.join(line(r) for r in rows)==raw
    start=rows[0]['columns']; total=sum(c['bed']+c['suspended'] for c in start.values())
    old=start; keys=rows[0]['keys']; water=rows[0]['water']; faces=rows[0]['geometry']
    assert hashlib.sha256(line(water)).hexdigest()==science['initial_water_sha']
    for tick,r in enumerate(rows[1:]):
        assert r['kind']=='step' and r['tick']==tick and r['old']==water
        delta=[F(0)]*len(keys)
        assert len(r['water_faces'])==len(r['solid_faces'])==len(faces)
        for (i,j,_),f,g in zip(r['water_faces'],r['solid_faces'],faces):
            assert [i,j]==g[:2];delta[i]-=f
            if j is None:assert f==0
            else:delta[j]+=f
        for i,k in enumerate(keys):
            v=r['source'][k];a,b=v['before'],v['after'];e,d=v['eroded'],v['deposited']
            assert a['suspended']==old[k]['suspended']+delta[i] and a['bed']==old[k]['bed']
            assert b['bed']==a['bed']-e+d and b['suspended']==a['suspended']+e-d
            assert min(b['bed'],b['suspended'])>=0 and (b['depth'] or not b['suspended'])
            assert b['depth']==F(r['new'][i][0])
            assert v['height_after']-v['height_before']==(d-e)/(a['density']*a['area'])
        old={k:v['after'] for k,v in r['source'].items()};water=r['new']
        assert sum(v['bed']+v['suspended'] for v in old.values())==total
    assert hashlib.sha256(line(old)).hexdigest()==science['final_columns_sha']
    assert hashlib.sha256(line(water)).hexdigest()==science['final_water_sha']
    return True


def measure(n,mask,steps,cache,stream,heap=False):
    if heap:tracemalloc.start()
    start=time.perf_counter_ns();s,c,d=workload(n,mask,steps,cache,stream);elapsed=time.perf_counter_ns()-start
    peak=tracemalloc.get_traced_memory()[1] if heap else None
    if heap:tracemalloc.stop()
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(science=s,operations=c,elapsed_ns=elapsed,peak_rss_kib=rss,python_heap_peak_bytes=peak)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('n',type=int);a.add_argument('mask');a.add_argument('steps',type=int);a.add_argument('cache',type=int);a.add_argument('stream',type=int);a.add_argument('--heap',action='store_true');a.add_argument('--ledger');a.add_argument('--warm',action='store_true');v=a.parse_args()
    if v.warm:
        for mode in (False,True):measure(v.n,v.mask,v.steps,mode,mode)
        pairs=[]
        for i in range(5):
            r={}
            for mode in ([False,True] if i%2==0 else [True,False]):r[str(int(mode))]=measure(v.n,v.mask,v.steps,mode,mode)
            pairs.append(r)
        print(json.dumps(pairs,sort_keys=True))
    elif v.ledger:
        s,c,d=workload(v.n,v.mask,v.steps,bool(v.cache),bool(v.stream),ledger_path=v.ledger);assert validate(d,s);print(json.dumps(dict(science=s,operations=c),sort_keys=True))
    else:print(json.dumps(measure(v.n,v.mask,v.steps,bool(v.cache),bool(v.stream),v.heap),sort_keys=True))

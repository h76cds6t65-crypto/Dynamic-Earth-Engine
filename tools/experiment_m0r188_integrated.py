"""M188 matched multi-domain capture + raster workload, no new physics."""
import json, tempfile, time, statistics, tracemalloc, sys, sqlite3
from pathlib import Path
from contextlib import closing
from src.m0 import canonical, digest
from src.committed_map_candidate import capture
from src.streaming_capture_candidate import capture_streaming
from src.multi_domain_raster_candidate import rasters
from src.physical_durable_candidate import World
from tools.experiment_m0r182_multidomain import fixture, requests, dump, reject
from tools.experiment_m0r186_multiraster import oracle
from tools.experiment_m0r175_history import copy_db

FNS=(capture,capture_streaming)

def fresh(data,mode):
    return {d[6]:(d[3],FNS[mode](d[4],d[0],d[1],d[7])) for d in data}

def workload(data,s,l,req,mode,new):
    actual=fresh(data,mode) if new else s
    return rasters(l,l.pin,actual,req,separable=bool(mode))

def large_requests(data,mem):
    base=requests(data,mem)
    return tuple((*base[i],32,32) for i in (0,2,6,9,12,17))

def unchanged(data):
    for c,gen,g,decl,path,rows,ident,head,cap,states,before in data:
        assert path.read_bytes()==before
        w=World(path,c,gen)
        try: assert dump(w)==rows
        finally:w.close()
        assert path.read_bytes()==before

def science():
    with tempfile.TemporaryDirectory() as d:
        data,mem,s,l=fixture(d);req=tuple((*r,3+i%5,2+i%4) for i,r in enumerate(requests(data,mem)));big=large_requests(data,mem)
        assert fresh(data,0)==fresh(data,1)==s
        outputs=[]
        for rr in (req,big):
            ref=workload(data,s,l,rr,0,True)
            for mode,new in ((1,True),(0,False),(1,False)):
                assert workload(data,s,l,rr,mode,new)==ref
            for r,v in zip(rr,ref):oracle(data,mem,r,v)
            outputs.append(ref)
        rejected=0;r=req[0];a=data[0];wrong=dict(s);wrong[a[6]]=s[data[1][6]];q=Path(d)/'corrupt.db';copy_db(a[4],q)
        with closing(sqlite3.connect(q)) as db,db:db.execute('DELETE FROM outbox WHERE seq=1')
        damaged=q.read_bytes()
        for mode,fn in enumerate(FNS):
            rejected+=reject(lambda:fn(q,a[0],a[1],a[7]))
            rejected+=reject(lambda:fn(a[4],a[0],a[1],'0'*64))
            rejected+=reject(lambda:rasters(l,'0'*64,s,(r,),separable=bool(mode)))
            rejected+=reject(lambda:rasters(l,l.pin,s,((r[0]+1,*r[1:]),),separable=bool(mode)))
            rejected+=reject(lambda:rasters(l,l.pin,wrong,(r,),separable=bool(mode)))
        assert q.read_bytes()==damaged;unchanged(data)
        return dict(domains=4,commits=8,stages=56,snapshots=12,small_views=len(req),large_views=len(big),pixels=sum(v['cols']*v['rows'] for out in outputs for v in out),rejected=rejected,db_unchanged=4,outputs=outputs)

def cost():
    with tempfile.TemporaryDirectory() as d:
        data,mem,s,l=fixture(d);req=large_requests(data,mem);ref=workload(data,s,l,req,0,True);results={}
        for new in (True,False):
            pairs=[];peak={}
            for i in range(5):
                p={}
                for mode in ([0,1] if i%2==0 else [1,0]):
                    t=time.perf_counter_ns()
                    for _ in range(3):assert workload(data,s,l,req,mode,new)==ref
                    p[str(mode)]=time.perf_counter_ns()-t
                pairs.append(p)
            for mode in (0,1):
                tracemalloc.start();assert workload(data,s,l,req,mode,new)==ref;_,peak[str(mode)]=tracemalloc.get_traced_memory();tracemalloc.stop()
            ratios=[p['1']/p['0'] for p in pairs];med=statistics.median(ratios);fast=sum(r<1 for r in ratios);mem_ratio=peak['1']/peak['0']
            results['fresh' if new else 'existing']=dict(pairs_ns=pairs,median_ratio=med,faster_pairs=fast,python_peak_bytes=peak,memory_ratio=mem_ratio,screen=med<=.95 and fast>=4 and mem_ratio<=1.05)
        unchanged(data);return dict(results=results,adopted=all(x['screen'] for x in results.values()),calls_per_side=3,requests_per_call=6,db_bytes=[len(x[-1]) for x in data])

if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))

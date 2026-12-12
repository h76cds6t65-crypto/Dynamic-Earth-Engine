"""Matched common-domain workload, independent stock/area/interval checks."""
import json,statistics,tempfile,time,tracemalloc,sys
from pathlib import Path
from src.m0 import canonical,digest
from src.physical_durable_candidate import World,command
from src.streaming_history_candidate import StreamingWorld
from src.committed_map_candidate import capture,prepare
from src.coupled_workload_candidate import observe
from src.committed_raster_candidate import rasters
from src.integrated_observation_candidate import grouped_rasters
from src.synthetic_geometry_candidate import declare
from tools.experiment_m0r172_geometry import fixture,independent_native,oracle_view,reject
from tools.experiment_m0r176_raster import oracle
from tools.experiment_m0r166_physical_durable import dump
from tools.experiment_m0r163_aquifer_river import forcing as wf
from tools.experiment_m0r164_biomass import forcing as bf,independent_totals

LENGTHS=(1,4,8,16)

def build(d,i):
    c,s,df,g=fixture(i);decl=declare(c,s,g);path=Path(d)/f'{i}.db';w=World(path,c,s);identity=w.identity;cur=s;states=[s];receipts=[];n=LENGTHS[i];start=time.perf_counter_ns()
    try:
        for j in range(n+1):
            k='water' if j<n else 'biomass'
            f=wf(c,cur,df,q=100 if i>=2 and j==0 else 0,x=50 if i==2 and j==0 else 0,a=50 if i==2 and j==0 else 0,b=-20 if i==2 and j==0 else 0) if k=='water' else bf(c,cur,df)
            if k=='biomass' and i%2:f['growth']={k:dict(request=0,capacity=10) for k in f['growth']}
            rec=json.loads(w.execute(command(w,cur,j,str(j),k,f)));independent_native(c,cur,f,rec['native']);cur=rec['native']['state'];states.append(cur);receipts.append(rec)
            assert independent_totals(s['state'])==independent_totals(cur['state'])
            if j%4==0 or j==n:w.checkpoint()
        assert w.verify()==cur;rows=dump(w)
    finally:w.close()
    return dict(c=c,s=s,g=g,decl=decl,path=path,identity=identity,head=digest(cur),states=states,receipts=receipts,rows=rows,before=path.read_bytes(),build_ns=time.perf_counter_ns()-start)

def acquire(a):return capture(a['path'],a['c'],a['s'],a['head'])
def requests(a):
    x,y,w,h=a['g']['rect'];last=len(a['states'])-1
    return tuple(((last if j==1 else j%(last+1)),[x-(j%2)*w//2,y,w,h],32,32) for j in range(12))+((last+1,[x,y,w,h],2,2),)
def query(a,cap,req,grouped=False):
    fn=grouped_rasters if grouped else rasters
    return fn(a['decl'],cap,a['identity'],a['head'],a['decl'].pin,cap.pin,req)
def bundle(a,cap,req,grouped=False):
    top=observe(cap,a['identity'],a['head'],tuple((q,0,12) for q,_,_,_ in req));return top,query(a,cap,req,grouped)

def verify(a,cls):
    w=cls(a['path'],a['c'],a['s'])
    try:assert w.verify()==a['states'][-1] and dump(w)==a['rows']
    finally:w.close()

def check(a):
    verify(a,World);verify(a,StreamingWorld);cap=acquire(a);req=requests(a);top,out=bundle(a,cap,req);assert (top,out)==bundle(a,cap,req,True)
    p=prepare(cap,a['identity'],a['head']);assert len(p['snapshots'])==len(a['states'])
    stages=sum(len(r['native']['stages']) for r in a['receipts']);assert len(p['timeline'])==stages
    for q,(snapshot,st) in enumerate(zip(p['snapshots'],a['states'])):
        _,_,stocks=oracle_view(a['g'],st,a['g']['rect']);assert {v['id']:v['water_ng'] for v in snapshot['rows']}==stocks
        assert (snapshot['seq'],snapshot['version'],snapshot['tick'],snapshot['pin'],snapshot['terminal'])==(q,st['state']['land']['version'],st['state']['land']['tick'],digest(st),q==len(a['states'])-1)
    expected=[(q,j,*stage,digest(r)) for q,r in enumerate(a['receipts'],1) for j,stage in enumerate(r['native']['stages'],1)]
    assert [(v['seq'],v['stage'],v['start_tick'],v['end_tick'],v['start_version'],v['end_version'],v['receipt_pin']) for v in p['timeline']]==expected
    for (q,r,n,m),t,v in zip(req,top,out):
        if q>=len(a['states']):assert t is None and v is None;continue
        st=a['states'][q];oracle(a['g'],r,n,m,v);_,unknown,stocks=oracle_view(a['g'],st,r)
        assert {z['id']:z['water_ng'] for z in v['stocks']}==stocks=={z['id']:z['water_ng'] for z in t['rows']}
        assert {z['id'] for z in v['stocks'] if z['spatial_support'] is None}==set(unknown)
        assert (v['seq'],v['version'],v['tick'],v['state_pin'])==(q,st['state']['land']['version'],st['state']['land']['tick'],digest(st))
        exp=[]
        if q:
            rec=a['receipts'][q-1]
            exp=[dict(seq=q,stage=i,start_tick=x,end_tick=y,start_version=v,end_version=z,receipt_pin=digest(rec),kind='INTERVAL_EVIDENCE_NOT_SNAPSHOT') for i,(x,y,v,z) in enumerate(rec['native']['stages'],1)]
        assert v['interval_evidence']==exp
    d=a['decl'];args=(d,cap,a['identity'],a['head'],d.pin,cap.pin);bad=[lambda:grouped_rasters(*args,()),lambda:grouped_rasters(*args,req*5),lambda:grouped_rasters(*args,((True,[0,0,1,1],1,1),)),lambda:grouped_rasters(*args,((0,[0,0,1,1],65,1),)),lambda:grouped_rasters(d,cap,a['identity'],'bad',d.pin,cap.pin,req),lambda:grouped_rasters(d,cap,a['identity'],a['head'],d.pin,'bad',req)]
    rejected=sum(reject(f) for f in bad);assert a['path'].read_bytes()==a['before']
    return dict(commits=len(a['receipts']),stages=stages,snapshots=len(a['states']),views=len(out)-1,missing=1,rejected=rejected,db_unchanged=True,head=a['head'],capture_pin=cap.pin,bundle_pin=digest((top,out)),logical_pin=digest(a['rows']),totals=independent_totals(a['states'][-1]['state']))

def science():
    with tempfile.TemporaryDirectory() as d:return [check(build(d,i)) for i in range(4)]

def timing(fn):
    t=time.perf_counter_ns();r=fn();return r,time.perf_counter_ns()-t

def profile():
    out=[]
    with tempfile.TemporaryDirectory() as d:
        for i in range(4):
            a=build(d,i);req=requests(a);_,base=timing(lambda:verify(a,World));_,stream=timing(lambda:verify(a,StreamingWorld));cap,capt=timing(lambda:acquire(a));top,obs=timing(lambda:observe(cap,a['identity'],a['head'],tuple((q,0,12) for q,_,_,_ in req)));v,raster=timing(lambda:query(a,cap,req));v2,opt=timing(lambda:query(a,cap,req,True));assert v==v2
            peaks={}
            for mode in (False,True):
                tracemalloc.start();b=bundle(a,acquire(a),req,mode);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert b==(top,v);peaks[str(mode)]=peak
            assert a['path'].read_bytes()==a['before'];out.append(dict(commits=len(a['receipts']),db_bytes=len(a['before']),capture_bytes=len(cap.payload.encode()),logical_bytes=len(canonical(a['rows']).encode()),ns=dict(build_and_oracle=a['build_ns'],open_plus_explicit_full_verify=base,stream_open_plus_explicit_full_verify=stream,capture=capt,topology=obs,raster=raster,grouped_raster=opt),python_peak_bytes=peaks))
    return out

def cost():
    out={}
    with tempfile.TemporaryDirectory() as d:
        a=build(d,3);req=requests(a);cap=acquire(a);ref=bundle(a,cap,req)
        for label in ('fresh_capture','warm_capture'):
            pairs=[]
            for i in range(5):
                p={}
                for mode in ([False,True] if i%2==0 else [True,False]):
                    t=time.perf_counter_ns()
                    for _ in range(2):assert bundle(a,acquire(a) if label=='fresh_capture' else cap,req,mode)==ref
                    p[str(mode)]=time.perf_counter_ns()-t
                pairs.append(p)
            ratios=[p['True']/p['False'] for p in pairs];out[label]=dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster_pairs=sum(r<1 for r in ratios),calls_per_side=2,requests_per_call=len(req))
        assert a['path'].read_bytes()==a['before']
    out['adopted']=all(x['median_ratio']<=.95 and x['faster_pairs']>=4 for x in out.values());return out
if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else profile() if 'profile' in sys.argv else science()))

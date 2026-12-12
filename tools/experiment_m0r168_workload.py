import json, tempfile, time, tracemalloc, statistics, sys
from pathlib import Path
from src.m0 import canonical,digest,Rejected
from src.physical_durable_candidate import World,command,water_step,bio_step
from src.committed_map_candidate import capture,prepare,svg
from src.coupled_workload_candidate import observe
from tools.experiment_m0r166_physical_durable import case,dump
from tools.experiment_m0r163_aquifer_river import forcing as wf,check as wc
from tools.experiment_m0r164_biomass import forcing as bf,check as bc,independent_totals
from tools.experiment_m0r156_biomass import P

LENGTHS=(1,2,4,8)
def run(d,i,timed=False):
    start=time.perf_counter_ns();n=LENGTHS[i];c,s,df=case(i);path=Path(d)/f'{i}.db';w=World(path,c,s);identity=w.identity;cur=s;states=[s];receipts=[];sizes=[path.stat().st_size];metrics=dict(native=0,oracle=0,commit=0)
    def measured(k,fn):
        t=time.perf_counter_ns();v=fn();metrics[k]=metrics.get(k,0)+time.perf_counter_ns()-t;return v
    for j in range(n+1):
        k='water' if j<n else 'biomass'
        f=wf(c,cur,df,q=100 if i>=2 and j==0 else 0,x=50 if i==2 and j==0 else 0,a=50 if i>=2 and j==0 else 0,b=-20 if i>=2 and j==0 else 0) if k=='water' else bf(c,cur,df)
        cmd=command(w,cur,j,str(j),k,f)
        native=measured('native',lambda:(water_step if k=='water' else bio_step)(c,cur,f))
        ref=measured('oracle',lambda:(wc if k=='water' else bc)(c,cur,f));assert native==ref
        raw=measured('commit',lambda:w.execute(cmd));rec=json.loads(raw);assert rec['native']==json.loads(canonical(ref)) and rec['before']==digest(cur) and rec['after']==digest(ref['state']);receipts.append(rec);cur=ref['state'];states.append(cur);sizes.append(path.stat().st_size)
        assert independent_totals(cur['state'])==independent_totals(s['state'])
    assert measured('verify',w.verify)==cur;rows=dump(w);w.close();before=path.read_bytes()
    def reopen():
        w=World(path,c,s)
        try:assert dump(w)==rows and w.verify()==cur
        finally:w.close()
    measured('reopen',reopen);head=digest(cur);cap=measured('capture',lambda:capture(path,c,s,head));p=prepare(cap,identity,head)
    assert len(p['snapshots'])==n+2 and len(p['timeline'])==6*n+8
    for q,(a,st) in enumerate(zip(p['snapshots'],states)):
        x=st['state'];l=x['land'];b=l['biomass'];bn=sum(b['cohorts'].values());expected={'land/'+k:v for k,v in l['water'].items()}|{'river/'+k:v for k,v in x['river'].items()}|{'ocean/'+k:v['water_ng'] for k,v in x['ocean'].items()}|{'plant/bound':bn*P['water']}
        assert {r['id']:r['water_ng'] for r in a['rows']}==expected and (a['seq'],a['version'],a['tick'],a['pin'],a['terminal'])==(q,l['version'],l['tick'],digest(st),q==n+1)
        assert a['land_nutrients_pmol']==b['nutrient'] and a['plant_elements_pmol']=={k:bn*P[k] for k in ('C','N','P')} and a['ocean']==x['ocean']
    expect=[(q,j+1,*stage,digest(rec)) for q,rec in enumerate(receipts,1) for j,stage in enumerate(rec['native']['stages'])]
    assert [(r['seq'],r['stage'],r['start_tick'],r['end_tick'],r['start_version'],r['end_version'],r['receipt_pin']) for r in p['timeline']]==expect
    req=tuple((j%(n+2),j%7,12) for j in range(32));v=measured('views',lambda:observe(cap,identity,head,req));assert v==observe(cap,identity,head,req,batched=False)
    for (q,lo,hi),view in zip(req,v):assert view['rows']==p['snapshots'][q]['rows'][lo:hi] and view['state_pin']==p['snapshots'][q]['pin']
    renders=measured('svg',lambda:[svg(x) for x in v]);assert path.read_bytes()==before
    record=dict(case=i,water_commands=n,commits=n+1,stages=6*n+8,snapshots=n+2,views=len(v),state_pin=head,receipt_pins=[digest(r) for r in receipts],logical_pin=digest(rows),capture_pin=cap.pin,view_pin=digest(v),svg_pin=digest(renders),totals=independent_totals(cur['state']),db_unchanged=True)
    metrics['end_to_end']=time.perf_counter_ns()-start
    return record,dict(ns=metrics,db_bytes=sizes,logical_json_bytes=len(canonical(rows).encode()),capture_bytes=len(cap.payload.encode())),(c,s,path,identity,head,cap,req,v)

def science():
    with tempfile.TemporaryDirectory() as d:return [run(d,i)[0] for i in range(4)]
def profile():
    result=[]
    for i in range(4):
        with tempfile.TemporaryDirectory() as d:r,m,_=run(d,i);tracemalloc.start()
        with tempfile.TemporaryDirectory() as d:r2,_,_=run(d,i);_,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
        assert r==r2;result.append(dict(case=i,**m,python_peak_bytes=peak,science_pin=digest(r)))
    return result

def cost():
    out={}
    with tempfile.TemporaryDirectory() as d:
        _,_,(c,s,path,identity,head,cap,req,ref)=run(d,3)
        for label in ('fresh_capture','warm_capture'):
            pairs=[]
            for i in range(5):
                pair={}
                for mode in ([False,True] if i%2==0 else [True,False]):
                    t=time.perf_counter_ns()
                    for _ in range(2):
                        x=capture(path,c,s,head) if label=='fresh_capture' else cap
                        assert observe(x,identity,head,req,batched=mode)==ref
                    pair[str(mode)]=time.perf_counter_ns()-t
                pairs.append(pair)
            ratios=[p['True']/p['False'] for p in pairs];out[label]=dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster_pairs=sum(r<1 for r in ratios),calls_per_side=2,requests_per_call=32)
    out['adopted']=all(x['median_ratio']<=.95 and x['faster_pairs']>=4 for x in out.values());return out
if __name__=='__main__':print(canonical(profile() if 'profile' in sys.argv else cost() if 'cost' in sys.argv else science()))

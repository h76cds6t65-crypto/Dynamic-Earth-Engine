import json,tempfile,statistics,time,sys,sqlite3,copy,hashlib
from pathlib import Path
from dataclasses import replace
from src.m0 import canonical,digest,Rejected
from src.physical_durable_candidate import World
from src.committed_map_candidate import capture,prepare,views,svg,NODES
from tools.experiment_m0r166_physical_durable import case,make_plan,dump
from tools.experiment_m0r164_biomass import independent_totals
from tools.experiment_m0r156_biomass import P

REQUESTS=tuple((q,a,b) for q in range(3) for a,b in ((0,12),(0,7),(7,11),(11,12),(3,9)))+((99,0,12),)
def reject(fn):
    try:fn()
    except Rejected:return 1
    raise AssertionError('accepted invalid query')
def setup(d,i):
    c,s,df=case(i);path=Path(d)/f'{i}.db';w=World(path,c,s);plan=make_plan(i,w,s,df)
    for cmd,ref in plan:w.execute(cmd);w.checkpoint()
    rows=dump(w);identity=w.identity;w.close();final=plan[-1][1]['state'];return c,s,path,plan,rows,identity,digest(final)
def check(d,i):
    c,s,path,plan,rows,identity,head=setup(d,i);before=path.read_bytes();cap=capture(path,c,s,head);p=prepare(cap,identity,head)
    states=[s]+[r['state'] for _,r in plan];assert len(p['snapshots'])==3
    for q,(a,st) in enumerate(zip(p['snapshots'],states)):
        x=st['state'];l=x['land'];b=l['biomass'];n=sum(b['cohorts'].values());expected={'land/'+k:v for k,v in l['water'].items()}|{'river/'+k:v for k,v in x['river'].items()}|{'ocean/'+k:v['water_ng'] for k,v in x['ocean'].items()}|{'plant/bound':n*P['water']}
        assert dict((r['id'],r['water_ng']) for r in a['rows'])==expected and len(a['rows'])==12
        assert a['bound_water_ng']==expected['plant/bound'] and a['free_water_ng']==sum(expected.values())-expected['plant/bound']
        assert a['free_water_ng']+a['bound_water_ng']==independent_totals(x)['water']
        assert a['land_nutrients_pmol']==b['nutrient'] and a['plant_elements_pmol']=={k:n*P[k] for k in ('C','N','P')} and a['plant_other_ng']==n*P['other']
        assert a['carbon_pmol']==b['carbon_pmol'] and a['other_ng']==b['other_ng'] and a['cohorts']==b['cohorts'] and a['ocean']==x['ocean'] and a['river_known']==x['river_known']
        assert (a['seq'],a['version'],a['tick'],a['pin'],a['terminal'])==(q,l['version'],l['tick'],digest(st),q==2)
    expected=[]
    for q,(_,ref) in enumerate(plan,1):
        rec=json.loads(rows['journal'][q-1][3]);assert rec['native']==json.loads(canonical(ref))
        expected.extend((q,j+1,*st,digest(rec)) for j,st in enumerate(ref['stages']))
    assert [(a['seq'],a['stage'],a['start_tick'],a['end_tick'],a['start_version'],a['end_version'],a['receipt_pin']) for a in p['timeline']]==expected
    assert all(a['kind']=='INTERVAL_EVIDENCE_NOT_SNAPSHOT' for a in p['timeline']) and p['geometry'] is None
    assert p['domain']==c.runoff.land.domain.identity and p['area_mm2']==c.runoff.land.domain.area_mm2 and p['boundary']==c.runoff.boundary
    expected_edges=[['river/inlet','river/mouth','declared_route'],['land/surface','river/inlet','prescribed_runoff']]+[['land/'+k,'river/inlet','bidirectional_contact'] for k,on in zip(('A','B'),c.enabled) if on]
    if c.runoff.boundary=='SEA_OUTLET':expected_edges.append(['river/mouth','ocean/upper','declared_outlet'])
    assert p['edges']==expected_edges and p['contacts']==c.identity['contacts']
    results=views(cap,identity,head,REQUESTS);assert results==views(cap,identity,head,REQUESTS,indexed=False)
    renders=[]
    for req,v in zip(REQUESTS,results):
        q,a,b=req
        if q==99:assert v is None;continue
        assert v['rows']==p['snapshots'][q]['rows'][a:b] and v['geometry'] is None and v['state_pin']==p['snapshots'][q]['pin']
        assert v['edges']==[e for e in p['edges'] if e[0] in NODES[a:b] and e[1] in NODES[a:b]]
        r=svg(v);assert r.count(' ng (')==b-a;renders.append(digest(r))
    rejects=sum(reject(fn) for fn in (lambda:capture(path,c,s,'wrong'),lambda:views(cap,'foreign',head,REQUESTS),lambda:views(cap,identity,'stale',REQUESTS),lambda:views(replace(cap,pin='bad'),identity,head,REQUESTS),lambda:views(cap,identity,head,((0,0,13),))))
    # Corrupt a separate copy; never mutate source.
    corrupt=Path(d)/f'bad{i}.db';corrupt.write_bytes(before);db=sqlite3.connect(corrupt);db.execute("UPDATE journal SET receipt='{}' WHERE seq=2");db.commit();db.close();rejects+=reject(lambda:capture(corrupt,c,s,head))
    assert path.read_bytes()==before;w=World(path,c,s);assert dump(w)==rows;w.close();assert path.read_bytes()==before
    return dict(case=i,projection=p,requests=REQUESTS,views=results,svg_pins=renders,rejected=rejects,db_unchanged=True),svg(results[10])
def science():
    with tempfile.TemporaryDirectory() as d:
        records=[check(d,i)[0] for i in range(4)]
    return dict(records=records,cases=4,snapshots=sum(len(r['projection']['snapshots']) for r in records),intervals=sum(len(r['projection']['timeline']) for r in records),views=sum(len(r['views'])-1 for r in records),missing=4,rejected=sum(r['rejected'] for r in records))
def cost():
    with tempfile.TemporaryDirectory() as d:
        c,s,path,plan,rows,identity,head=setup(d,2);cap=capture(path,c,s,head);req=REQUESTS*8;ref=views(cap,identity,head,req);pairs=[]
        for i in range(5):
            pair={}
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for _ in range(40):assert views(cap,identity,head,req,indexed=mode)==ref
                pair[str(mode)]=time.perf_counter_ns()-t
            pairs.append(pair)
    ratios=[r['True']/r['False'] for r in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios);return dict(pairs_ns=pairs,calls_per_side=40,requests_per_call=len(req),median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4)
if __name__=='__main__':
    if 'svg' in sys.argv:
        with tempfile.TemporaryDirectory() as d:print(check(d,2)[1],end='')
    else:print(canonical(cost() if 'cost' in sys.argv else science()))

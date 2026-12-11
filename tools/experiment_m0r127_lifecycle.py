import json,random,statistics,time,sys,hashlib
from copy import deepcopy
from pathlib import Path
from src.m0 import digest
from src.facility_lifecycle_candidate import project,historical_registry
from tools.experiment_m0r125_subsurface import historical
from src.exposure_time_candidate import summarize

def event(i,k,t,s,world,func='OPERATIONAL',presence='PRESENT',obstruction=False):
    return dict(id=str(i),asset=k,world=world,tick=t,seq=s,functional=func,presence=presence,obstruction=obstruction,source='synthetic-inspection:'+str(i))
def fixture(r,n=None,m=8):
    n=n or r.randrange(2,12);world='M127-fixture';cells=['c'+str(i) for i in range(n)];assets={};obs=[]
    for i,c in enumerate(cells):
        k='a'+str(i);assets[k]=dict(kind=r.choice(['building','bridge','farm_equipment','road']),owner='o'+str(i%3),cell=c,material_inventory_ng=None if i%2 else {'solid':r.randrange(10000)})
        retired=False
        for j in range(m):
            t=j//2+1;func='RETIRED' if retired else r.choice(['UNKNOWN','OPERATIONAL','IMPAIRED','SUSPENDED','ABANDONED','RETIRED']);retired=retired or func=='RETIRED'
            obs.append(event(i*m+j,k,t,i*m+j,world,func,r.choice(['UNKNOWN','PRESENT','REMAINS']),r.choice([None,True,False])))
    r.shuffle(obs);q=[r.randrange(1,m//2+2),r.randrange(n*m)];rows=[]
    for c in cells:
        for t in range(q[0]):
            if r.randrange(3):
                lo=r.randrange(3);hi=lo+r.randrange(2);rows.append([c,t,t+1,lo,hi,world])
    return dict(world=world,cells=cells,assets=assets,observations=obs,asof=q,exposure=dict(area_mm2=1,density_kg_m3=1000,threshold_mm=0,start_ns=0,end_ns=q[0],rows=rows))
def oracle(d,v):
    assert v['input_sha256']==digest(d) and v['asof']==d['asof'] and set(v['assets'])==set(d['assets'])
    ex=d['exposure'];ref=summarize(tuple(d['cells']),ex['area_mm2'],ex['density_kg_m3'],ex['threshold_mm'],d['world'],ex['start_ns'],ex['end_ns'],ex['rows'],indexed=False) if ex else None
    assert v['exposure']==ref
    for k,a in d['assets'].items():
        h=sorted([e for e in d['observations'] if e['asset']==k and [e['tick'],e['seq']]<=d['asof']],key=lambda e:(e['tick'],e['seq']))
        row=v['assets'][k];assert row['history']==h and row['registry']==a
        assert row['state']==({f:h[-1][f] for f in ('functional','presence','obstruction')} if h else dict(functional='UNKNOWN',presence='UNKNOWN',obstruction=None))
        assert row['exposure']==(ref['cells'][a['cell']] if ref else None)
def explicit():
    w='explicit';a=dict(kind='bridge',owner='city',cell='c',material_inventory_ng={'steel':100,'concrete':1000});d=dict(world=w,cells=['c'],assets={'bridge':a,'uninspected':dict(a,kind='farm_equipment')},observations=[event(0,'bridge',1,0,w),event(1,'bridge',2,0,w,'SUSPENDED','PRESENT',True),event(2,'bridge',2,1,w,'RETIRED','REMAINS',True)],asof=[3,0],exposure=dict(area_mm2=1,density_kg_m3=1000,threshold_mm=0,start_ns=0,end_ns=3,rows=[['c',0,2,1,1,w]]));out=[]
    for q in ([1,0],[2,0],[2,1],[3,0]):
        v=deepcopy(d);v['asof']=q;v['exposure']['end_ns']=q[0];v['exposure']['rows']=[['c',0,min(2,q[0]),1,1,w]];res=project(v,digest(v));oracle(v,res);out.append(res)
    assert [v['assets']['bridge']['state']['functional'] for v in out]==['OPERATIONAL','SUSPENDED','RETIRED','RETIRED'];assert out[-1]['assets']['bridge']['state']['obstruction'] is True
    assert out[-1]['assets']['uninspected']['state']['functional']=='UNKNOWN' and out[-1]['assets']['bridge']['registry']['material_inventory_ng']==a['material_inventory_ng'];assert out[-1]['assets']['bridge']['exposure']['ns']['missing']==1
    return out

def science():
    r=random.Random(127);cases=[];hist=[]
    for _ in range(200):
        d=fixture(r);p=digest(d);v=project(d,p);oracle(d,v);assert v==project(d,p,indexed=False);cases.append(v)
    for name,f,p in historical():
        if name=='civil':hist.append(historical_registry(f,p))
    assert len(hist)==11
    return dict(cases=cases,historical=hist,explicit=explicit())
def cost():
    d=fixture(random.Random(128),80);args=(d,digest(d));ref=project(*args,indexed=False);assert ref==project(*args);pairs=[]
    for i in range(5):
        row={}
        for b in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();out=[project(*args,indexed=b) for _ in range(30)];row[str(b)]=time.perf_counter_ns()-t;assert all(v==ref for v in out)
        pairs.append(row)
    ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);f=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,median_ratio=med,faster_pairs=f,screen=med<=.9 and f>=4)
if __name__=='__main__': print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))

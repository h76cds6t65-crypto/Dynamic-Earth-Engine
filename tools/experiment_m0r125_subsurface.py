import json,random,hashlib,statistics,time,sys
from pathlib import Path
from fractions import Fraction
from copy import deepcopy
from src.m0 import digest
from src.subsurface_view_candidate import aggregate,binding,FIELDS,SURFACE
PIN='b3eed314319144fcf9c3f4786008cdf048ab00a7790d597ff72a7cee96e86fbf'
def historical():
    raw=Path('evidence/M0R114-evolution.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    data=json.loads(raw)
    for name,stream in sorted(data['streams'].items()):
        for f,record in zip(stream['frames'],stream['delta'],strict=True):
            assert digest(f)==record['sha256'];yield name,f,record['sha256']
def fixture(r,rows=None,cols=None):
    rows=rows or r.randrange(1,8);cols=cols or r.randrange(1,8);s=r.randrange(1,1000);a=s*s
    g=dict(rows=rows,cols=cols,side_mm=s,area_mm2=a,config_hash=digest([rows,cols,s]));base=dict(identity=dict(world='M125-independent-synthetic',profile='fixture',schema=0,branch='offline'),grid=g,source_hash=digest([r.randrange(10**12),g]),version=r.randrange(10),tick_ns=str(r.randrange(10)))
    f=dict(map=base|dict(frame='local-static',synthetic=True),civil=deepcopy(base),cells={})
    for i in range(rows):
        for j in range(cols):
            k=f'r{i}c{j}';o=bool(r.randrange(2));n=dict(id=k,ocean=o,elevation_mm=r.randrange(1,1000));n.update({v:str(r.randrange(10000)) for v in SURFACE});f['cells'][k]=dict(natural=n,registry=dict(ocean=o,area_mm2=a))
    e=dict(binding=binding(f),kind='synthetic_explicit_stock_fixture',layers={})
    for i,k in enumerate(FIELDS):
        e['layers'][k]=dict(unit='ng',band_mm=[-1000*(i+1),-1000*i],rows=[[c,r.randrange(10)] for c in f['cells'] if r.randrange(3)])
    return f,digest(f),e,digest(e)
def oracle(f,e,result):
    a=f['map']['grid']['area_mm2'];ids=set(f['cells']);seen=set();factor=result['factor']
    for block in result['blocks']:
        i,j=block['origin_rc'];nr,nc=block['shape_rc'];ks={f'r{y}c{x}' for y in range(i,i+nr) for x in range(j,j+nc)}
        assert ks==set(block['cells']) and not seen&ks and block['area_mm2']==len(ks)*a;seen|=ks
        ns=[f['cells'][k]['natural'] for k in ks];s=block['surface'];assert all(s[k]==sum(int(n[k]) for n in ns) for k in SURFACE)
        assert Fraction(*s['elevation_mm'])==Fraction(sum(n['elevation_mm'] for n in ns),len(ns));assert s['ocean_area_mm2']==sum(n['ocean'] for n in ns)*a
        for key,l in block['subsurface'].items():
            src=e['layers'].get(key) if e else None;rr=dict(src['rows']) if src else {};known=ks&rr.keys();assert l['known_area_mm2']==len(known)*a and l['unknown_area_mm2']==len(ks-known)*a
            assert l['band_mm']==(src['band_mm'] if src else None);assert l['known_subtotal']==(sum(rr[k] for k in known) if known else None);assert l['total']==(sum(rr[k] for k in known) if known==ks else None)
    assert seen==ids
    for key in SURFACE:assert sum(b['surface'][key] for b in result['blocks'])==sum(int(v['natural'][key]) for v in f['cells'].values())
    for key in FIELDS:
        rr=dict(e['layers'][key]['rows']) if e and key in e['layers'] else {};assert sum(b['subsurface'][key]['known_subtotal'] or 0 for b in result['blocks'])==sum(rr.values())
def science():
    h=[];cases=[]
    for name,f,pin in historical():
        for factor in (1,2,5):
            v=aggregate(f,pin,factor);oracle(f,None,v);assert v==aggregate(f,pin,factor,indexed=False);h.append(dict(stream=name,version=f['map']['version'],factor=factor,result=v))
    r=random.Random(125)
    for _ in range(200):
        f,p,e,q=fixture(r);factor=r.randrange(1,max(f['map']['grid']['rows'],f['map']['grid']['cols'])+1);v=aggregate(f,p,factor,e,q);oracle(f,e,v);assert v==aggregate(f,p,factor,e,q,indexed=False);cases.append(dict(frame=f,evidence=e,result=v))
    return dict(historical=h,cases=cases,scope='archived surface only; independent synthetic subsurface; no authority integration')
def cost():
    f,p,e,q=fixture(random.Random(126),20,20);data=[(f,p,k,e,q) for k in (1,2,5)*10];baseline=[aggregate(*a,indexed=False) for a in data];assert baseline==[aggregate(*a,indexed=True) for a in data];pairs=[]
    for i in range(5):
        row={}
        for v in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();out=[aggregate(*a,indexed=v) for a in data];row[str(v)]=time.perf_counter_ns()-t;assert out==baseline
        pairs.append(row)
    ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);faster=sum(v<1 for v in ratios);return dict(pairs_ns=pairs,median_ratio=med,faster_pairs=faster,screen=med<=.9 and faster>=4)
if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))

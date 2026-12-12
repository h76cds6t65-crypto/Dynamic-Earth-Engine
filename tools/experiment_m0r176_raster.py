import json,random,statistics,tempfile,time,sys
from fractions import Fraction as F
from dataclasses import replace
from src.m0 import canonical,digest
from src.committed_raster_candidate import rasters,coverage
from src.physical_durable_candidate import World
from src.committed_map_candidate import prepare
from src.synthetic_geometry_candidate import declare
from tools.experiment_m0r172_geometry import setup,fixture,oracle_view,reject
from tools.experiment_m0r166_physical_durable import dump
from tools.experiment_m0r164_biomass import independent_totals

def oracle(g,rect,n,m,r):
    x,y,w,h=rect;a,b,u,v=g['rect'];area=F(w*h,n*m);pixels={k:[] for k in g['points']};total=F(0)
    for j in range(m):
        lo_y=F(y)+F(j*h,m);hi_y=lo_y+F(h,m)
        for i in range(n):
            lo_x=F(x)+F(i*w,n);hi_x=lo_x+F(w,n)
            overlap=max(F(0),min(hi_x,a+u)-max(lo_x,a))*max(F(0),min(hi_y,b+v)-max(lo_y,b));total+=overlap
            assert F(r['land_overlap_numerators'][j][i],r['pixel_area_denominator'])==overlap/area
            for k,(px,py,_) in g['points'].items():
                if lo_x<=px<hi_x and lo_y<=py<hi_y:pixels[k].append([j,i])
    assert all(len(v)<=1 for v in pixels.values())
    assert r['anchor_pixels']=={k:v[0] if v else None for k,v in pixels.items()}
    assert total==max(0,min(x+w,a+u)-max(x,a))*max(0,min(y+h,b+v)-max(y,b))

def check(d,i):
    c,s,g,decl,path,rows,identity,head,cap,states,before=setup(d,i);x,y,w,h=g['rect'];args=(decl,cap,identity,head,decl.pin,cap.pin)
    req=tuple((q,r,n,m) for q in range(3) for r,n,m in (([x,y,w,h],3,7),([x+w,y,w,h],4,4),([x-1,y-1,w+2,h+2],5,3),([x-w,y-h,w,h],2,2),([x+w//2,y+h//2,1,1],1,1),([x-w,y-h,3*w,3*h],7,5)))+((99,[x,y,w,h],1,1),)
    out=rasters(*args,req);assert out==rasters(*args,req,separable=False);p=prepare(cap,identity,head)
    for (q,r,n,m),v in zip(req,out):
        if q==99:assert v is None;continue
        st=states[q];oracle(g,r,n,m,v);_,unknown,stocks=oracle_view(g,st,r)
        assert {a['id']:a['water_ng'] for a in v['stocks']}==stocks and len(v['stocks'])==len(stocks)
        assert {a['id'] for a in v['stocks'] if a['spatial_support'] is None}==set(unknown)
        assert sum(stocks.values())==independent_totals(st['state'])['water']
        assert (v['seq'],v['version'],v['tick'],v['state_pin'])==(q,st['state']['land']['version'],st['state']['land']['tick'],digest(st))
        expected=[]
        if q:
            receipt=json.loads(rows['journal'][q-1][3]);assert rows['journal'][q-1][0]==q
            for k,(a,b,z,t) in enumerate(receipt['native']['stages'],1):expected.append(dict(seq=q,stage=k,start_tick=a,end_tick=b,start_version=z,end_version=t,receipt_pin=digest(receipt),kind='INTERVAL_EVIDENCE_NOT_SNAPSHOT'))
            assert expected[0]['start_tick']==states[q-1]['state']['land']['tick'] and expected[-1]['end_tick']==v['tick']
        assert v['interval_evidence']==expected==[z for z in p['timeline'] if z['seq']==q]
    other,other_s,_,other_g=fixture((i+1)%4);foreign=declare(other,other_s,other_g)
    rejects=sum(reject(f) for f in [lambda:rasters(decl,cap,identity,head,decl.pin,'wrong',req),lambda:rasters(decl,cap,'wrong',head,decl.pin,cap.pin,req),lambda:rasters(decl,cap,identity,'wrong',decl.pin,cap.pin,req),lambda:rasters(foreign,cap,identity,head,foreign.pin,cap.pin,req),lambda:rasters(decl,replace(cap,payload='{}'),identity,head,decl.pin,cap.pin,req),lambda:rasters(*args,((0,[0,0,1,1],65,1),)),lambda:rasters(*args,((0,[0,0,0,1],1,1),)),lambda:rasters(*args,((True,[0,0,1,1],1,1),)),lambda:rasters(*args,()),lambda:rasters(*args,((0,[0,0,1,1],1,1),)*65)])
    assert path.read_bytes()==before;world=World(path,c,s)
    try:assert dump(world)==rows
    finally:world.close()
    assert path.read_bytes()==before
    return dict(views=out,rejected=rejects,db_unchanged=True)

def science():
    with tempfile.TemporaryDirectory() as d:records=[check(d,i) for i in range(4)]
    rng=random.Random(176);samples=[];_,_,_,g=fixture(2)
    for _ in range(200):
        r=[rng.randrange(-20000000,20000000),rng.randrange(-20000000,20000000),rng.randrange(1,30000000),rng.randrange(1,30000000)];n,m=rng.randrange(1,12),rng.randrange(1,12);v=coverage(g,r,n,m);assert v==coverage(g,r,n,m,separable=False);oracle(g,r,n,m,v);samples.append(v)
    return dict(cases=4,commits=8,native_stages=56,snapshots=12,views=72,missing=4,random_cases=200,rejected=sum(v['rejected'] for v in records),db_unchanged=4,pixels=sum(v['cols']*v['rows'] for r in records for v in r['views'] if v)+sum(v['cols']*v['rows'] for v in samples),records=records,samples=samples)

def cost():
    with tempfile.TemporaryDirectory() as d:
        c,s,g,decl,path,rows,identity,head,cap,states,before=setup(d,2);x,y,w,h=g['rect'];args=(decl,cap,identity,head,decl.pin,cap.pin);req=tuple((i%3,[x+i,y,w,h],32,32) for i in range(8));ref=rasters(*args,req,separable=False);pairs=[]
        for i in range(5):
            p={}
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for _ in range(5):assert rasters(*args,req,separable=mode)==ref
                p[str(mode)]=time.perf_counter_ns()-t
            pairs.append(p)
        ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(a<1 for a in ratios);return dict(pairs_ns=pairs,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4,calls_per_side=5,requests_per_call=8,cols=32,rows=32)
if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))

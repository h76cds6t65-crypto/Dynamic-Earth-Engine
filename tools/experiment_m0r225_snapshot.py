import copy, gc, statistics, sys, tempfile, time, tracemalloc
from pathlib import Path
from src.m0 import canonical, digest, Rejected
from src.common_world_snapshot_candidate import publication,view
from src.versioned_spherical_support_candidate import declare
from src.rotated_support_candidate import source_pin
from src.deep_frame_reference import Stamp,EPOCH
from tools.experiment_m0r223_common_time import opened,validate
from tools.experiment_m0r166_physical_durable import dump
from tools.experiment_m0r206_membership import point,oracle,Z

COORDS=((1000,179500),(1000,-179500),(1000,1000),(3000,0),(0,180000))
VIEWS=(COORDS,tuple(reversed(COORDS)),COORDS)
def fixture(c, n):
    # Metadata pins generated from independent preflight expected receipts (not view output).
    import json
    rows=c.expected[:n];last={k:json.loads(v) for k,v in rows[-1].items()}
    p=dict(coordinator=c.pin,sequence=n,tick_ns=next(iter(last.values()))['end_tick'],receipt_pins={k:digest(r) for k,r in last.items()},ledger_pin=digest(rows))
    ds={};spec={}
    for i,k in enumerate(sorted(last)):
        b=dict(world=c.pin+':'+k,frame='synthetic-body-fixed',datum='nominal-sphere-6371000m',version=n,tick_ns=p['tick_ns'])
        if (n+i)%3==0:
            ds[k]=declare(b);spec[k]=None;continue
        rect=(0,2000,179000,3000) if n==1 else (0,2000,0,2000)
        cells=sorted({cell for lat,lon in COORDS for _,cell,_ in oracle(rect,lat,lon)})
        stocks={cell:(0 if j%2==0 else 10) for j,cell in enumerate(cells) if (j+i)%3!=2}
        stamp=Stamp(EPOCH,b['tick_ns']);args=(b,rect,stocks,source_pin(b,rect,stocks),True,Z,0.,stamp,stamp.advance(1))
        ds[k]=declare(b,args);spec[k]=(rect,stocks)
    return dict(publication=p,declaration_pins={k:d.pin for k,d in ds.items()}),ds,spec

def points(coords):return tuple(point(a,b,Z,0.) for a,b in coords)
def oracle_view(spec,coords):
    if spec is None:return tuple(('unknown_support',None) for _ in coords)
    rect,stocks=spec;out=[]
    for a,b in coords:
        h=oracle(rect,a,b)
        out.append(('declared_hits',tuple((i,c,k,'unknown_stock' if c not in stocks else 'known_zero' if stocks[c]==0 else 'known_positive') for i,c,k in h)) if h else ('outside_declared_support',()))
    return tuple(out)

def state(c,w):return (c.db.execute('SELECT * FROM barrier ORDER BY seq').fetchall(),{k:dump(v) for k,v in w.items()})
def reject(fn):
    try:fn()
    except (ValueError,TypeError) as e:return str(e)
    raise AssertionError('bad input accepted')

def science():
    result=[]
    with tempfile.TemporaryDirectory() as d:
        for n in (2,4):
            root=Path(d)/str(n);root.mkdir();s,w,p,r,c=opened(root,n)
            with s:
                bad=[reject(lambda:publication(c))];history=[];prev=None
                for seq in (1,2,3):
                    if seq==2:
                        c.db.execute('INSERT INTO barrier VALUES(2,?,NULL)',(canonical(p[1]),));w['d0'].execute(p[1]['d0'])
                        t,ds,_=fixture(c,1);assert view(c,t,ds,tuple(map(points,VIEWS)))==prev
                        t2,ds2,_=fixture(c,2);bad.append(reject(lambda:view(c,t2,ds2,(points(COORDS),))))
                    a=c.advance();validate(a,r);t,ds,spec=fixture(c,seq);before=state(c,w)
                    out=view(c,t,ds,tuple(map(points,VIEWS)));assert out==view(c,t,ds,tuple(map(points,VIEWS)),batched=True)
                    for k,frames in out['domains'].items():
                        for frame,coords in zip(frames,VIEWS,strict=True):assert frame['points']==oracle_view(spec[k],coords)
                        assert frames[0]==frames[2]
                    assert state(c,w)==before and out['publication']==t['publication']
                    bad.append(reject(lambda:view(c,t,{k:v for k,v in ds.items() if k!='d0'},(points(COORDS),))))
                    wrong=copy.deepcopy(t);wrong['declaration_pins']['d0']='wrong';bad.append(reject(lambda:view(c,wrong,ds,(points(COORDS),))))
                    wrong=copy.deepcopy(t);wrong['publication']['tick_ns']+=1;bad.append(reject(lambda:view(c,wrong,ds,(points(COORDS),))))
                    wrong=dict(ds);wrong['d0']=ds['d1'];bad.append(reject(lambda:view(c,t,wrong,(points(COORDS),))))
                    if seq>1:
                        old,ods,_=fixture(c,seq-1);bad.append(reject(lambda:view(c,old,ods,(points(COORDS),))))
                    assert state(c,w)==before;prev=out;history.append(out)
                result.append(dict(domains=n,history=history,rejections=bad,partial_revisit_equal=True,read_only=True))
    return result

def cost():
    with tempfile.TemporaryDirectory() as d:
        s,w,p,r,c=opened(Path(d),4)
        with s:
            for _ in range(3):c.advance()
            t,ds,_=fixture(c,3);q=tuple(points(COORDS)*8 for _ in range(12));ref=view(c,t,ds,q);pairs=[];peaks={}
            for i in range(5):
                row={}
                for mode in ((False,True) if i%2==0 else (True,False)):
                    gc.collect();start=time.perf_counter_ns();got=view(c,t,ds,q,batched=mode);row[str(mode)]=time.perf_counter_ns()-start;assert got==ref
                pairs.append(row)
            for mode in (False,True):
                gc.collect();tracemalloc.start();got=view(c,t,ds,q,batched=mode);peaks[str(mode)]=tracemalloc.get_traced_memory()[1];tracemalloc.stop();assert got==ref
            ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);wins=sum(x<1 for x in ratios)
            return dict(pairs_ns=pairs,median_ratio=m,wins=wins,peaks=peaks,adopt=m<=.95 and wins>=4 and peaks['True']<=1.05*peaks['False'],digest=digest(ref))
if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))

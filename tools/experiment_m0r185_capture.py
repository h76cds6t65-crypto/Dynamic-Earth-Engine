"""Matched actual M167 fresh capture vs M185, full prefix and independent oracle."""
import json, sqlite3, tempfile, time, statistics, tracemalloc, sys
from pathlib import Path
from contextlib import closing
from src.m0 import canonical,digest
from src.committed_map_candidate import capture,prepare
from src.streaming_capture_candidate import capture_streaming
from src.physical_durable_candidate import World
from tools.experiment_m0r175_history import make_history,copy_db,reject,LENGTHS
from tools.experiment_m0r166_physical_durable import dump
from tools.experiment_m0r164_biomass import independent_totals

FNS=(capture,capture_streaming)
CONTROLS=("UPDATE head SET pin='bad'", "UPDATE journal SET receipt='{}' WHERE seq=1", "DELETE FROM outbox WHERE seq=1", "UPDATE outbox SET receipt='{}' WHERE seq=1", "INSERT INTO outbox VALUES(999,'extra')", "UPDATE checkpoint SET pin='bad' WHERE seq=0", "INSERT INTO checkpoint VALUES(999,'bad')", "UPDATE outbox SET receipt=NULL WHERE seq=1")

def build(d,i,n):
    p=Path(d)/f'world{i}.db'; c,s,final,cmds,receipts,rows=make_history(p,i,n)
    return p,c,s,final,receipts,rows,p.read_bytes()

def run(a,fn):
    p,c,s,final,_,_,_=a
    return fn(p,c,s,digest(final))

def check(a):
    p,c,s,final,receipts,rows,before=a
    x,y=[run(a,fn) for fn in FNS];assert x==y
    w=World(p,c,s)
    try: assert dump(w)==rows and w.verify()==final; identity=w.identity
    finally:w.close()
    z=prepare(y,identity,digest(final));states=[s]+[json.loads(r)['native']['state'] for r in receipts]
    assert len(z['snapshots'])==len(states)
    expected=[]
    for seq,(st,snap) in enumerate(zip(states,z['snapshots'])):
        l=st['state']['land']; assert (snap['seq'],snap['tick'],snap['version'],snap['pin'])==(seq,l['tick'],l['version'],digest(st));assert independent_totals(st['state'])==independent_totals(s['state'])
        water=l['water']; native=st['state']; want={'land/'+k:v for k,v in water.items()}|{'river/'+k:v for k,v in native['river'].items()}|{'ocean/'+k:v['water_ng'] for k,v in native['ocean'].items()}
        assert {r['id']:r['water_ng'] for r in snap['rows'] if r['kind']=='free'}==want
        assert snap['free_water_ng']==sum(want.values())
        if seq:
            r=json.loads(receipts[seq-1]); expected.extend(dict(seq=seq,stage=i,start_tick=a,end_tick=b,start_version=v,end_version=w,receipt_pin=digest(r),kind='INTERVAL_EVIDENCE_NOT_SNAPSHOT') for i,(a,b,v,w) in enumerate(r['native']['stages'],1))
    assert z['timeline']==expected
    assert p.read_bytes()==before
    return dict(commits=len(receipts),snapshots=len(states),stages=len(expected),capture_pin=x.pin,db_bytes=len(before),payload_bytes=len(x.payload.encode()),logical_pin=digest(rows))

def science():
    out=[];rejected=0
    with tempfile.TemporaryDirectory() as d:
        for i,n in enumerate(LENGTHS):
            a=build(d,i,n);out.append(check(a));p,c,s,final,_,_,before=a
            for k,sql in enumerate(CONTROLS):
                q=Path(d)/f'bad{i}-{k}';copy_db(p,q)
                with closing(sqlite3.connect(q)) as db,db: db.execute(sql)
                damaged=q.read_bytes()
                for fn in FNS: rejected+=reject(lambda:fn(q,c,s,digest(final)))
                assert q.read_bytes()==damaged
            for fn in FNS:
                rejected+=reject(lambda:fn(p,c,s,'bad'))
                rejected+=reject(lambda:fn(p,c,dict(s,contact={}),digest(final)))
            assert p.read_bytes()==before
    return dict(records=out,rejected=rejected)

def cost():
    profiles=[];pairs=[]
    with tempfile.TemporaryDirectory() as d:
        for i,n in enumerate(LENGTHS):
            a=build(d,i,n);ref=run(a,capture);peak={};ns={}
            for k,fn in enumerate(FNS):
                t=time.perf_counter_ns();assert run(a,fn)==ref;ns[str(k)]=time.perf_counter_ns()-t
                tracemalloc.start();assert run(a,fn)==ref;_,peak[str(k)]=tracemalloc.get_traced_memory();tracemalloc.stop()
            if i==len(LENGTHS)-1:
                for j in range(5):
                    pair={}
                    for k in ([0,1] if j%2==0 else [1,0]):
                        t=time.perf_counter_ns()
                        for _ in range(2):assert run(a,FNS[k])==ref
                        pair[str(k)]=time.perf_counter_ns()-t
                    pairs.append(pair)
            assert a[0].read_bytes()==a[-1];profiles.append(dict(commits=n+1,db_bytes=len(a[-1]),ns=ns,python_peak_bytes=peak))
    ratios=[p['1']/p['0'] for p in pairs];med=statistics.median(ratios);fast=sum(r<1 for r in ratios);memory=profiles[-1]['python_peak_bytes']['1']/profiles[-1]['python_peak_bytes']['0']
    return dict(profiles=profiles,pairs_ns=pairs,median_ratio=med,faster_pairs=fast,memory_ratio=memory,calls_per_side=2,adopted=(med<=1.05 and memory<=.75) or (med<=.95 and fast>=4 and memory<=1))

if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))

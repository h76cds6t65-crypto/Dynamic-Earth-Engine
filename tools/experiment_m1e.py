"""Local numerical and exact-equivalence comparison, not physical validation."""
import json, time, statistics, tempfile, pathlib
from copy import deepcopy
from src import adaptive as a, sediment as b
from src.m0 import digest
from src.m0_v9 import World, command

def initial(level=0):
    x=a.genesis();a.change(x,0,5000);a.change(x,0,level);return x

def run(dt,adaptive=False,reuse=True):
    x=initial();trials=0;rejected=0;accepted=0;t=time.perf_counter(); receipts=[]
    for i in range(5*a.NS//dt):
        r=a.step(x,i*dt,(i+1)*dt,_reuse=reuse) if adaptive else b.step(x,i*dt,(i+1)*dt)
        if adaptive:
            trials+=r['trials'];rejected+=r['rejected'];accepted+=len(r['accepted']);receipts.append(r)
    a.verify(x,5*a.NS)
    return dict(seconds=time.perf_counter()-t,dt_ns=dt,adaptive=adaptive,trials=trials,rejected=rejected,accepted=accepted,hash=digest(x),receipt_hash=digest(receipts),state=x)

def committed():
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'world.db')
        try:
            def op(name,**kw):
                x=w.snapshot();return w.execute('coordinator',command(str(x['version']),x['version'],name,**kw),x['generation'])
            op('sea_level',level_mm=5000);op('sea_level',level_mm=0);start=w.verify()['natural']
            for i in range(5):op('step',to=(i+1)*a.NS)
            end=w.verify()['natural'];return dict(initial=start,final=end,checkpoint=w.checkpoint())
        finally:w.close()

def main():
    coarse=run(a.NS);ref=run(a.NS//16);fine=run(a.NS,True)
    for r in (coarse,fine):
        r['export_error_ng']=abs(r['state']['sediment_out_ng']-ref['state']['sediment_out_ng'])
        r['max_bed_error_mm']=max(abs(v-ref['state']['elevation_mm'][k]) for k,v in r['state']['elevation_mm'].items())
    assert fine['export_error_ng']<coarse['export_error_ng'] and fine['max_bed_error_mm']<=coarse['max_bed_error_mm']
    pairs=[]
    for i in range(5):
        runs={}
        for reuse in ([False,True] if i%2==0 else [True,False]):
            r=run(a.NS,True,reuse);runs[str(reuse)]={k:r[k] for k in ('seconds','hash','receipt_hash','trials','rejected','accepted')}
        assert runs['False']['hash']==runs['True']['hash'] and runs['False']['receipt_hash']==runs['True']['receipt_hash'];pairs.append(runs)
    c=committed();assert digest(c['final'])==fine['hash']
    print(json.dumps(dict(fixture='5s synthetic high-water then retreat to 0mm; fine-step approximation, not exact solution',coarse=coarse,reference=ref,adaptive=fine,paired_same_process=pairs,median_no_reuse_s=statistics.median(x['False']['seconds'] for x in pairs),median_reuse_s=statistics.median(x['True']['seconds'] for x in pairs),committed=c),indent=2))
if __name__=='__main__':main()

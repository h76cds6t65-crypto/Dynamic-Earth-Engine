"""Native E088 transaction/recovery integration, local evidence only."""
import copy, json, pathlib, subprocess, sys, tempfile, statistics, time, tracemalloc
from src import m0_v19 as r, owner_contract as owner, core_recovery_audit as a, road_villages as v
from src.m0 import Rejected, digest
from tools.experiment_m0r02 import boundary, submissions
from tools.experiment_m0r247_e088 import T, STOCK, DEMAND, claims
from src.admission_audit import audit
ROOT=pathlib.Path(__file__).resolve().parents[1]

def cmds():
    seed=submissions(boundary('seed','input','A',70000,4*(STOCK-70000)))
    shares=v.allocate(DEMAND,STOCK)
    return [('coordinator',owner.compile_step('seed-100t',0,0,T,seed),1),('coordinator',owner.compile_step('allocate',1,T,2*T,claims(shares)),1),('admin',r.command('rotate-after-allocation',2,'rotate'),1)]

def normal(w,i):
    if i==0:return owner.execute(w,'seed-100t',0,0,T,submissions(boundary('seed','input','A',70000,4*(STOCK-70000))),1)
    if i==1:return owner.execute(w,'allocate',1,T,2*T,claims(v.allocate(DEMAND,STOCK)),1)
    actor,p,g=cmds()[i];return w.execute(actor,p,g)

def reject(w,fn,reason):
    pre=a.snapshot(w)
    try:fn()
    except Rejected as exc:
        assert reason in str(exc),(reason,str(exc))
        result=str(exc)
    else:raise AssertionError('expected rejection '+reason)
    assert a.snapshot(w)==pre
    return result

def child(path,i,stage):
    w=r.World(path)
    try:
        actor,p,g=cmds()[i];w.execute(actor,p,g,_crash=stage)
    finally:w.close()

def launch(*args):
    p=subprocess.run([sys.executable,'-m','tools.experiment_m0r248_integration',*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=30)
    assert not p.stdout and not p.stderr,(p.returncode,p.stdout,p.stderr)
    return p.returncode

def pair(w,once=False):
    snap=a.snapshot(w)
    return snap,{k:digest(value) for k,value in snap.items()} if once else a.fingerprints(w)

def fixture(root):
    root=pathlib.Path(root); b=root/'baseline.db'; f=root/'fault.db'; prefixes=[]; receipts=[]; evidence=[]
    w=r.World(b)
    try:
        prefixes.append(a.snapshot(w))
        for i in range(3):
            receipts.append(normal(w,i));prefixes.append(a.snapshot(w))
        w.checkpoint(); inbox=r.Inbox(root/'baseline-inbox.db')
        try:assert w.deliver(inbox)==3; expected_inbox=list(inbox.db.execute('SELECT * FROM inbox19 ORDER BY version'))
        finally:inbox.close()
        expected=a.snapshot(w); hashes=a.fingerprints(w)
    finally:w.close()
    w=r.World(f);w.close()
    for i,(actor,p,g) in enumerate(cmds()):
        before=launch('child',f,i,'before');assert before==81
        w=r.World(f)
        try:
            assert a.snapshot(w)==prefixes[i]
            if i==1:overcommit=reject(w,lambda:owner.execute(w,'overcommit',1,T,2*T,claims(DEMAND),1),'exceeds unreserved inventory')
        finally:w.close()
        after=launch('child',f,i,'after');assert after==82
        w=r.World(f)
        try:
            assert a.snapshot(w)==prefixes[i+1]
            current=w.snapshot()['generation'];stale=reject(w,lambda:w.execute(actor,p,current-1),'stale lease')
            assert w.execute(actor,p,current)==receipts[i]
            conflict=reject(w,lambda:w.execute(actor,dict(p,expected_version=99),current),'idempotency conflict')
            assert a.snapshot(w)==prefixes[i+1]
            evidence.append(dict(i=i,command=p,receipt=receipts[i],before_exit=before,after_exit=after,stale=stale,conflict=conflict,hashes=a.fingerprints(w)))
        finally:w.close()
    assert launch('deliver',f,root/'fault-inbox.db')==83
    w=r.World(f);inbox=r.Inbox(root/'fault-inbox.db')
    try:
        assert inbox.count()==1 and w.db.execute('SELECT sum(acked) FROM outbox19').fetchone()[0]==0
        assert w.deliver(inbox)==3 and w.deliver(inbox)==0
        assert list(inbox.db.execute('SELECT * FROM inbox19 ORDER BY version'))==expected_inbox
        w.checkpoint();assert a.snapshot(w)==expected and a.fingerprints(w)==hashes
        s=w.verify();shares=v.allocate(DEMAND,STOCK);assert s['stock']['water']=={'A':0,'B':30000+shares['internal']}
        residual=sum(s['stock']['water'].values())+s['boundary']['water']['out']-s['boundary']['water']['in']-100000;assert residual==0
    finally:w.close();inbox.close()
    import hashlib
    before=hashlib.sha256(f.read_bytes()).hexdigest(); dst=root/'recovered.db';assert r.recover_copy(f,dst)==expected['state'];assert hashlib.sha256(f.read_bytes()).hexdigest()==before
    w=r.World(dst)
    try:assert a.snapshot(w)==expected
    finally:w.close()
    return dict(events=evidence,overcommit=overcommit,exact_prefixes=6,crash_exits=7,retries=3,stale_rejections=3,conflict_rejections=3,inbox_rows=3,residual_g=residual,allocated_g=sum(shares.values()),final_hashes=hashes,inbox_hash=digest(expected_inbox),recover_copy_equal=True)

def science():
    with tempfile.TemporaryDirectory() as d:result=fixture(d)
    report=audit(ROOT);assert report['admission']=='BLOCKED' and len(report['open_prerequisites'])==44
    return dict(fixture=result,local_scope={k:'PASS_FIXTURE' for k in ['E009','E010','E088','E290','E291']},formal='NOT_RUN',formal_E=report['formal_E'],formal_PLAY=report['formal_PLAY'],open_prerequisites=len(report['open_prerequisites']))

def cost():
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d)/'bench.db';w=r.World(p)
        try:
            for i in range(3):normal(w,i)
            w.checkpoint();expected=pair(w);assert pair(w,True)==expected
            pairs=[];peaks=[]
            for i in range(5):
                row={}
                for mode in ([False,True] if i%2==0 else [True,False]):
                    start=time.perf_counter_ns(); out=[pair(w,mode) for _ in range(12)];row[str(mode)]=time.perf_counter_ns()-start;assert all(x==expected for x in out)
                pairs.append(row)
            for mode in [False,True]:
                tracemalloc.start();out=[pair(w,mode) for _ in range(12)];peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop();assert all(x==expected for x in out)
            ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
            return dict(pairs_ns=pairs,median_ratio=med,wins=wins,peaks=peaks,adopt=med<=.90 and wins>=4 and peaks[1]<=1.10*peaks[0],scope='quiescent evidence snapshot only; no native speedup')
        finally:w.close()

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='child':child(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif len(sys.argv)>1 and sys.argv[1]=='deliver':
        w=r.World(sys.argv[2]);inbox=r.Inbox(sys.argv[3]);w.deliver(inbox,_crash=True)
    else:print(json.dumps(cost() if '--cost' in sys.argv else science(),ensure_ascii=False,sort_keys=True,indent=2))

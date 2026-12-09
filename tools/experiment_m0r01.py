"""Executable fixed fixture; child modes exit at real runtime fault hooks."""
import sys, tempfile, subprocess, json, time, statistics, pathlib, sqlite3, os
from src import m0_v19 as r, delegation as d, core_recovery_audit as a
from src.m0 import canonical,digest,Rejected
C=d.CYCLE

def commands():
    items=[('admin','delegate',dict(plan_id='farm-plan',principal='alice',expires=4*C,budget=dict(d.zero(),material_g=2,work_slots=2),actions=[dict(op='build',due=C,args=dict(project_id='farm',plot='r3c2',kind='farm'))])),('alice','offer',dict(contract_id='trade',seller='A',buyer='B',grain_g=2,price=3,expiry=4*C)),('bob','accept',dict(contract_id='trade')),('coordinator','step',dict(to=C)),('alice','dispatch',dict(contract_id='trade')),('coordinator','step',dict(to=2*C)),('coordinator','step',dict(to=3*C)),('admin','rotate',{}),('coordinator','step',dict(to=4*C))]
    return [(actor,r.command('fixture-'+str(i),i,op,**args),1 if i<8 else 2) for i,(actor,op,args) in enumerate(items)]

def child(path,i,stage):
    w=r.World(path)
    try:
        actor,p,g=commands()[i];w.execute(actor,p,g,_crash=stage)
    finally:w.close()

def launch(*args):
    p=subprocess.run([sys.executable,'-m','tools.experiment_m0r01',*map(str,args)],capture_output=True,text=True,timeout=30)
    return dict(args=list(map(str,args[1:])),exit=p.returncode,stdout=p.stdout,stderr=p.stderr)

def reject(fn,reason):
    try:fn()
    except Rejected as exc:
        if reason not in str(exc):raise AssertionError((reason,str(exc))) from exc
        return str(exc)
    raise AssertionError('expected rejection '+reason)

def exercise(root):
    root=pathlib.Path(root); baseline=root/'baseline.db'; fault=root/'fault.db'; receipts=[]; prefixes=[]; evidence=[]
    w=r.World(baseline)
    try:
        prefixes.append(a.snapshot(w))
        for actor,p,g in commands():
            receipts.append(w.execute(actor,p,g));prefixes.append(a.snapshot(w))
        w.checkpoint();inbox=r.Inbox(root/'base-inbox.db')
        try:assert w.deliver(inbox)==9; expected_inbox=list(inbox.db.execute('SELECT * FROM inbox19 ORDER BY version'))
        finally:inbox.close()
        expected=a.snapshot(w)
    finally:w.close()
    w=r.World(fault);w.close()
    for i,(actor,p,g) in enumerate(commands()):
        before=launch('child',fault,i,'before');assert before['exit']==81,before
        w=r.World(fault)
        try:assert a.snapshot(w)==prefixes[i]
        finally:w.close()
        after=launch('child',fault,i,'after');assert after['exit']==82,after
        w=r.World(fault)
        try:
            assert a.snapshot(w)==prefixes[i+1]; current=w.snapshot()['generation']
            stale=reject(lambda:w.execute(actor,p,0 if current==1 else 1),'stale lease')
            assert w.execute(actor,p,current)==receipts[i]
            conflict=reject(lambda:w.execute(actor,dict(p,expected_version=99),current),'idempotency conflict')
            assert a.snapshot(w)==prefixes[i+1]
            evidence.append(dict(index=i,actor=actor,payload=p,receipt=receipts[i],before=before,after=after,stale=stale,conflict=conflict,hashes=a.fingerprints(w)))
        finally:w.close()
    f=launch('deliver',fault,root/'fault-inbox.db');assert f['exit']==83,f
    w=r.World(fault);inbox=r.Inbox(root/'fault-inbox.db')
    try:
        assert inbox.count()==1; assert w.db.execute('SELECT sum(acked) FROM outbox19').fetchone()[0]==0
        assert w.deliver(inbox)==9;assert w.deliver(inbox)==0
        assert list(inbox.db.execute('SELECT * FROM inbox19 ORDER BY version'))==expected_inbox
        w.checkpoint();assert a.snapshot(w)==expected; hashes=a.fingerprints(w)
        s=w.verify();assert s['trade']['contracts']['trade']['status']=='DELIVERED';assert s['land']['projects']['farm']['status']=='COMPLETE';assert s['trade']['tokens']=={'A':23,'B':17}
    finally:w.close();inbox.close()
    import hashlib
    source=hashlib.sha256(fault.read_bytes()).hexdigest(); dst=root/'recovered.db'; assert r.recover_copy(fault,dst)==expected['state'];assert hashlib.sha256(fault.read_bytes()).hexdigest()==source
    w=r.World(dst)
    try:assert a.snapshot(w)==expected
    finally:w.close()
    return dict(events=evidence,outbox_crash=f,final_hashes=hashes,inbox_hash=digest(expected_inbox),source_sha256=source,final_state_summary=dict(version=s['version'],tick=s['tick'],generation=s['generation'],tokens=s['trade']['tokens'],contract=s['trade']['contracts']['trade']['status'],farm=s['land']['projects']['farm']['status']),exact_prefix_comparisons=18,exact_retries=9,inbox_rows=len(expected_inbox))

def benchmark(root):
    w=r.World(pathlib.Path(root)/'bench.db')
    try:
        for i in range(128):w.execute('admin',r.command('rotate-'+str(i),i,'rotate'),i+1)
        w.verify(); timings=[[],[]]; outputs=[]
        for i in range(5):
            for k in ([0,1] if i%2==0 else [1,0]):
                fn=(a.outbox_equal_reference,a.outbox_equal_sql)[k];start=time.perf_counter_ns();vals=[fn(w.db) for _ in range(100)];timings[k].append((time.perf_counter_ns()-start)/1e6);assert all(vals);outputs.append(digest(vals))
        assert len(set(outputs))==1
        med=[statistics.median(t) for t in timings];return dict(rows=128,repeats=100,raw_ms=timings,median_ms=med,reduction_pct=(1-med[1]/med[0])*100,output_hash=outputs[0])
    finally:w.close()

def main():
    if len(sys.argv)>1 and sys.argv[1]=='child':child(sys.argv[2],int(sys.argv[3]),sys.argv[4]);return
    if len(sys.argv)>1 and sys.argv[1]=='deliver':
        w=r.World(sys.argv[2]);inbox=r.Inbox(sys.argv[3]);w.deliver(inbox,_crash=True);return
    with tempfile.TemporaryDirectory() as root:
        result=dict(fixture=exercise(root),benchmark=benchmark(root),python=sys.version,sqlite=sqlite3.sqlite_version,formal='NOT_RUN');print(json.dumps(result,indent=2))
if __name__=='__main__':main()

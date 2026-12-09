import json, tempfile, pathlib, statistics, time, sys, sqlite3, itertools, copy
from src import owner_contract as a, m0_v19 as r, coupling as c, core_recovery_audit as audit
from src.m0 import digest, Rejected
C=250_000_000

def transfer(pid,kind='water',rate=40,after=(),extra=(),values=None):
    owner=r.base.REGISTRY[kind]['owner'];x,y=values or ((70000,30000) if kind=='water' else (12000,8000))
    return c.proposal(pid,owner,[c.read(kind,'A',x),c.read(kind,'B',y),*extra],[c.write(kind,'A'),c.write(kind,'B')],c.flow(kind,owner,'g',r.FRAME,'A','B',rate),after)

def boundary(pid,mode,account,stock,rate):
    return c.proposal(pid,'HYD',[c.read('water',account,stock)],[c.write('water',account)],c.flow('water','HYD','g',r.FRAME,account if mode=='output' else '',account if mode=='input' else '',rate,mode))

def submissions(*rows,**kw):
    return [(a.MODULES[q['owner']],a.packet(a.MODULES[q['owner']],q,**kw)) for q in rows]

def valid():
    return submissions(transfer('hyd'),transfer('civ','grain',8,after=['hyd'],extra=[c.read('water','B',30010)]))

def reject(w,fn):
    before=audit.snapshot(w)
    try:fn()
    except Rejected as e:message=str(e)
    else:raise AssertionError('unexpected success')
    assert audit.snapshot(w)==before
    return message

def exercise(root):
    root=pathlib.Path(root); states=[]; receipts=[]; baseline=None
    for i,ps in enumerate([valid(),list(reversed(valid())),valid()]):
        w=r.World(root/f'valid{i}.db')
        try:
            cmd=a.compile_step('coupled',0,0,C,ps)
            receipt=a.execute(w,'coupled',0,0,C,ps,1) if i<2 else w.execute('coordinator',cmd,1)
            assert a.execute(w,'coupled',0,0,C,ps,1)==receipt
            s=w.verify();assert s['stock']=={'water':{'A':69990,'B':30010},'grain':{'A':11998,'B':8002}}
            w.checkpoint();states.append(audit.fingerprints(w));receipts.append(digest(receipt));baseline=s['stock']
        finally:w.close()
    assert len({digest(s) for s in states})==1 and len(set(receipts))==1
    w=r.World(root/'boundary.db')
    try:
        rec=a.execute(w,'boundary',0,0,C,submissions(boundary('in','input','A',70000,20),boundary('out','output','B',30000,8)),1)
        s=w.verify();assert sum(s['stock']['water'].values())==100003 and s['boundary']['water']=={'in':5,'out':2}
        source_sink=dict(stock=s['stock'],boundary=s['boundary'],receipt_hash=digest(rec))
    finally:w.close()
    w=r.World(root/'negative.db'); negatives={}
    try:
        def go(ps):return a.execute(w,'bad',0,0,C,ps,1)
        for name,key,value in [('schema','schema',18),('module','module','CIV:ledger-v1'),('support','support','global'),('field_version','field_version',2),('source_version','source_version',1),('target_version','target_version',3),('interval','interval',[1,C]),('hash','payload_hash','bad')]:
            ps=valid();ps[0][1][key]=value;negatives[name]=reject(w,lambda:go(ps))
        for name,key,value in [('unit','unit','kg'),('frame','frame','root')]:
            q=transfer('hyd');q['flow'][key]=value;negatives[name]=reject(w,lambda:go(submissions(q)))
        q=transfer('hyd');q['owner']='CIV';negatives['nonowner']=reject(w,lambda:go(submissions(q)))
        negatives['cycle']=reject(w,lambda:go(submissions(transfer('x',after=['y']),transfer('y',after=['x']))))
        negatives['unknown_dependency']=reject(w,lambda:go(submissions(transfer('x',after=['missing']))))
        negatives['unordered']=reject(w,lambda:go(submissions(transfer('x'),transfer('y'))))
        negatives['staged_read']=reject(w,lambda:go(submissions(transfer('hyd'),transfer('civ','grain',8,after=['hyd'],extra=[c.read('water','B',30000)]))))
        # Core, not adapter, rejects noncoordinator and rolls back.
        negatives['noncoordinator']=reject(w,lambda:w.execute('alice',a.compile_step('x',0,0,C,valid()),1))
        w.execute('alice',r.command('reserve',0,'schedule',event_id='reserve',due=2*C,priority=0,move=r.base.movement(amount=69999),reserve=True),1)
        negatives['reserved']=reject(w,lambda:a.execute(w,'bad2',1,0,C,submissions(transfer('hyd'),version=1),1))
    finally:w.close()
    return dict(stock=baseline,equal_fingerprints=states,receipt_hashes=receipts,source_sink=source_sink,negative_rejections=negatives)

def benchmark():
    paths=[x.path for x in a.REGISTRY.rows];results=[[],[]]; hashes=[]
    for i in range(5):
        for k in ([0,1] if i%2==0 else [1,0]):
            start=time.perf_counter_ns();out=[a.REGISTRY.get(p,reference=k==0) for _ in range(1000) for p in paths];results[k].append((time.perf_counter_ns()-start)/1e6);hashes.append(digest([vars(x) for x in out]))
    assert len(set(hashes))==1;med=[statistics.median(v) for v in results]
    return dict(paths=len(paths),sweeps=1000,raw_ms=results,median_ms=med,reduction_pct=100*(1-med[1]/med[0]),output_hash=hashes[0])

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root: result=exercise(root)
    print(json.dumps(dict(fixture=result,benchmark=benchmark(),python=sys.version,sqlite=sqlite3.sqlite_version,formal='NOT_RUN'),indent=2))

import sqlite3,copy,json,statistics,subprocess,sys,tempfile,time,tracemalloc
from pathlib import Path
from contextlib import closing
from src.m0 import canonical,digest,Rejected
from src.advance_request_candidate import AdvanceRequests
from src.request_pin_candidate import read
from tools.experiment_m0r232_request import start,send
from tools.experiment_m0r223_common_time import opened,validate
from tools.experiment_m0r166_physical_durable import dump

IDS=('req-1','req-2','req-3')
def pin(q, receipts, n, owned):
    # Caller-side receipts from successful reference sends; never read the target request log.
    return dict(pin=q.pin,ids=IDS[:owned],published=n,ledger_pin=digest([json.loads(x)['receipt'] for x in receipts[:n]]))
def expected(receipts,n,owned,queries):
    return [dict(status='PUBLISHED' if i<=n else 'PENDING',seq=i,id=IDS[i-1],receipt=receipts[i-1] if i<=n else None) for i in queries]
def state(q,w):
    return dict(request=q.db.execute('SELECT * FROM request ORDER BY seq').fetchall(),meta=q.db.execute('SELECT * FROM meta').fetchall(),barrier=q.c.db.execute('SELECT * FROM barrier ORDER BY seq').fetchall(),native={k:dump(v) for k,v in w.items()})
def reject_unchanged(q,w,fn):
    old=state(q,w)
    try:fn()
    except Rejected as e:
        assert state(q,w)==old
        return str(e)
    raise AssertionError('accepted bad evidence')
def open_n(path,n):
    s,w,p,r,c=opened(path,n)
    try:return s,w,p,r,c,s.enter_context(closing(AdvanceRequests(path/'requests.db',c)))
    except BaseException:s.close();raise

def science():
    results=[]; faults=[]; rejection=[]; old_accept=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d); base_receipts=None; base_state=None; base_plan_pin=None
        for n in (2,4):
            p=root/f'base{n}';p.mkdir();s,w,_,r,c,q=open_n(p,n)
            with s:
                receipts=[]
                # Genesis is validated using a wrong query rejection; no fabricated receipt.
                rejection.append(reject_unchanged(q,w,lambda:read(q,pin(q,[],0,0),(1,))))
                for i in (1,2,3):
                    receipts.append(send(q,i));validate(c.audit(),r)
                    trusted=pin(q,receipts,i,i);query=tuple(range(i,0,-1))+(1,)
                    before=state(q,w);actual=read(q,trusted,query)
                    assert actual==read(q,trusted,query,batched=True)==expected(receipts,i,i,query) and state(q,w)==before
                    results.append(dict(domains=n,barrier=i,queries=query,output=actual))
                if n==2:base_receipts=receipts[:];base_state=state(q,w);base_plan_pin=q.pin
                good=pin(q,receipts,3,3)
                for key,value in [('pin','wrong'),('ledger_pin','wrong'),('published',2),('published',True),('ids',IDS[:2]),('ids',('req-1','req-1','req-3')),('ids',list(IDS)),('ids',('req-2','req-1','req-3'))]:
                    bad=dict(good);bad[key]=value
                    rejection.append(reject_unchanged(q,w,lambda:read(q,bad,(1,))))
                for query in [(0,),(4,),(True,),(),[1]]:rejection.append(reject_unchanged(q,w,lambda:read(q,good,query)))
                # Structurally valid tampering intentionally accepted by prior audit.
                q.db.execute("UPDATE request SET rid='alternate' WHERE seq=1");assert q.audit()[1][0]==(1,'alternate')
                old_accept.append(dict(domains=n,kind='rename',result=reject_unchanged(q,w,lambda:read(q,good,(1,)))))
                q.db.execute("UPDATE request SET rid='req-1' WHERE seq=1")
                q.db.execute("UPDATE request SET rid='temp' WHERE seq=1");q.db.execute("UPDATE request SET rid='req-1' WHERE seq=2");q.db.execute("UPDATE request SET rid='req-2' WHERE seq=1")
                assert q.audit()[1][:2]==[(1,'req-2'),(2,'req-1')]
                old_accept.append(dict(domains=n,kind='swap',result=reject_unchanged(q,w,lambda:read(q,good,(1,2),batched=True))))
                q.db.execute('DELETE FROM request');q.db.executemany('INSERT INTO request VALUES(?,?)',enumerate(IDS,1))
                assert read(q,good,(1,2,3))==expected(receipts,3,3,(1,2,3))
                alternate=p/'alternate.db'
                with closing(sqlite3.connect(alternate)) as db:
                    q.db.backup(db);db.execute('DELETE FROM request');db.executemany('INSERT INTO request VALUES(?,?)',[(i,'alternate-'+str(i)) for i in (1,2,3)]);db.commit()
                with closing(AdvanceRequests(alternate,c)) as other:
                    assert other.audit()[1]==[(i,'alternate-'+str(i)) for i in (1,2,3)]
                    old_accept.append(dict(domains=n,kind='reconstructed',result=reject_unchanged(other,w,lambda:read(other,good,(1,2,3),batched=True))))
                assert read(q,good,(1,2,3))==expected(receipts,3,3,(1,2,3))
        for moment,code in [('request',85),('intent',81),('first',82),('all',83),('publish',84)]:
            p=root/moment;p.mkdir();s,w,_,r,c,q=start(p)
            with s:assert send(q,1)==base_receipts[0]
            child=subprocess.run([sys.executable,'-B','-m','tools.experiment_m0r232_request','child',str(p),moment],capture_output=True,text=True)
            assert child.returncode==code,(child.returncode,child.stderr)
            s,w,_,r,c,q=start(p)
            with s:
                n=2 if moment=='publish' else 1;trusted=pin(q,base_receipts,n,2);trusted['pin']=base_plan_pin;before=state(q,w)
                a=read(q,trusted,(2,1),batched=True);assert a==expected(base_receipts,n,2,(2,1)) and state(q,w)==before
                rejection.append(reject_unchanged(q,w,lambda:read(q,pin(q,base_receipts,1,1),(1,))))
                assert send(q,2)==base_receipts[1] and send(q,3)==base_receipts[2];validate(c.audit(),r)
                assert state(q,w)==base_state
                faults.append(dict(moment=moment,exit=code,published=n,output=a,final_pin=digest(base_state)))
    return dict(histories=results,crash_histories=faults,old_audit_counterexamples=old_accept,rejections=rejection)
def cost():
    with tempfile.TemporaryDirectory() as d:
        s,w,_,r,c,q=open_n(Path(d),4)
        with s:
            receipts=[send(q,i) for i in (1,2,3)];trusted=pin(q,receipts,3,3);queries=(3,1,2,1,3,2,3,1,2,1,3,2);want=expected(receipts,3,3,queries)
            pairs=[];peaks=[]
            for i in range(5):
                row={}
                for b in ([False,True] if i%2==0 else [True,False]):
                    t=time.perf_counter_ns();assert read(q,trusted,queries,batched=b)==want;row[str(b)]=time.perf_counter_ns()-t
                pairs.append(row)
            for b in (False,True):
                tracemalloc.start();assert read(q,trusted,queries,batched=b)==want;peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
            ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
            return dict(pairs_ns=pairs,median_ratio=med,wins=wins,peak_bytes=peaks,adopted=med<=.95 and wins>=4 and peaks[1]<=1.1*peaks[0])
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    print(canonical(cost() if sys.argv[1:]==['cost'] else science()))

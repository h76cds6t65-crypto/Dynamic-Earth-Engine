import json,subprocess,sys,tempfile,time,statistics,tracemalloc
from contextlib import closing
from pathlib import Path
from src.m0 import canonical,digest,Rejected
from src.advance_request_candidate import AdvanceRequests
from tools.experiment_m0r223_common_time import opened,validate
from tools.experiment_m0r166_physical_durable import dump

def start(path):
    s,w,p,r,c=opened(path,2)
    try:q=s.enter_context(closing(AdvanceRequests(path/'requests.db',c)));return s,w,p,r,c,q
    except BaseException:s.close();raise

def send(q,i,**kw):return q.submit(f'req-{i}',i,q.pin,**kw)
def rows(q,w):return q.audit(),{k:dump(v) for k,v in w.items()}
def reject(fn):
    try:fn()
    except Rejected as e:return str(e)
    raise AssertionError('accepted invalid request')

def science():
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);b=root/'base';b.mkdir();s,w,p,r,c,q=start(b)
        with s:
            receipts=[send(q,i) for i in (1,2,3)];validate(c.audit(),r);expected=rows(q,w)
            assert [send(q,i) for i in (3,1,2)]==[receipts[2],receipts[0],receipts[1]]
            rejects=[reject(lambda:q.submit('req-1',2,q.pin)),reject(lambda:q.submit('new',2,q.pin)),reject(lambda:q.submit('new',4,q.pin)),reject(lambda:q.submit('req-1',1,'wrong')),reject(lambda:q.submit('req-1',True,q.pin))]
            assert rows(q,w)==expected
        faults=[]
        for moment,code in [('request',85),('intent',81),('first',82),('all',83),('publish',84)]:
            p=root/moment;p.mkdir();s,w,_,r,c,q=start(p)
            with s:
                before=rows(q,w);reject(lambda:send(q,2));assert rows(q,w)==before
                assert send(q,1)==receipts[0]
            child=subprocess.run([sys.executable,'-B','-m','tools.experiment_m0r232_request','child',str(p),moment],capture_output=True,text=True)
            assert child.returncode==code,(child.returncode,child.stderr)
            s,w,_,r,c,q=start(p)
            with s:
                a,rr=q.audit();assert len(rr)==2 and a['published']==(2 if moment=='publish' else 1)
                partial=rows(q,w);assert send(q,1)==receipts[0] and rows(q,w)==partial
                bad=reject(lambda:q.submit('alternate',2,q.pin));assert rows(q,w)==partial
                assert send(q,2)==receipts[1];validate(c.audit(),r)
                assert c.audit()['published']==2
                stable=rows(q,w);assert send(q,2)==receipts[1] and rows(q,w)==stable
                assert send(q,3)==receipts[2] and send(q,2)==receipts[1]
                assert rows(q,w)==expected;validate(c.audit(),r)
                faults.append(dict(moment=moment,exit=code,observed=a['published'],counts=a['counts'],conflict=bad))
        return dict(faults=faults,receipts=receipts,logical_pin=digest(expected),baseline_commits=6,recovered_histories=len(faults),rejections=rejects,additional_rejections=10)

def cost():
    with tempfile.TemporaryDirectory() as d:
        s,w,_,r,c,q=start(Path(d))
        with s:
            expected=[send(q,i) for i in (1,2,3)]
            def work(b):return [send(q,i,indexed=b) for i in (1,2,3)]
            pairs=[]
            for i in range(5):
                t={}
                for b in ([False,True] if i%2==0 else [True,False]):
                    a=time.perf_counter();assert work(b)==expected;t[b]=time.perf_counter()-a
                pairs.append([t[False],t[True]])
            peaks=[]
            for b in (False,True):
                tracemalloc.start();assert work(b)==expected;peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
            ratios=[b/a for a,b in pairs];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
            return dict(pairs=pairs,median_ratio=med,wins=wins,peaks=peaks,adopt=med<=.95 and wins>=4)
if __name__=='__main__':
    if sys.argv[1:2]==['child']:
        s,w,p,r,c,q=start(Path(sys.argv[2]))
        with s:send(q,2,crash=sys.argv[3])
        raise AssertionError('no exit')
    print(canonical(cost() if sys.argv[1:]==['cost'] else science()))

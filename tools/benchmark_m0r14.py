"""Compare same bounded publication with deep vs read-only expected-state reference."""
import copy,json,time,statistics
from src import direct_ledger as e,m0_v18 as b
from src.m0 import digest
from tools.experiment_m0r02 import C

def seed():
    s=b.genesis()
    for i in range(64):
        s['version']=i;e.kernel(s,'alice','schedule',dict(event_id=str(i),due=C,priority=i,move=b.movement(amount=2),reserve=True),b)
    s['version']=64;return s

def run(copy_all):
    s=seed(); start=time.perf_counter_ns();receipts=[]
    for i in range(100):
        receipts.extend(e.publish(s,'admin','permission',dict(subject='alice',kind='water',allow=bool(i%2)),b,copy_all=copy_all))
    return (time.perf_counter_ns()-start)/1e6,digest([s,receipts])
if __name__=='__main__':
    baseline=run(True)[1]; assert run(False)[1]==baseline
    rows=[]
    for i in range(5):
        row={}
        for flag in ((True,False) if i%2==0 else (False,True)):
            ms,h=run(flag);assert h==baseline;row['deep' if flag else 'shallow']=ms
        rows.append(row)
    print(json.dumps(dict(scope='64 pending rows; 100 permission publications; five warm alternating pairs; same staging/validation except expected snapshot',samples_ms=rows,median_ms={k:statistics.median(r[k] for r in rows) for k in rows[0]},equal_digest=baseline),indent=2))

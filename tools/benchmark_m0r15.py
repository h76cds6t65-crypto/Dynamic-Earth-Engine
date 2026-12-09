"""Compare expected-state copy choices, same isolated lifecycle and exact checks."""
import json,time,statistics
from src import m0_v19 as r,delegation as d,lease_envelope as e
from src.m0 import digest

def seed():
    s=r.genesis()
    for i in range(d.LIMIT):
        p=r.command(str(i),s['version'],'delegate',plan_id='p'+str(i),principal='alice',expires=4*d.CYCLE,budget=dict(d.zero(),material_g=4,work_slots=4),actions=[dict(due=d.CYCLE,op='build',args=dict(project_id='p'+str(i),plot='r3c2',kind='farm'))]);s,_=e.publish(s,'admin',p)
    return s

def run(copy_all):
    s=seed();receipts=[];start=time.perf_counter_ns()
    for i in range(50):
        p=r.command(str(i),s['version'],'revoke_delegate',plan_id='p'+str(i%32));s,eff=e.publish(s,'admin',p,copy_all=copy_all);receipts.extend(eff)
    return (time.perf_counter_ns()-start)/1e6,digest([s,receipts])
if __name__=='__main__':
    baseline=run(True)[1];assert run(False)[1]==baseline;rows=[]
    for i in range(5):
        row={}
        for flag in ((True,False) if i%2==0 else (False,True)):
            ms,h=run(flag);assert h==baseline;row['deep' if flag else 'narrow']=ms
        rows.append(row)
    print(json.dumps(dict(scope='32 plans, 50 revocations including no-ops; five alternating warm pairs; same staging and checks',samples_ms=rows,median_ms={k:statistics.median(row[k] for row in rows) for k in rows[0]},equal_digest=baseline),indent=2))

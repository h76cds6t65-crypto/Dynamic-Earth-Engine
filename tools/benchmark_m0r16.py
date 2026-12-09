"""Same due batch, two reference copy policies and parent-like unchecked baseline."""
import json,time,statistics
from copy import deepcopy
from src import m0_v19 as r, delegation as d, due_envelope as e
from src.m0 import digest
C=d.CYCLE

def seed():
    s=r.genesis()
    for i in range(d.LIMIT):
        p=r.command(str(i),s['version'],'delegate',plan_id='p'+str(i),principal='alice',expires=4*C,budget=d.zero(),actions=[dict(due=C,op='build',args=dict(project_id='p'+str(i),plot='r3c2',kind='farm'))]);s,_=r.apply('admin',p,s)
    # Same post-step state for all modes, all due actions fail budget.
    owner={k:v for k,v in s.items() if k!='delegations'}
    q,_=d.base.apply('coordinator',d.base.command('step',s['version'],'step',to=C),owner,_owned_irrigation=True,_owned_grain=True,_owned_land=True,_owned_population=True,_owned_coast=True,_owned_step=True,_owned_trade=True,_owned_ledger=True,_owned_direct=True)
    q['delegations']=s['delegations'];return q,d.due_rows(q['delegations'],C)

def run(s,rows,mode):
    start=time.perf_counter_ns();out=[]
    for _ in range(5):
        if mode=='legacy':
            q=deepcopy(s);eff=[]
            for _,key,i in rows:q,x=d.execute(q,key,i,owned_grain=True,owned_trade=True);eff.append(x)
            d.verify(q)
        else:q,eff=e.publish(s,rows,copy_all=mode=='deep')
        out.append([q,eff])
    ms=(time.perf_counter_ns()-start)/1e6;return ms,digest(out)
if __name__=='__main__':
    s,rows=seed();baseline=run(s,rows,'legacy')[1];samples=[]
    for i in range(5):
        row={}
        for mode in ('legacy','deep','narrow') if i%2==0 else ('narrow','deep','legacy'):
            ms,h=run(s,rows,mode);assert h==baseline;row[mode]=ms
        samples.append(row)
    print(json.dumps(dict(scope='32 due budget-failed actions, five batches per sample, five alternating samples; no complete engine speed claim',samples_ms=samples,median_ms={k:statistics.median(row[k] for row in samples) for k in samples[0]},equal_digest=baseline),indent=2))

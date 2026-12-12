"""Real process exits and deterministic native oracle comparisons."""
import copy,json,os,random,sqlite3,statistics,subprocess,sys,tempfile,time
from pathlib import Path
from src.m0 import canonical,digest,Rejected
from src.physical_durable_candidate import World,command
from tools.experiment_m0r163_aquifer_river import OPEN,CLOSED_RIVER,forcing as wf,check as wc
from tools.experiment_m0r164_biomass import fixture,forcing as bf,check as bc,independent_totals

CONTACTS=[OPEN,CLOSED_RIVER]
def case(i):
    c=CONTACTS[i%2];s,df=fixture(c)
    if i>=2:s['state']['land']['water']['A']+=100
    return c,s,df

def make_plan(i,w,s,df):
    c=w.contact;cur=s;out=[]
    for j,kind in enumerate(('water','biomass')):
        f=wf(c,cur,df,q=100 if i>=2 else 0,x=50 if i==2 else 0,a=50 if i>=2 else 0,b=-20 if i>=2 else 0) if kind=='water' else bf(c,cur,df)
        if kind=='biomass' and i%2:f['growth']={k:dict(request=0,capacity=10) for k in f['growth']}
        cmd=command(w,cur,j,str(j),kind,f);ref=(wc if kind=='water' else bc)(c,cur,f);out.append((cmd,ref));cur=ref['state']
    return out

def dump(w):
    return {k:list(w.db.execute('SELECT * FROM '+k+' ORDER BY 1')) for k in ('head','journal','outbox','checkpoint')}

def child(path,i,cmdfile,when):
    c,s,_=case(i);w=World(path,c,s);w.execute(json.loads(Path(cmdfile).read_text()),crash=when);raise AssertionError('no exit')

def science():
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        for i in range(4):
            c,s,df=case(i);base=f'{d}/base{i}.db';fault=f'{d}/fault{i}.db';w=World(base,c,s);plan=make_plan(i,w,s,df);receipts=[]
            for cmd,ref in plan:
                r=w.execute(cmd);receipts.append(r);assert json.loads(r)['native']==json.loads(canonical(ref));w.checkpoint()
            refdump=dump(w);final=w.verify();assert independent_totals(s['state'])==independent_totals(final['state']);w.close()
            exits=[];retries=0;rejects=0
            for j,(cmd,ref) in enumerate(plan):
                p=f'{d}/cmd.json';Path(p).write_text(canonical(cmd))
                for when,code in [('before',81),('after',82)]:
                    run=subprocess.run([sys.executable,'-m','tools.experiment_m0r166_physical_durable','child',fault,str(i),p,when],capture_output=True,text=True)
                    assert run.returncode==code,(run.returncode,run.stderr);exits.append(code)
                    w=World(fault,c,s);head=w.verify();assert w._head()[2]==j+(when=='after')
                    if when=='before':assert digest(head)==cmd['before']
                    else:assert digest(head)==ref['end_pin'];assert w.execute(cmd)==w.execute(cmd,indexed=False)==receipts[j];retries+=2;w.checkpoint()
                    w.close()
            w=World(fault,c,s);assert dump(w)==refdump;assert w.verify()==final
            for bad in (dict(plan[0][0],id='new'),dict(plan[0][0],identity='foreign'),dict(plan[0][0],tick=999)):
                try:w.execute(bad)
                except Rejected:rejects+=1
                else:raise AssertionError('accepted invalid command')
            assert dump(w)==refdump
            terminal=command(w,final,2,'third','water',wf(c,final,df))
            try:w.execute(terminal)
            except Rejected:rejects+=1
            else:raise AssertionError('terminal reentry')
            assert dump(w)==refdump;w.close()
            corruptions=0
            for table,sql in [('head',"UPDATE head SET pin='bad'"),('journal',"UPDATE journal SET receipt='{}' WHERE seq=2"),('outbox',"DELETE FROM outbox WHERE seq=1"),('checkpoint',"UPDATE checkpoint SET pin='bad' WHERE seq=1")]:
                badpath=f'{d}/bad{i}{table}.db';src=sqlite3.connect(fault);dst=sqlite3.connect(badpath);src.backup(dst);src.close();dst.execute(sql);dst.commit();dst.close()
                try:World(badpath,c,s)
                except Rejected:corruptions+=1
                else:raise AssertionError('corruption accepted')
            rows.append(dict(case=i,commands=[x[0] for x in plan],receipts=[json.loads(r) for r in receipts],final=final,exits=exits,retries=retries,rejects=rejects,corruptions=corruptions,totals=independent_totals(final['state'])))
    return dict(cases=len(rows),commits=sum(len(r['receipts']) for r in rows),process_exits=sum(len(r['exits']) for r in rows),retry_checks=sum(r['retries'] for r in rows),rejected=sum(r['rejects'] for r in rows),corruption_rejected=sum(r['corruptions'] for r in rows),records=rows)

def cost():
    with tempfile.TemporaryDirectory() as d:
        c,s,df=case(2);w=World(d+'/cost.db',c,s);p=make_plan(2,w,s,df);r=[w.execute(cmd) for cmd,_ in p];w.verify();pairs=[]
        for i in range(5):
            pair={}
            for m in ([False,True] if i%2==0 else [True,False]):
                start=time.perf_counter_ns()
                for j in range(100):assert w.execute(p[j%2][0],indexed=m)==r[j%2]
                pair[str(m)]=time.perf_counter_ns()-start
            pairs.append(pair)
        w.close();ratios=[x['True']/x['False'] for x in pairs];med=statistics.median(ratios);n=sum(x<1 for x in ratios)
        return dict(pairs_ns=pairs,calls_per_side=100,median_ratio=med,faster_pairs=n,adopted=med<=.95 and n>=4)
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='child':child(sys.argv[2],int(sys.argv[3]),sys.argv[4],sys.argv[5])
    else:print(canonical(cost() if 'cost' in sys.argv else science()))

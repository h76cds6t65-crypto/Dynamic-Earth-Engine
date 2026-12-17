"""Continue an exact I65 uniform candidate into a new database; never modify parent."""
import argparse, json, shutil, time
from pathlib import Path
from run_uniform import model_for, verify, ledger_class, need, sha, DT, INPUTS

def run(a):
    parent=json.loads(a.parent_result.read_text());head=tuple(parent['head']);prefix=head
    need(parent['factor']==a.factor and parent['max_dt_ns']==a.max_dt and parent['tick_ns']==head[2] and head[2]%DT==0 and head[2]<a.target<=10**9 and a.target%DT==0,'parent/target mismatch')
    need(1<=a.batch<=128 and not a.output.exists() and not a.result.exists(),'fresh output / batch')
    need(a.parent_db.is_file() and sha(a.parent_db)==parent['db_sha256'],'parent SHA')
    m=model_for(a);shutil.copyfile(a.parent_db,a.output);need(sha(a.output)==parent['db_sha256'],'copy SHA');l=ledger_class()(a.output,m.initial,m);times=[];failure=None
    try:
        while head[2]<a.target:
            if a.stop_file and a.stop_file.exists():failure='operator boundary stop';break
            t=time.perf_counter()
            try:head,s=l.advance_to(head,a.target,a.batch,a.max_dt)
            except (ValueError,ArithmeticError) as e:failure=f'{type(e).__name__}: {e}';break
            times.append(time.perf_counter()-t);print(json.dumps(dict(head=head,seconds=times[-1],steps=len(s))),flush=True)
    finally:l.close()
    result=verify(a,model_for(a),head)
    import sqlite3
    from contextlib import closing
    def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    with closing(ro(a.parent_db)) as old,closing(ro(a.output)) as new:
        rows=old.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq');first=new.execute('SELECT seq,hash,body FROM epoch_events WHERE seq<=? ORDER BY seq',(prefix[0],))
        from itertools import zip_longest
        need(all(x==y for x,y in zip_longest(rows,first)),'prefix rows changed')
    need(sha(a.parent_db)==parent['db_sha256'] and sha(a.source)==INPUTS[a.factor][0],'parent/source changed')
    result.update(factor=a.factor,cells=len(m.keys),target_ns=a.target,max_dt_ns=a.max_dt,batch=a.batch,commit_seconds=sum(times),failure=failure,status='DIAGNOSTIC_NOT_ADMITTED',parent_sha256=parent['db_sha256'],parent_head=prefix,prefix_rows_exact=prefix[0]+1,new_events=head[0]-prefix[0]);a.result.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('overlay','base','base_archive','carbon','i59','i61','source','output','result','parent_db','parent_result'):p.add_argument(k,type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4));p.add_argument('--target',type=int,default=10**9);p.add_argument('--max-dt',type=int,default=DT);p.add_argument('--batch',type=int,default=16);p.add_argument('--stop-file',type=Path);run(p.parse_args())

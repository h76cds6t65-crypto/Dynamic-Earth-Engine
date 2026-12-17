"""Fresh native uniform candidate: I64 dispatch, I63 scheduler, I58 physics."""
import argparse,json,tempfile,sys,time,importlib.util
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
from run_common import preflight,source,load_audit,sha,need,DT,blob,INPUTS
from adaptive_coast import choose,ledger_class
from prepare_uniform import build

def model_for(a):
    preflight(a)
    for name,w in [('adaptive_coast','a4e39703296b9bfd42ba1365e11248b08a1f417a'),('prepare_uniform','7e84a5ed301fca915ba9d10837fbd39a7463f114')]:
        need(blob(Path(sys.modules[name].__file__))==w,name+' pin')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'uniform_generated.py';need(build(a.overlay/'bounded.py',p)=='5947fead200b121438d23db6c31b0f7c191b1f937573c7c45f5b8e494f1d9586','generated pin')
        spec=importlib.util.spec_from_file_location('uniform_generated',p);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    m=mod.BoundedSurface(source(a.source,a.factor),frozenset());need(len(m.keys)==25*a.factor*a.factor and sum(m.area)==25,'uniform support');return m

def verify(a,m,head):
    from src.r02_epoch_ledger import Ledger,pin
    from bounded import fraction,NG
    audit,_=load_audit(a.overlay/'test_bounded.py');before=sha(a.output);t=time.perf_counter();l=Ledger(a.output,m.initial,m)
    try:
        final=l.verify(head);replay=time.perf_counter()-t;old=m.initial;hist=Counter();tick=0;export=F(0);carbon=0;gross={k:F(0) for k in 'EDBT'};maxc=0;windows={};n=0
        for seq,raw in l.db.execute('SELECT seq,body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            b=json.loads(raw);r=b['receipt'];s=b['state'];dt=b['request']['dt_ns'];want,trials=choose(m,old,a.target,a.max_dt)
            need(seq==n+1 and dt==want and b['tick']==s['tick']==tick+dt and r['cfl']==trials[-1][1]<=.4,'schedule/clock');hist[dt]+=1;maxc=max(maxc,r['cfl']);g,_,_=audit(m,old,s,r)
            for k,v in g.items():gross[k]+=v
            export+=sum((fraction(v[2])*NG for _,v,_ in r['reset']),F(0));carbon+=sum(tag for _,_,tag in r['reset']);old=s;tick=b['tick'];n+=1
            if tick in (16*DT,32*DT,64*DT,96*DT,112*DT,a.target):windows[str(tick)]={'export_ng':str(export),'gross_kg':{k:float(v) for k,v in gross.items()}}
        need(n==head[0] and tick==head[2] and old==final['state'] and export==fraction(old['solid_out'])*NG and carbon==old['carbon_out'],'inventory audit')
        need(l.db.execute('pragma integrity_check').fetchone()==('ok',) and not l.db.execute('pragma foreign_key_check').fetchall(),'integrity')
    finally:l.close()
    need(sha(a.output)==before,'replay changed DB');return dict(head=head,tick_ns=tick,receipt_audits=n,dt_counts=dict(hist),max_cfl=maxc,export_ng=str(export),carbon_export_ng=carbon,windows=windows,db_sha256=before,db_bytes=a.output.stat().st_size,replay_seconds=replay,verify_seconds=time.perf_counter()-t,receipt_inventory_residual_exact=0)

def run(a):
    m=model_for(a)
    from src.r02_epoch_ledger import token
    need(0<a.target<=10**9 and a.target%DT==0,'whole ms target');need(1<=a.batch<=128,'batch')
    if a.verify_head:
        print(json.dumps(verify(a,m,tuple(json.loads(a.verify_head))),sort_keys=True));return
    need(not a.output.exists() and not a.result.exists(),'fresh destination required')
    l=ledger_class()(a.output,m.initial,m);head=token(l.genesis());times=[];failure=None
    try:
        while head[2]<a.target:
            if a.stop_file and a.stop_file.exists():failure='operator boundary stop';break
            t=time.perf_counter()
            try:head,s=l.advance_to(head,a.target,a.batch,a.max_dt)
            except (ValueError,ArithmeticError) as e:failure=f'{type(e).__name__}: {e}';break
            times.append(time.perf_counter()-t);print(json.dumps(dict(head=head,seconds=times[-1],steps=len(s))),flush=True)
    finally:l.close()
    result=verify(a,model_for(a),head);need(sha(a.source)==INPUTS[a.factor][0],'source changed');result.update(factor=a.factor,cells=len(m.keys),target_ns=a.target,max_dt_ns=a.max_dt,batch=a.batch,commit_seconds=sum(times),failure=failure,status='DIAGNOSTIC_NOT_ADMITTED');a.result.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('overlay','base','base_archive','carbon','i59','i61','source','output','result'):p.add_argument(k,type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4));p.add_argument('--target',type=int,default=10**9);p.add_argument('--max-dt',type=int,default=DT);p.add_argument('--batch',type=int,default=16);p.add_argument('--stop-file',type=Path);p.add_argument('--verify-head');run(p.parse_args())

"""Exhaustive read-only uniform replay, using original I65 model, Ledger.next and audit.
Adjacent checked boundaries and the checked genesis anchor every event.
Does not replace the original serial independent verifier or admit M1.
"""
import argparse,json,sqlite3,time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace
from run_uniform import model_for
from run_common import load_audit,sha,need
from adaptive_coast import choose
DT=10**6; TARGET=10**9

def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def model_args(root,f):
    r=root/'I62';return SimpleNamespace(overlay=r/'overlay',base=root/'I33'/'positive',base_archive=root.parent/'files'/'I33.zip',carbon=r/'carbon',i59=r/'i59',i61=r/'i61',source=r/f'inputs/f{f}.sqlite',factor=f,target=TARGET,max_dt=DT)
def worker(root,f,path,lo,hi,digest):
    a=model_args(root,f);m=model_for(a)
    from src.r02_epoch_ledger import Ledger,canonical,pin
    from bounded import fraction,NG
    audit,_=load_audit(a.overlay/'test_bounded.py');need(sha(path)==digest,'worker pin');t=time.perf_counter()
    l=object.__new__(Ledger);l.initial=json.loads(canonical(m.initial));l.model=m
    def checked(row,n):
        need(row is not None,'missing row');seq,h,raw=row;b=json.loads(raw);need(seq==n==b['seq'] and canonical(b)==raw and pin(b)==h,'row pin');return b,h
    hist=Counter();gross={k:F(0) for k in 'EDBT'};export=F(0);carbon=0;maxc=0;windows={};n=lo-1
    q='SELECT seq,hash,body FROM epoch_events WHERE seq BETWEEN ? AND ? ORDER BY seq'
    with closing(ro(path)) as db:
        old,opening=checked(db.execute(q,(lo-1,lo-1)).fetchone(),lo-1);need(lo!=1 or canonical(old)==canonical(l.genesis()),'genesis')
        for row in db.execute(q,(lo,hi)):
            b,h=checked(row,n+1);req=b['request'];dt=req['dt_ns'];r=b['receipt'];s=b['state']
            need(b['kind']=='advance' and b['epoch']==0 and b['prior']==pin(old),'chain/kind')
            want=l.next(old,b['kind'],req);need(canonical(want)==row[2] and pin(want)==h,'original transition mismatch')
            dw,trials=choose(m,old['state'],TARGET,DT);need(dt==dw and b['tick']==s['tick']==old['tick']+dt and r['cfl']==trials[-1][1]<=.4,'schedule/clock')
            g,_,_=audit(m,old['state'],s,r)
            for k,v in g.items():gross[k]+=v
            export+=sum((fraction(v[2])*NG for _,v,_ in r['reset']),F(0));carbon+=sum(tag for _,_,tag in r['reset']);hist[str(dt)]+=1;maxc=max(maxc,r['cfl']);n+=1;old=b
            if b['tick'] in (16*DT,32*DT,64*DT,96*DT,112*DT,TARGET):windows[str(b['tick'])]={'export_ng':str(export),'gross':{k:str(v) for k,v in gross.items()}}
        need(n==hi,'range not covered')
    need(sha(path)==digest,'worker DB changed')
    return dict(lo=lo,hi=hi,opening=opening,closing=pin(old),tick=old['tick'],audits=hi-lo+1,dt_counts=dict(hist),max_cfl=maxc,export_ng=str(export),carbon_export_ng=carbon,gross={k:str(v) for k,v in gross.items()},windows=windows,seconds=time.perf_counter()-t,final_export=str(fraction(old['state']['solid_out'])*NG),final_carbon=old['state']['carbon_out'])

def aggregate(parts,head):
    need(parts and len(head)==4 and head[1]==0,'head');hist=Counter();gross={k:F(0) for k in 'EDBT'};export=F(0);carbon=0;maxc=0;windows={};n=0;prev=None
    for p in parts:
        need(p['lo']==n+1 and p['hi']>=p['lo'] and p['audits']==p['hi']-p['lo']+1 and (prev is None or p['opening']==prev),'range overlap/gap/boundary')
        for tick,w in p['windows'].items():
            need(tick not in windows,'duplicate window');windows[tick]={'export_ng':str(export+F(w['export_ng'])),'gross_kg':{k:float(gross[k]+F(w['gross'][k])) for k in gross}}
        hist.update(p['dt_counts']);export+=F(p['export_ng']);carbon+=p['carbon_export_ng'];maxc=max(maxc,p['max_cfl']);n=p['hi'];prev=p['closing']
        for k,v in p['gross'].items():gross[k]+=F(v)
        need(export==F(p['final_export']) and carbon==p['final_carbon'],'cumulative export mismatch')
    need(n==head[0] and parts[-1]['tick']==head[2] and prev==head[3] and sum(hist.values())==n,'final head/coverage')
    return dict(head=head,tick_ns=head[2],receipt_audits=n,dt_counts=dict(hist),max_cfl=maxc,export_ng=str(export),carbon_export_ng=carbon,windows=windows,receipt_inventory_residual_exact=0)

def run(root,f,path,expected,workers):
    need(__debug__ and 1<=workers<=8,'assertions/workers');head=expected['head'];digest=expected['db_sha256'];need(sha(path)==digest and path.stat().st_size==expected['db_bytes'],'external DB pin')
    need(not any(Path(str(path)+s).exists() for s in ('-wal','-journal','-shm')),'unsettled DB')
    with closing(ro(path)) as db:
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'DB integrity')
        need(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()==[('epoch_events',)],'schema')
        need(db.execute('SELECT count(*),min(seq),max(seq) FROM epoch_events').fetchone()==(head[0]+1,0,head[0]),'inventory')
    n=head[0];need(n>0,'empty');workers=min(workers,n);ranges=[(i*n//workers+1,(i+1)*n//workers) for i in range(workers)];t=time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        jobs=[pool.submit(worker,root,f,path,lo,hi,digest) for lo,hi in ranges];parts=[]
        for job in jobs:
            p=job.result();parts.append(p);print(json.dumps({'range':[p['lo'],p['hi']],'seconds':p['seconds'],'audits':p['audits']}),flush=True)
    result=aggregate(parts,head);need(sha(path)==digest,'DB changed')
    for k in ('tick_ns','dt_counts','max_cfl','export_ng','carbon_export_ng','windows','receipt_audits','receipt_inventory_residual_exact'):
        if k in expected:need(result[k]==expected[k],'expected '+k)
    result.update(db_sha256=digest,db_bytes=path.stat().st_size,workers=workers,wall_seconds=time.perf_counter()-t,scope='original Ledger.next + schedule and audit, every event, read-only parallel; not original serial verifier or independent solver',ranges=[{k:p[k] for k in ('lo','hi','opening','closing','audits','seconds')} for p in parts])
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('factor',type=int,choices=(1,2,4));p.add_argument('db',type=Path);p.add_argument('expected',type=Path);p.add_argument('result',type=Path);p.add_argument('--workers',type=int,default=4);a=p.parse_args();need(not a.result.exists(),'fresh result');r=run(a.root.resolve(),a.factor,a.db.resolve(),json.loads(a.expected.read_text()),a.workers);a.result.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print(json.dumps(r,sort_keys=True),flush=True)

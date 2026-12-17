"""I63: dyadic CFL controller; unchanged I58 physics and I61 ledger schema."""
import argparse,hashlib,json,math,shutil,time
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
from run_common import preflight,source,mask,load_audit,sha,need,DT
from diagnose_cfl import rate_for
LIMIT=.4

def choose(model,state,target,max_dt=DT):
    need(type(target) is int and type(max_dt) is int and 1<=max_dt<=DT and 0<=state['tick']<target<=10**9,'time window')
    dt=min(max_dt,target-state['tick'],DT-state['tick']%DT);trials=[]
    while True:
        rate,cfl=rate_for(model,state,dt)
        need(math.isfinite(rate) and rate>=0 and math.isfinite(cfl) and cfl>=0,'invalid CFL rate')
        trials.append([dt,cfl])
        if cfl<=LIMIT:return dt,trials
        need(dt>1,'CFL minimum ns');dt//=2

def ledger_class():
    from session_ledger import SessionLedger
    from batch_ledger import canonical,pin,token
    class AdaptiveLedger(SessionLedger):
        def advance_to(self,expected,target,count,max_dt=DT):
            need(type(count) is int and 1<=count<=128,'batch count')
            self.db.execute('BEGIN IMMEDIATE')
            try:
                if self._prefix is None:
                    old=self._replay();pins=tuple(h for h, in self.db.execute('SELECT hash FROM epoch_events ORDER BY seq'))
                else:pins,old=self._prefix;self._scan(pins)
                self._check(expected,old);need(type(target) is int and old['tick']<target<=10**9,'target')
                new=[];schedule=[]
                for _ in range(count):
                    if old['tick']==target:break
                    dt,trials=choose(self.model,old['state'],target,max_dt)
                    nxt=self.next(old,'advance',dict(opening=pin(old['state']),dt_ns=dt))
                    need(nxt['state']['tick']==nxt['tick']==old['tick']+dt and nxt['receipt']['cfl']==trials[-1][1] and nxt['receipt']['cfl']<=LIMIT,'CFL/clock mismatch')
                    raw=canonical(nxt);h=hashlib.sha256(raw.encode()).hexdigest()
                    self.db.execute('INSERT INTO epoch_events VALUES(?,?,?)',(nxt['seq'],h,raw));new.append(h)
                    schedule.append(dict(seq=nxt['seq'],opening_ns=old['tick'],closing_ns=nxt['tick'],trials=trials,head=h));old=nxt
                self.db.commit()
            except BaseException:
                self._prefix=None;self.db.rollback();raise
            self._prefix=(pins+tuple(new),old);return token(old),schedule
    return AdaptiveLedger

def verify(path,model,head,audit,prefix,target,max_dt=DT):
    from src.r02_epoch_ledger import Ledger,token,pin
    from bounded import fraction,NG
    before=sha(path);t=time.perf_counter();l=Ledger(path,model.initial,model)
    try:
        final=l.verify(head);replay_s=time.perf_counter()-t
        old=model.initial;tick=0;n=0;export=F(0);carbon=0;hist=Counter();max_cfl=0;prefix_seen=False;trials_n=0
        for seq,h,raw in l.db.execute('SELECT seq,hash,body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            b=json.loads(raw);dt=b['request']['dt_ns'];s=b['state'];r=b['receipt'];need(seq==n+1 and type(dt) is int and 0<dt<=DT and b['tick']==s['tick']==tick+dt,'event clock')
            if seq<=prefix[0]:need(dt==DT,'fixed prefix dt')
            else:
                want,trials=choose(model,old,target,max_dt);need(dt==want and r['cfl']==trials[-1][1],'adaptive schedule mismatch');trials_n+=len(trials);hist[dt]+=1;max_cfl=max(max_cfl,r['cfl'])
            if seq==prefix[0]:need(token(b)==prefix,'prefix anchor');prefix_seen=True
            audit(model,old,s,r);export+=sum((fraction(v[2])*NG for _,v,_ in r['reset']),F(0));carbon+=sum(tag for _,_,tag in r['reset']);old=s;tick=b['tick'];n+=1
        need(prefix_seen and n==head[0] and old==final['state'] and export==fraction(old['solid_out'])*NG and carbon==old['carbon_out'],'final audit')
        need(l.db.execute('pragma integrity_check').fetchone()==('ok',) and not l.db.execute('pragma foreign_key_check').fetchall(),'integrity')
    finally:l.close()
    need(sha(path)==before,'replay changed DB')
    return dict(head=head,tick_ns=tick,receipt_audits=n,new_receipt_audits=n-prefix[0],new_dt_counts=dict(hist),new_max_cfl=max_cfl,schedule_trials=trials_n,export_ng=str(export),carbon_export_ng=carbon,state_pin=pin(old),db_sha256=before,db_bytes=path.stat().st_size,replay_seconds=replay_s,verify_seconds=time.perf_counter()-t)

def run(a):
    preflight(a)
    from bounded import BoundedSurface
    need(not a.output.exists(),'fresh destination required');need(sha(a.parent_db)==a.parent_sha,'parent database SHA')
    m=BoundedSurface(source(a.source,a.factor),mask(a.factor));audit,_=load_audit(a.overlay/'test_bounded.py');prefix=tuple(json.loads(a.head));head=prefix
    shutil.copyfile(a.parent_db,a.output);l=ledger_class()(a.output,m.initial,m);schedule=[];seconds=[];failure=None
    try:
        while head[2]<a.target:
            t=time.perf_counter()
            try:head,s=l.advance_to(head,a.target,a.batch,a.max_dt)
            except (ValueError,ArithmeticError) as e:failure=f'{type(e).__name__}: {e}';break
            schedule.extend(s);seconds.append(time.perf_counter()-t);print(json.dumps(dict(head=head,batch_seconds=seconds[-1],new_steps=len(s))),flush=True)
    finally:l.close()
    result=verify(a.output,BoundedSurface(source(a.source,a.factor),mask(a.factor)),head,audit,prefix,a.target,a.max_dt)
    need(sha(a.parent_db)==a.parent_sha,'parent changed');result.update(factor=a.factor,parent_head=prefix,parent_sha256=a.parent_sha,target_ns=a.target,max_dt_ns=a.max_dt,commit_seconds=sum(seconds),batch_seconds=seconds,failure=failure,schedule=schedule,status='DIAGNOSTIC_NOT_ADMITTED')
    a.result.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='schedule'},sort_keys=True),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('overlay','base','base_archive','carbon','i59','i61','source','parent_db','output','result'):p.add_argument(k,type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4));p.add_argument('parent_sha');p.add_argument('head');p.add_argument('--target',type=int,required=True);p.add_argument('--batch',type=int,default=16);p.add_argument('--max-dt',type=int,default=DT);run(p.parse_args())

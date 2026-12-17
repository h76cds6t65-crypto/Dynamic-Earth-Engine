"""Opt-in continuation from exactly pinned, independently replayed I68 parents.
External Dots qualification is a trust input. Original model/ledger unchanged;
all new events are re-evaluated with the original model. Full new DB replay remains required.
"""
import argparse,json,shutil,time
from pathlib import Path
from types import SimpleNamespace
from run_uniform import model_for,ledger_class,need,sha,DT,INPUTS
from run_common import load_audit
from exact_aggregate import exact_aggregate
PINS={2:('d1c35a7575e29fb710059326fba07e329a1259fbf4dffd86265270ea1395b46d',185921536,464,'5af37110199f858ead6bc8ce28488f2179fbf5dcb94ce49663289562238b6cee'),4:('3d8958b5d8acf8f69fcfa7a16b8e705ddc26f50cc8b659bd4c65f5fe93412265',271892480,272,'76b3bbc58a45134176a160423e9da204c1770f0ea0c0a99f8bab04bd6bb77e33')}
QUALIFICATION='BBBB BACKUP_INDEX.json blob 64aee9c9685ce99d0f241f2b393b52689996c387; 2026-12-17T16:39:15.489Z; original I65 1736 receipts pass; same solver independent environment'
def clean(p):return not any(Path(str(p)+s).exists() for s in ('-journal','-wal','-shm'))
def parent_pin(p,f):
    h,size,n,head=PINS[f];need(clean(p) and p.stat().st_size==size and sha(p)==h,'qualified exact parent pin');return (n,0,n*DT,head)
def args(root,f):
    r=root/'I62';return SimpleNamespace(overlay=r/'overlay',base=root/'I33/positive',base_archive=root.parent/'files/I33.zip',carbon=r/'carbon',i59=r/'i59',i61=r/'i61',source=r/f'inputs/f{f}.sqlite',factor=f,target=10**9,max_dt=DT)
def run(root,f,out,batch,max_batches):
    p=root/'I68'/f'f{f}.sqlite';head=parent_pin(p,f);prefix=head;a=args(root,f)
    need(1<=batch<=32 and 1<=max_batches<=128 and not out.exists() and not out.with_suffix('.json').exists(),'fresh bounded output')
    m=model_for(a)
    from src.r02_epoch_ledger import canonical,pin,token
    from adaptive_coast import choose
    shutil.copyfile(p,out);need(sha(out)==PINS[f][0] and parent_pin(p,f)==prefix,'copy pin')
    l=ledger_class()(out,m.initial,m);t=time.perf_counter();pins=[];prev=None;old=None;times=[]
    try:
        l.db.execute('BEGIN IMMEDIATE')
        try:
            need(l.db.execute('pragma integrity_check').fetchone()==('ok',) and not l.db.execute('pragma foreign_key_check').fetchall(),'integrity')
            for i,(seq,h,raw) in enumerate(l.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq')):
                b=json.loads(raw);need(seq==i==b['seq'] and b['prior']==prev and b['epoch']==0 and b['tick']==b['state']['tick']==i*DT and canonical(b)==raw and pin(b)==h,'prefix chain')
                need(i!=0 or b==l.genesis(),'genesis');pins.append(h);prev=h;old=b
            need(len(pins)==prefix[0]+1 and token(old)==prefix and sha(out)==PINS[f][0],'prefix head/digest');l.db.commit()
        except BaseException:l.db.rollback();raise
        l._prefix=(tuple(pins),old);opening_s=time.perf_counter()-t;print(json.dumps({'qualified_prefix':list(prefix),'seconds':opening_s}),flush=True)
        for k in range(max_batches):
            if head[2]==a.target:break
            t=time.perf_counter()
            with exact_aggregate(m):head,s=l.advance_to(head,a.target,batch,a.max_dt)
            times.append(time.perf_counter()-t);print(json.dumps({'head':head,'steps':len(s),'seconds':times[-1]}),flush=True)
    finally:l.close()
    need(clean(out) and parent_pin(p,f)==prefix and sha(a.source)==INPUTS[f][0],'settled/source pin')
    before=sha(out);audit,_=load_audit(a.overlay/'test_bounded.py');m=model_for(a);l=ledger_class()(out,m.initial,m);n=0;t=time.perf_counter()
    try:
        rows=iter(l.db.execute('SELECT seq,hash,body FROM epoch_events WHERE seq>=? ORDER BY seq',(prefix[0],)));seq,h,raw=next(rows);old=json.loads(raw);need(token(old)==prefix,'suffix opening')
        for seq,h,raw in rows:
            b=json.loads(raw);dt,trials=choose(m,old['state'],a.target,a.max_dt);need(b['request']['dt_ns']==dt and b['receipt']['cfl']==trials[-1][1]<=.4,'schedule')
            want=l.next(old,b['kind'],b['request']);need(canonical(want)==raw and pin(want)==h and b['tick']==old['tick']+dt==b['state']['tick'],'original replay mismatch');audit(m,old['state'],b['state'],b['receipt']);n+=1;old=b
        need(n==head[0]-prefix[0] and token(old)==head and n>0,'suffix coverage')
    finally:l.close()
    need(sha(out)==before and clean(out),'verification altered DB')
    result=dict(factor=f,head=head,parent_head=prefix,parent_sha256=PINS[f][0],db_sha256=before,db_bytes=out.stat().st_size,new_events=n,original_suffix_audits=n,original_suffix_seconds=time.perf_counter()-t,opening_seconds=opening_s,batch_seconds=times,qualification=QUALIFICATION,formal='NOT_ADMITTED',target_ns=a.target,scope='I68 original Dots qualification reused; every new event original-model replay; full new DB independent replay remains required')
    out.with_suffix('.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('factor',type=int,choices=(2,4));p.add_argument('out',type=Path);p.add_argument('--batch',type=int,default=8);p.add_argument('--max-batches',type=int,default=1);a=p.parse_args();run(a.root.resolve(),a.factor,a.out.resolve(),a.batch,a.max_batches)

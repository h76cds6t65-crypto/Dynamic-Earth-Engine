"""Unmodified I58 physical histories, batched persistence and original replay."""
import argparse, hashlib, json, time
from pathlib import Path
from batch_ledger import BatchLedger, Ledger, pin, token
from test_bounded import audit, stats, snapshot, BoundedSurface, FrictionSurface, F, fraction

OLD30 = {1:'bb38da382b1581bf05aed0866a6c04dc977bf19f154bdcb9538949c089501a3d',2:'f7d079f517346f9da64e4852edf1c642c540735090f831d2f5d862b760c8528a'}
OLD10 = {1:'e71587878f7b1a68501ba76f06268690a0797cd915553fbbb4233a100363d4d8',2:'184c3f3f0455fe6585a1d555f96ccc3fe22f3923388fcfcdef23d4854ede09b5'}


def run(f, path, steps):
    assert not path.exists()
    p, source = snapshot(f); original = hashlib.sha256(p.read_bytes()).hexdigest()
    mask = frozenset({(1,1),(2,2)}); model = BoundedSurface(source,mask)
    ledger = BatchLedger(path,model.initial,model); head = token(ledger.genesis())
    times=[]; failure=None
    for count in [min(steps,30), max(0,steps-30)]:
        if not count: continue
        start=time.perf_counter(); before=head
        try: head=ledger.advance_many(head,count,1000000)
        except (ValueError,ArithmeticError) as exc:
            failure=str(exc); assert token(ledger._replay())==before; break
        times.append(time.perf_counter()-start)
        print(json.dumps(dict(factor=f,batch=count,head=head,seconds=times[-1]),sort_keys=True),flush=True)
    ledger.close()
    # Original unmodified ledger independently replays every event, including batch boundaries.
    ledger=Ledger(path,model.initial,model); start=time.perf_counter(); final=ledger.verify(head); replay=time.perf_counter()-start
    old=model.initial; maxima=dict(bits=0,state_bytes=0,receipt_bytes=0); gross={k:F(0) for k in 'EDBT'}; cancelled=0
    ref=FrictionSurface(source,mask); t=ref.initial; carbon=[0,0,0]; l1=[0,0]; ref_head=None
    for seq, raw in ledger.db.execute('SELECT seq,body FROM epoch_events WHERE seq>0 ORDER BY seq'):
        b=json.loads(raw); s=b['state']; r=b['receipt']; g,err,c=audit(model,old,s,r); cancelled+=c
        for k,v in g.items():gross[k]+=v
        for k,v in stats(model,s,r).items():maxima[k]=max(maxima[k],v)
        if seq==30:assert pin(s)==OLD30[f]
        if seq<=10:
            t,_=ref(t,'advance',dict(opening=pin(t),dt_ns=1000000))
            for k in s['carbon']:
                for j in (0,1):carbon[j]=max(carbon[j],abs(s['carbon'][k][j]-t['carbon'][k][j]))
            for j in (0,1):l1[j]=max(l1[j],sum(abs(s['carbon'][k][j]-t['carbon'][k][j]) for k in s['carbon']))
            carbon[2]=max(carbon[2],abs(s['carbon_out']-t['carbon_out']))
            if seq==10:ref_head=pin(t);assert ref_head==OLD10[f]
        old=s
    assert old==final['state']; assert ledger.db.execute('pragma integrity_check').fetchone()==('ok',) and not ledger.db.execute('pragma foreign_key_check').fetchall();ledger.close()
    assert hashlib.sha256(p.read_bytes()).hexdigest()==original
    result=dict(factor=f,requested=steps,accepted=head[0],failure=failure,head=head,state_pin=pin(old),batch_seconds=times,replay_seconds=replay,db_bytes=path.stat().st_size,maxima=maxima,receipt_audits=head[0],cancelled_subunits=cancelled,gross_kg={k:float(v) for k,v in gross.items()},carbon_10ms_max_ng=carbon,carbon_10ms_max_l1_ng=l1,exact_reference_head=ref_head)
    print(json.dumps(result,sort_keys=True),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('factor',type=int,choices=(1,2));ap.add_argument('path',type=Path);ap.add_argument('--steps',type=int,default=100,choices=range(30,129));a=ap.parse_args();run(a.factor,a.path,a.steps)

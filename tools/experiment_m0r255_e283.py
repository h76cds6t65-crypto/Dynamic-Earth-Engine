import json,sqlite3,tempfile
from pathlib import Path
from contextlib import closing
from copy import deepcopy
from src import m0_v19 as n, m0_v18 as base, core_recovery_audit as audit
from src.m0 import canonical,digest,Rejected
from src.deep_frame_reference import MAX_NS,JULIAN_YEAR_NS
from src.e283_receipt_clock import export,load,verify_against,encode_ticks
MS=10**6;END=2*MS
OFFSETS=(0,10**9*JULIAN_YEAR_NS,13_800_000_000*JULIAN_YEAR_NS,MAX_NS-END)
def reject(fn):
    try:fn()
    except (ValueError,Rejected):return 1
    raise AssertionError('expected rejection')
def run(root):
    out=[]
    for i in range(2):
        p=root/f'w{i}.db';w=n.World(p);receipts=[];retries=0
        try:
            for v,(due,priority) in enumerate(((MS,0),(END,2),(END,1))):
                cmd=n.command(f's{v}',v,'schedule',event_id=f'e{v}',due=due,priority=priority,move=base.movement(amount=v+1))
                r=w.execute('alice',cmd,1);receipts.append(r);assert w.execute('alice',cmd,1)==r;retries+=1
            for v,t in enumerate((MS,END),3):
                cmd=n.command(f't{v}',v,'step',to=t);r=w.execute('coordinator',cmd,1);receipts.append(r);assert w.execute('coordinator',cmd,1)==r;retries+=1
            w.checkpoint();before=audit.snapshot(w);bad=reject(lambda:w.execute('coordinator',n.command('giant',5,'step',to=OFFSETS[1]),1));assert audit.snapshot(w)==before
            assert w.snapshot()['stock']['water']=={'A':69994,'B':30006}
            expected=[0,0,0,MS,END];assert [r['tick'] for r in receipts]==expected
            assert [x['event_id'] for x in receipts[-1]['effects'] if 'event_id' in x]==['3:e2','2:e1']
            entries=[];checks=0;rejected=bad
            for a in OFFSETS:
                raw,pin=export(w,a,END);b=verify_against(w,raw,pin);rows=b['records'];assert len(rows)==5
                for v,(row,t,r) in enumerate(zip(rows,expected,receipts),1):
                    assert (row['version'],row['native_ns'],row['deep_ns'],row['receipt_sha256'])==(v,str(t),str(a+t).zfill(31),digest(r));checks+=4
                    assert int(row['deep_ns'])-a==t;checks+=1
                assert int(rows[-1]['deep_ns'])-int(rows[-2]['deep_ns'])==MS;checks+=1
                assert rows==sorted(rows,key=lambda q:(q['deep_ns'],q['version']));checks+=1
                path=root/f'x{i}-{a}.db'
                with closing(sqlite3.connect(path)) as db:
                    db.execute('CREATE TABLE export(raw TEXT NOT NULL,pin TEXT NOT NULL) STRICT');db.execute('INSERT INTO export VALUES(?,?)',(raw,pin));db.commit()
                with closing(sqlite3.connect(path)) as db: saved=db.execute('SELECT raw,pin FROM export').fetchone()
                assert saved==(raw,pin);assert verify_against(w,*saved)==b;checks+=2
                rejected+=reject(lambda:load(raw,'0'*64))
                for mut in ('reorder','remove','duplicate','tick','epoch','extra','offset','receipt','identity'):
                    q=deepcopy(b)
                    if mut=='reorder':q['records'][0],q['records'][1]=q['records'][1],q['records'][0]
                    elif mut=='remove':q['records'].pop()
                    elif mut=='duplicate':q['records'].append(q['records'][-1])
                    elif mut=='tick':q['records'][0]['deep_ns']='1'
                    elif mut=='epoch':q['manifest']['epoch']='UTC'
                    elif mut=='extra':q['manifest']['extra']=True
                    elif mut=='offset':q['manifest']['offset_ns']=str(a+1)
                    elif mut=='receipt':q['records'][0]['receipt_sha256']='1'*64
                    elif mut=='identity':q['manifest']['identity']=n.identity('natural')
                    rejected+=reject(lambda:verify_against(w,canonical(q),digest(q)))
                entries.append((raw,pin))
            for a,l in ((True,END),(-1,END),(MAX_NS,END),(0,END-1),(0,False)):
                rejected+=reject(lambda:export(w,a,l))
            w.close();w=n.World(p);assert audit.snapshot(w)==before
            cp=root/f'copy{i}.db';assert n.recover_copy(p,cp)==before['state']
            with closing(n.World(cp)) as other:
                assert audit.snapshot(other)==before
                for raw,pin in entries:assert verify_against(w,raw,pin)==verify_against(other,raw,pin)
            out.append(dict(commits=5,retries=retries,checks=checks,rejected=rejected,pins=[p for _,p in entries],snapshot=digest(before),water=w.snapshot()['stock']['water']))
        finally:w.close()
    assert out[0]==out[1]
    return dict(worlds=2,commits=10,retries=10,offsets=list(map(str,OFFSETS)),checks=sum(r['checks'] for r in out),rejections=sum(r['rejected'] for r in out),reopens=2,recover_copies=2,results=out,scope='synthetic read-only anchored export; native time remains local')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td:print(json.dumps(run(Path(td)),sort_keys=True,indent=2))

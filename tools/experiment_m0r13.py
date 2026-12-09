"""Run identical bounded persistent sequences on parent and candidate."""
import json,tempfile
from pathlib import Path
from src import m0_v19 as r,core_recovery_audit as audit
from src.m0 import digest,Rejected
from tools.experiment_m0r02 import C,transfer,boundary,exercise

def sequence(root,kind):
    w=r.World(Path(root)/(kind+'.db')); events=[]; ver=0
    def run(actor,op,**a):
        nonlocal ver
        cmd=r.command(f'{kind}-{ver}',ver,op,**a);rec=w.execute(actor,cmd,1)
        assert w.execute(actor,cmd,1)==rec
        events.append(dict(op=op,receipt=digest(rec),state=digest(w.snapshot())));ver+=1
        return rec
    try:
        if kind=='mixed':
            for i,n in enumerate((2,3)):
                run('alice','schedule',event_id=str(i),due=C,priority=1-i,move=r.base.movement(amount=n),reserve=True)
            run('coordinator','step',to=C,proposals=[transfer('w'),transfer('g','grain',8,after=['w'])])
            s=w.verify();assert s['stock']['water']['A']==69985 and not s['pending']
        elif kind=='revoked':
            run('alice','schedule',event_id='x',due=C,priority=0,move=r.base.movement(amount=2),reserve=True)
            run('admin','permission',subject='alice',kind='water',allow=False)
            rec=run('coordinator','step',to=C);assert rec['effects'][-1]['status']=='FAILED'
        elif kind=='boundary':
            run('coordinator','step',to=C,proposals=[boundary('in','input','A',70000,20),boundary('out','output','B',30000,8)])
            run('coordinator','step',to=2*C);assert w.verify()['boundary']['water']=={'in':5,'out':2}
        elif kind=='reservation':
            run('alice','schedule',event_id='x',due=C,priority=0,move=r.base.movement(amount=69999),reserve=True)
            before=audit.snapshot(w)
            try:w.execute('coordinator',r.command('bad',ver,'step',to=C,proposals=[transfer('w')]),1)
            except Rejected as exc:events.append(dict(rejected=str(exc)))
            else:raise AssertionError('reservation failure expected')
            assert audit.snapshot(w)==before
            run('alice','cancel',event_id='1:x');run('coordinator','step',to=C,proposals=[transfer('w')])
        else:raise ValueError(kind)
        w.checkpoint();fp=audit.fingerprints(w);w.verify()
    finally:w.close()
    w=r.World(Path(root)/(kind+'.db'))
    try:assert audit.fingerprints(w)==fp
    finally:w.close()
    return dict(events=events,final=fp)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:
        print(json.dumps({k:sequence(root,k) for k in ('mixed','revoked','boundary','reservation')},sort_keys=True,indent=2))

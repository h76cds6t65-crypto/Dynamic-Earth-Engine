"""Same persistent sequences run on M0R13 and M0R14; only stdlib."""
import json,tempfile
from pathlib import Path
from src import m0_v19 as r,core_recovery_audit as audit
from src.m0 import digest,Rejected
from tools.experiment_m0r02 import C


def sequence(root,kind):
    path=Path(root)/(kind+'.db');w=r.World(path);events=[];ver=0
    def run(actor,op,**a):
        nonlocal ver
        p=r.command(f'{kind}-{ver}-{len(events)}',ver,op,**a);rec=w.execute(actor,p,1)
        assert w.execute(actor,p,1)==rec
        events.append(dict(op=op,receipt=digest(rec),state=digest(w.snapshot())));ver+=1
        return rec
    def reject(actor,op,**a):
        p=r.command(f'{kind}-reject-{len(events)}',ver,op,**a);before=audit.snapshot(w)
        try:w.execute(actor,p,1)
        except Rejected as exc:events.append(dict(op=op,rejected=str(exc)))
        else:raise AssertionError('rejection expected')
        assert audit.snapshot(w)==before
    def schedule(n=2,**kw):return dict(event_id='x',due=C,priority=0,move=r.base.movement(amount=n),reserve=True)|kw
    try:
        if kind=='cancel_reuse':
            run('alice','schedule',**schedule());reject('bob','cancel',event_id='1:x');run('alice','cancel',event_id='1:x');run('alice','schedule',**schedule(3));reject('alice','cancel',event_id='1:x');run('admin','cancel',event_id='3:x')
        elif kind=='revoke_restore':
            run('alice','schedule',**schedule());run('admin','permission',subject='alice',kind='water',allow=False);reject('alice','schedule',**schedule());run('admin','permission',subject='alice',kind='water',allow=True);run('coordinator','step',to=C);assert w.verify()['stock']['water']['A']==69998
        elif kind=='revoked_due':
            run('alice','schedule',**schedule());run('admin','permission',subject='alice',kind='water',allow=False);assert run('coordinator','step',to=C)['effects'][-1]['status']=='FAILED';assert w.verify()['stock']['water']['A']==70000
        elif kind=='reserve':
            run('alice','schedule',**schedule(69999));reject('alice','schedule',**schedule(2));reject('alice','permission',subject='alice',kind='water',allow=True);run('admin','cancel',event_id='1:x');run('alice','schedule',**schedule(70000));run('coordinator','step',to=C);assert w.verify()['stock']['water']['A']==0
        elif kind=='noops':
            run('admin','permission',subject='alice',kind='water',allow=True);run('admin','permission',subject='alice',kind='water',allow=False);run('admin','permission',subject='alice',kind='water',allow=False);reject('admin','permission',subject='alice',kind='water',allow=1);reject('admin','permission',subject='missing',kind='water',allow=True);run('admin','permission',subject='alice',kind='water',allow=True)
        else:raise ValueError(kind)
        w.checkpoint();fp=audit.fingerprints(w);w.verify()
    finally:w.close()
    w=r.World(path)
    try:assert audit.fingerprints(w)==fp
    finally:w.close()
    return dict(events=events,final=fp)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:
        print(json.dumps({k:sequence(root,k) for k in ('cancel_reuse','revoke_restore','revoked_due','reserve','noops')},sort_keys=True,indent=2))

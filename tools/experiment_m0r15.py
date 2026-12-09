"""Persistent parent/current lifecycle comparison; identical script for both."""
import json,tempfile
from pathlib import Path
from src import m0_v19 as r, delegation as d, core_recovery_audit as audit
from src.m0 import digest,Rejected
C=d.CYCLE

def sequence(root,kind):
    profile='natural' if kind=='natural' else 'civil'
    path=Path(root)/(kind+'.db');w=r.World(path,profile=profile);events=[]
    def run(actor,op,**a):
        s=w.snapshot();p=r.command(f'{kind}-{len(events)}',s['version'],op,profile=profile,**a);rec=w.execute(actor,p,s['generation']);assert w.execute(actor,p,w.snapshot()['generation'])==rec
        events.append(dict(op=op,receipt=digest(rec),state=digest(w.snapshot())));return rec
    def reject(actor,op,lease=None,**a):
        s=w.snapshot();p=r.command(f'{kind}-{len(events)}',s['version'],op,profile=profile,**a);before=audit.snapshot(w)
        try:w.execute(actor,p,s['generation'] if lease is None else lease)
        except Rejected as exc:events.append(dict(op=op,rejected=str(exc)))
        else:raise AssertionError('expected rejection')
        assert audit.snapshot(w)==before
    def plan(key,dues=(C,)):
        return dict(plan_id=key,principal='alice',expires=4*C,budget=dict(d.zero(),material_g=4,work_slots=4),actions=[dict(due=due,op='build',args=dict(project_id=key+str(i),plot='r3c2' if i==0 else 'r3c4',kind='farm')) for i,due in enumerate(dues)])
    try:
        if kind=='rotation':
            run('admin','delegate',**plan('z'));run('admin','delegate',**plan('a'));reject('alice','rotate');rec=run('admin','rotate');assert [x['plan_id'] for x in rec['effects']]==['a','z'];reject('admin','rotate',lease=1);run('coordinator','step',to=C);run('admin','delegate',**dict(plan('new',(2*C,)),expires=4*C));run('coordinator','step',to=2*C)
        elif kind=='revoke':
            run('admin','delegate',**plan('p',(C,2*C)));reject('bob','revoke_delegate',plan_id='p');run('coordinator','step',to=C);run('alice','revoke_delegate',plan_id='p');run('alice','revoke_delegate',plan_id='p');run('admin','rotate');run('coordinator','step',to=2*C)
        elif kind=='invalid':
            reject('alice','delegate',**plan('p'));run('admin','delegate',**plan('p'));reject('admin','delegate',**plan('p'));reject('admin','revoke_delegate',plan_id='missing');reject('admin','rotate',extra=1);run('admin','rotate');run('admin','rotate')
        elif kind=='natural':
            reject('admin','delegate',**plan('p'));run('admin','rotate');run('coordinator','step',to=C);run('admin','rotate')
        else:raise ValueError(kind)
        w.checkpoint();fp=audit.fingerprints(w);w.verify()
    finally:w.close()
    w=r.World(path,profile=profile)
    try:assert audit.fingerprints(w)==fp
    finally:w.close()
    return dict(events=events,final=fp)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:
        print(json.dumps({k:sequence(root,k) for k in ('rotation','revoke','invalid','natural')},sort_keys=True,indent=2))

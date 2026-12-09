"""Same script on parent and candidate, persistent journal/receipt fingerprints."""
import json,tempfile
from pathlib import Path
from src import m0_v19 as r, delegation as d, core_recovery_audit as audit
from src.m0 import digest,Rejected
C=d.CYCLE

def action(op,due,**args):return dict(op=op,due=due,args=args)
def build(key,plot='r3c2',due=C):return action('build',due,project_id=key,plot=plot,kind='farm')
def sequence(root,kind):
    profile='natural' if kind=='natural' else 'civil';path=Path(root)/(kind+'.db');w=r.World(path,profile=profile);events=[]
    def run(actor,op,**a):
        s=w.snapshot();p=r.command(f'{kind}-{len(events)}',s['version'],op,profile=profile,**a);rec=w.execute(actor,p,s['generation']);assert w.execute(actor,p,w.snapshot()['generation'])==rec
        events.append(dict(op=op,receipt=digest(rec),state=digest(w.snapshot()),delegated=[e for e in rec['effects'] if 'index' in e and 'plan_id' in e]));return rec
    def reject(actor,op,**a):
        s=w.snapshot();p=r.command(f'{kind}-{len(events)}',s['version'],op,profile=profile,**a);before=audit.snapshot(w)
        try:w.execute(actor,p,s['generation'])
        except Rejected as exc:events.append(dict(op=op,rejected=str(exc)))
        else:raise AssertionError('expected rejection')
        assert audit.snapshot(w)==before
    def plan(key,actions,principal='alice',expires=4*C,**budget):return run('admin','delegate',plan_id=key,principal=principal,expires=expires,budget=dict(d.zero(),**budget),actions=actions)
    def step(to):return run('coordinator','step',to=to)
    try:
        if kind=='direct':
            run('alice','build',project_id='p',village='A',plot='r3c2',kind='farm');reject('bob','cancel_build',project_id='p');run('alice','cancel_build',project_id='p');run('alice','build',project_id='q',village='A',plot='r3c2',kind='road');step(C);reject('alice','cancel_build',project_id='q')
        elif kind=='flood':
            run('coordinator','sea_level',level_mm=5000);reject('alice','build',project_id='p',village='A',plot='r3c2',kind='farm');run('coordinator','sea_level',level_mm=0);run('alice','build',project_id='p',village='A',plot='r3c2',kind='farm');run('alice','cancel_build',project_id='p')
        elif kind=='trade':
            plan('seller',[action('offer',C,contract_id='c',buyer='B',grain_g=2,price=3,expiry=4*C)],grain_offer_g=2);step(C)
            plan('buyer',[action('accept',2*C,contract_id='c')],principal='bob',tokens=3)
            plan('ship',[action('dispatch',2*C,contract_id='c'),build('q','r3c4',3*C)],expires=5*C,cargo_g=2,work_slots=3,material_g=2);step(2*C);run('alice','revoke_delegate',plan_id='ship');step(3*C);step(4*C)
        elif kind=='conflict':
            plan('z',[build('z')],material_g=4,work_slots=4);plan('a',[build('a')],material_g=4,work_slots=4);reject('coordinator','step',to=2*C);step(C);step(2*C)
        elif kind=='budget':
            plan('p',[build('p'),build('q','r3c4',2*C)],material_g=2,work_slots=2);step(C);step(2*C);step(3*C)
        elif kind=='rotate':
            plan('p',[build('p')],material_g=4,work_slots=4);run('admin','rotate');step(C);step(2*C)
        elif kind=='natural':step(C);step(2*C)
        else:raise ValueError(kind)
        w.checkpoint();fp=audit.fingerprints(w);w.verify()
    finally:w.close()
    w=r.World(path,profile=profile)
    try:assert audit.fingerprints(w)==fp
    finally:w.close()
    return dict(events=events,final=fp)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:print(json.dumps({k:sequence(root,k) for k in ('direct','flood','conflict','budget','natural')},sort_keys=True,indent=2))

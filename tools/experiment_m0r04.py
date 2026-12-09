"""Deterministic persistent fingerprints; run independently in parent/current trees."""
import json, pathlib, tempfile
from src import m0_v19 as r, delegation as d, core_recovery_audit as audit
from src.m0 import digest
from tools.experiment_m0r01 import commands
C=d.CYCLE


def sequence(kind):
    if kind=='baseline': return commands()
    steps=[('alice','offer',dict(contract_id='x',seller='A',buyer='B',grain_g=1,price=2,expiry=4*C)),('bob','accept',dict(contract_id='x'))]
    if kind=='delegated':
        steps += [('admin','delegate',dict(plan_id='ship',principal='alice',expires=4*C,budget=dict(d.zero(),cargo_g=1,work_slots=1),actions=[dict(op='dispatch',due=C,args=dict(contract_id='x'))])),('coordinator','step',dict(to=C)),('coordinator','step',dict(to=2*C)),('coordinator','step',dict(to=3*C))]
    elif kind=='hold':
        steps += [('alice','dispatch',dict(contract_id='x')),('coordinator','sea_level',dict(level_mm=5000)),('coordinator','step',dict(to=C)),('coordinator','step',dict(to=2*C)),('coordinator','sea_level',dict(level_mm=0)),('coordinator','step',dict(to=3*C))]
    else: raise ValueError(kind)
    return [(a,r.command(f'{kind}-{i}',i,op,**args),1) for i,(a,op,args) in enumerate(steps)]


def exercise(root,kind):
    path=pathlib.Path(root)/f'{kind}.db';w=r.World(path);rows=[]
    try:
        for actor,p,g in sequence(kind):
            rec=w.execute(actor,p,g);s=w.snapshot();rows.append(dict(op=p['op'],receipt=digest(rec),state=digest(s),status=next(iter(s['trade']['contracts'].values()),{}).get('status')))
        w.checkpoint();expected=audit.fingerprints(w);s=w.verify();assert next(iter(s['trade']['contracts'].values()))['status']=='DELIVERED'
    finally:w.close()
    w=r.World(path)
    try:assert audit.fingerprints(w)==expected
    finally:w.close()
    return dict(events=rows,final=expected,tokens=s['trade']['tokens'])


def main():
    with tempfile.TemporaryDirectory() as root:
        print(json.dumps({k:exercise(root,k) for k in ('baseline','delegated','hold')},indent=2))
if __name__=='__main__':main()

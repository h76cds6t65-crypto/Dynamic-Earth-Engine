"""Same script on parent and current PYTHONPATH; compare persistent fingerprints."""
import json,tempfile
from pathlib import Path
from src import m0_v19 as r,core_recovery_audit as audit
from src.m0 import digest
from tools.experiment_m0r04 import exercise,C


def extra(root,kind):
    rows=[]
    def add(actor,op,**args):rows.append((actor,op,args))
    for k in ('b','a'):
        add('alice','offer',contract_id=k,seller='A',buyer='B',grain_g=1,price=2,expiry=3*C)
        if kind=='multi':
            add('bob','accept',contract_id=k);add('alice','dispatch',contract_id=k)
    if kind=='expire':add('alice','withdraw',contract_id='b')
    for i in range(1,3 if kind=='multi' else 4):add('coordinator','step',to=i*C)
    path=Path(root)/(kind+'.db');w=r.World(path);events=[]
    try:
        for i,(actor,op,args) in enumerate(rows):
            cmd=r.command(f'{kind}-{i}',i,op,**args);rec=w.execute(actor,cmd,1)
            assert w.execute(actor,cmd,1)==rec
            events.append(dict(op=op,receipt=digest(rec),state=digest(w.snapshot())))
        w.checkpoint();fp=audit.fingerprints(w);s=w.verify()
        expected={'a':'DELIVERED','b':'DELIVERED'} if kind=='multi' else {'a':'EXPIRED','b':'WITHDRAWN'}
        assert {k:v['status'] for k,v in s['trade']['contracts'].items()}==expected
    finally:w.close()
    w=r.World(path)
    try:assert audit.fingerprints(w)==fp
    finally:w.close()
    return dict(events=events,final=fp,tokens=s['trade']['tokens'],statuses=expected)

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:
        print(json.dumps({**{k:exercise(root,k) for k in ('baseline','delegated','hold')},**{k:extra(root,k) for k in ('multi','expire')}},indent=2))

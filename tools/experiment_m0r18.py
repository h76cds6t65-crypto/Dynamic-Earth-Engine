"""Persistent parent/current comparisons, same inputs on both versions."""
import json,tempfile
from pathlib import Path
from tools.experiment_m0r17 import sequence
from src import m0_v19 as r, core_recovery_audit as audit, road_villages as v
from src.m0 import digest

def cohort(root):
    w=r.World(Path(root)/'cohort.db'); events=[]
    def run(actor,op,**a):
        s=w.snapshot(); p=r.command(str(len(events)),s['version'],op,**a); rec=w.execute(actor,p,s['generation']); assert w.execute(actor,p,w.snapshot()['generation'])==rec
        events.append(dict(op=op,receipt=digest(rec),state=digest(w.snapshot())))
    try:
        run('coordinator','birth',village='A',count=2)
        run('alice','offer',contract_id='c',seller='A',buyer='B',grain_g=6,price=3,expiry=3*v.CYCLE)
        run('coordinator','step',to=v.CYCLE)
        run('coordinator','mature',village='A',count=1,cohort='dependent',level=3)
        run('coordinator','step',to=2*v.CYCLE)
        run('coordinator','step',to=3*v.CYCLE)
        w.checkpoint();fp=audit.fingerprints(w);w.verify()
    finally:w.close()
    w=r.World(Path(root)/'cohort.db')
    try:assert audit.fingerprints(w)==fp
    finally:w.close()
    return dict(events=events,final=fp)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:print(json.dumps(dict({k:sequence(root,k) for k in ('direct','flood','trade','budget','natural')},cohort=cohort(root)),sort_keys=True,indent=2))

"""Run in untouched parent and candidate; canonical persistent equality."""
import json,tempfile,pathlib
from src import m0_v19 as r, road_land as land, core_recovery_audit as audit
from src.m0 import digest
C=land.CYCLE

def sequence(kind):
    def step(i):return ('coordinator','step',dict(to=i*C))
    def sea(level):return ('coordinator','sea_level',dict(level_mm=level))
    def build(id,plot,kind):return ('alice','build',dict(project_id=id,village='A',plot=plot,kind=kind))
    if kind=='population':
        return [build('house','r3c4','house'),step(1),('coordinator','migrate',dict(village='B',destination='A',count=1,cohort='adult',level=4)),('coordinator','birth',dict(village='A',count=1)),('coordinator','mature',dict(village='A',count=1,cohort='dependent',level=2)),('coordinator','death',dict(village='A',count=1,cohort='adult',level=2)),step(2)]
    if kind=='flood':return [build('h','r3c4','house'),sea(5000),step(1),step(2),step(3),step(4),sea(0),build('h2','r3c4','house'),('alice','cancel_build',dict(project_id='h2'))]
    raise ValueError(kind)

def exercise(root,kind):
    p=pathlib.Path(root)/(kind+'.db');w=r.World(p);events=[]
    try:
        for i,(actor,op,args) in enumerate(sequence(kind)):
            receipt=w.execute(actor,r.command(f'{kind}-{i}',i,op,**args),1);events.append(dict(op=op,receipt=digest(receipt),state=digest(w.snapshot())))
        w.checkpoint();final=audit.fingerprints(w)
    finally:w.close()
    w=r.World(p)
    try:assert audit.fingerprints(w)==final
    finally:w.close()
    return dict(events=events,final=final)

def main():
    with tempfile.TemporaryDirectory() as root:print(json.dumps({k:exercise(root,k) for k in ('population','flood')},indent=2))
if __name__=='__main__':main()

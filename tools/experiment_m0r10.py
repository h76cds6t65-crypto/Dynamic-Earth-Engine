"""Exact E049 bounded active runtime experiment. No timing in fingerprints."""
import copy,json,tempfile
from pathlib import Path
from src import road_natural as hyd,m0_v19 as runtime,core_recovery_audit as audit,road_land as land
from src.m0 import digest
POLICIES=((1,1),(2,2),(3,1),(7,4),(64,2))
C=250_000_000

def world_events(profile):
    common=[('coordinator','sea_level',dict(level_mm=5000)),('coordinator','step',dict(to=C)),('coordinator','sea_level',dict(level_mm=0)),('coordinator','step',dict(to=2*C))]
    if profile=='natural':return common
    return [('alice','build',dict(project_id='A',village='A',plot='r3c2',kind='road')),('bob','build',dict(project_id='B',village='B',plot='r3c3',kind='road')),('coordinator','step',dict(to=C)),('alice','offer',dict(contract_id='x',seller='A',buyer='B',grain_g=1,price=1,expiry=2*C)),('bob','accept',dict(contract_id='x')),('alice','dispatch',dict(contract_id='x')),('coordinator','step',dict(to=2*C)),('coordinator','sea_level',dict(level_mm=5000)),('coordinator','step',dict(to=3*C)),('coordinator','sea_level',dict(level_mm=0)),('coordinator','step',dict(to=4*C))]

def world_run(root,profile,partition):
    path=Path(root)/'w.db';w=runtime.World(path,profile=profile,partition=partition);rows=[]
    try:
        for i,(actor,op,args) in enumerate(world_events(profile)):
            p=runtime.command(str(i),i,op,profile=profile,**args);rec=w.execute(actor,p,1)
            assert w.execute(actor,p,1)==rec
            rows.append(dict(op=op,receipt=digest(rec),state=digest(w.snapshot())))
        cp=w.checkpoint();final=audit.fingerprints(w)
        if profile=='civil':assert w.snapshot()['trade']['contracts']['x']['status']=='DELIVERED'
    finally:w.close()
    for alternative in (None,(3,2)):
        w=runtime.World(path,profile=profile,partition=alternative)
        try:assert audit.fingerprints(w)==final and w.checkpoint()==cp
        finally:w.close()
    recovered=runtime.recover_copy(path,Path(root)/'copy.db',profile=profile)
    assert digest(recovered)==final['state']
    return dict(events=rows,final=final,checkpoint=cp)

def main():
    rows=[];worlds=[]
    for factor in (1,2,4):
        for level in (-500,0,5000):
            for paved in (frozenset(),frozenset(('r2c2','r3c2'))):
                for op in (hyd.fixed_step,hyd.step):
                    s=hyd.genesis(factor);hyd.change(s,0,level,owned_coast=True);end=hyd.verify(s,0)[-1]//2;ref=copy.deepcopy(s)
                    kwargs=dict(owned_coast=True,owned_step=True,paved=paved)
                    rr=op(ref,0,end,**kwargs)
                    for policy in POLICIES:
                        x=copy.deepcopy(s);r=op(x,0,end,partition=policy,**kwargs)
                        assert x==ref and r==rr
                        rows.append(dict(factor=factor,level=level,paved=sorted(paved),op=op.__name__,policy=policy,state=digest(x),receipt=digest(r)))
    for profile in ('civil','natural'):
        with tempfile.TemporaryDirectory() as root:reference=world_run(root,profile,None)
        for policy in POLICIES:
            with tempfile.TemporaryDirectory() as root:got=world_run(root,profile,policy)
            assert got==reference
            worlds.append(dict(profile=profile,policy=policy,**got))
    print(json.dumps(dict(steps=rows,worlds=worlds),indent=2))
if __name__=='__main__':main()

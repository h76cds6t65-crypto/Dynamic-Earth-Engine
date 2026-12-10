import tempfile,json
from pathlib import Path
from src import m0_v19 as v
from src.w04_authority_audit import audit
from src.m0 import canonical

def run():
    out={}
    for profile in ('natural','civil'):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'world.db';w=v.World(path,profile=profile); rows=[]
            for i,(actor,op,args) in enumerate([('coordinator','step',{'to':10000000}),('coordinator','sea_level',{'level_mm':100}),('coordinator','step',{'to':20000000}),('admin','rotate',{}),('coordinator','step',{'to':30000000}),('coordinator','sea_level',{'level_mm':1000}),('coordinator','sea_level',{'level_mm':0})]):
                s=w.snapshot();p=v.command(f'a{i}',s['version'],op,profile=profile,**args);r=w.execute(actor,p,s['generation']);a=w.snapshot();row=audit(s,a,r)
                dup=w.execute(actor,p,a['generation']);assert dup==r and w.snapshot()==a
                rows.append(dict(op=op,audit=row));w.checkpoint()
            assert len(rows[-2]['audit']['after']['sea'])>len(rows[-2]['audit']['prior']['sea']) and len(rows[-1]['audit']['after']['sea'])<len(rows[-1]['audit']['prior']['sea']);end=w.verify();w.close();w=v.World(path,profile=profile);assert w.verify()==end;w.close();out[profile]=rows
    return out
if __name__=='__main__':print(canonical(run()))

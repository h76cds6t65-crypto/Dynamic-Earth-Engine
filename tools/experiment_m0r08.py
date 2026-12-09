"""Run in untouched parent and current trees for exact persistent comparisons."""
import json, tempfile, pathlib
from src import m0_v19 as r, road_natural as hyd, core_recovery_audit as audit
from src.m0 import digest

def exercise(root, profile):
    path=pathlib.Path(root)/(profile+'.db'); w=r.World(path,profile=profile); rows=[]
    try:
        for i,(op,args) in enumerate([('sea_level',dict(level_mm=5000)),('step',dict(to=250000000)),('sea_level',dict(level_mm=0)),('step',dict(to=500000000))]):
            p=r.command('c'+str(i),i,op,profile=profile,**args); rec=w.execute('coordinator',p,1)
            assert w.execute('coordinator',p,1)==rec
            rows.append(dict(op=op,receipt=digest(rec),state=digest(w.snapshot())))
        w.checkpoint(); final=audit.fingerprints(w)
    finally:w.close()
    w=r.World(path,profile=profile)
    try:assert audit.fingerprints(w)==final
    finally:w.close()
    return dict(events=rows,final=final)

def boundary():
    rows=[]
    for f in (1,2,4):
        s=hyd.genesis(f)
        for z in (5000,0,-500):
            rec=hyd.change(s,0,z,**({'owned_coast':True} if hasattr(hyd,'_reconcile') else {}));rows.append(dict(factor=f,level=z,state=digest(s),receipt=digest(rec)))
    return rows

def main():
    with tempfile.TemporaryDirectory() as root:print(json.dumps(dict(worlds={k:exercise(root,k) for k in ('civil','natural')},boundary=boundary()),indent=2))
if __name__=='__main__':main()

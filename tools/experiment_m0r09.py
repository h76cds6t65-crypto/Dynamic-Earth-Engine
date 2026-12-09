"""Run this script under parent and current PYTHONPATH; no timing in fingerprints."""
import json,tempfile,inspect
from src import road_natural as hyd
from src.m0 import digest
from tools.experiment_m0r08 import exercise

def main():
    rows=[]; kwargs={'owned_coast':True}
    if 'owned_step' in inspect.signature(hyd.fixed_step).parameters:kwargs['owned_step']=True
    for f in (1,2,4):
        for z in (0,5000,-500):
            s=hyd.genesis(f);hyd.change(s,0,z,owned_coast=True);end=hyd.verify(s,0)[-1]//2
            for op in (hyd.fixed_step,hyd.step):
                r=op(s,s['solver_tick'],s['solver_tick']+end,**kwargs)
                rows.append(dict(factor=f,level=z,op=op.__name__,state=digest(s),receipt=digest(r)))
    with tempfile.TemporaryDirectory() as root:
        print(json.dumps(dict(worlds={p:exercise(root,p) for p in ('civil','natural')},steps=rows),indent=2))
if __name__=='__main__':main()

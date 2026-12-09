"""Reproducible synthetic civilization pilot; no real agronomic timescale."""
import json,tempfile,pathlib
from src.m0_v12 import World,command
from src.villages import CYCLE
from src.m0 import digest

def run(flood=False):
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'world.db');rows=[]
        try:
            def op(name,**args):
                s=w.snapshot();return w.execute('coordinator',command(str(s['version']),s['version'],name,**args),s['generation'])
            if flood:op('sea_level',level_mm=5000)
            for i in range(1,9):
                r=op('step',to=i*CYCLE);s=w.snapshot();n=s['natural'];c=s['civil'];v=c['villages']
                rows.append(dict(cycle=i,tick_ns=s['tick'],intake_water_ng=n['water_ng']['r2c2'],water_residual_ng=sum(n['water_ng'].values())-n['initial_ng']-n['rain_in_ng']-n['sea_in_ng']+n['sea_out_ng']+n['irrigation_out_ng'],solid_residual_ng=sum(n['bed_solid_ng'].values())+sum(n['suspended_ng'].values())+n['sediment_out_ng']-n['initial_solid_ng'],grain_residual_g=sum(x['grain_g']-x['harvest_g']+x['consumed_g'] for x in v.values())-16,adaptive_trials=r['effects'][0]['trials'],accepted_physics_substeps=sum(len(x['substeps']) for x in r['effects'][0]['accepted']),civil_updates=sum('villages' in x for x in r['effects']),receipt=r['effects'][-1],villages=v))
            s=w.verify();h=w.checkpoint();return dict(flood=flood,rows=rows,final_state_hash=digest(s),checkpoint=h)
        finally:w.close()
if __name__=='__main__':print(json.dumps(dict(baseline=run(),flood=run(True)),indent=2,sort_keys=True))

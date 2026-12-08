"""Report synthetic morphodynamics from committed world states."""
import json, pathlib, tempfile
from src.m0_v8 import World, command
from src import sediment as s

def run(level,dt,seconds):
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'world.db')
        def op(name,**args):
            a=w.snapshot();return w.execute('coordinator',command(str(a['version']),a['version'],name,**args),a['generation'])['effects'][0]
        def record():
            a=w.verify()['natural']; return dict(tick_ns=a['solver_tick'],sea_level_mm=a['sea_level_mm'],sea=a['sea'],elevation_mm=a['elevation_mm'],water_ng=a['water_ng'],bed_solid_ng=a['bed_solid_ng'],suspended_ng=a['suspended_ng'],water_total_ng=sum(a['water_ng'].values()),initial_water_ng=a['initial_ng'],rain_in_ng=a['rain_in_ng'],sea_in_ng=a['sea_in_ng'],sea_out_ng=a['sea_out_ng'],water_error_ng=sum(a['water_ng'].values())-(a['initial_ng']+a['rain_in_ng']+a['sea_in_ng']-a['runoff_out_ng']-a['sea_out_ng']),initial_solid_ng=a['initial_solid_ng'],bed_total_ng=sum(a['bed_solid_ng'].values()),suspended_total_ng=sum(a['suspended_ng'].values()),sediment_out_ng=a['sediment_out_ng'],solid_error_ng=sum(a['bed_solid_ng'].values())+sum(a['suspended_ng'].values())+a['sediment_out_ng']-a['initial_solid_ng'])
        try:
            op('sea_level',level_mm=5000);op('sea_level',level_mm=level); initial=record(); steps=[]
            for i in range(seconds*s.NS//dt):
                r=op('step',to=(i+1)*dt); a=record(); a.update(eroded_ng=sum(r['eroded_ng'].values()),deposited_ng=sum(r['deposited_ng'].values()),coast_reconciliation=r['coast_reconciliation'],bed_delta_mm=r['bed_delta_mm']); steps.append(a)
            return dict(level_mm=level,step_ns=dt,initial=initial,steps=steps,checkpoint=w.checkpoint())
        finally:w.close()
if __name__=='__main__':
    print(json.dumps(dict(fixture='artificial high-water initialization, then prescribed retreat; no real-world time or erosion calibration',runs=[run(999,s.NS,1),run(0,s.NS,5),run(0,s.NS//2,5),run(0,s.NS//4,5)]),indent=2))

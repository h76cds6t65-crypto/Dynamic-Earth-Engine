"""Fixed synthetic profile/projection comparison. Same host, warm functions only."""
import json,platform,sqlite3,time,statistics,tempfile,pathlib
from src import m0_v18 as w,world_projection as p,road_land as land,road_natural as hyd
from src.m0 import digest
C=land.CYCLE

def run():
    with tempfile.TemporaryDirectory() as d:
        a=w.World(pathlib.Path(d)/'civil.db');b=w.World(pathlib.Path(d)/'natural.db',profile='natural')
        def op(world,actor,operation,**args):
            s=world.snapshot();return world.execute(actor,w.command(str(s['version']),s['version'],operation,profile=s['profile'],**args),s['generation'])
        op(a,'alice','build',project_id='roadA',village='A',plot='r3c2',kind='road');op(a,'bob','build',project_id='roadB',village='B',plot='r3c3',kind='road')
        records=[];reference=hyd.genesis()
        for i in range(1,5):
            if i==3:
                op(a,'coordinator','sea_level',level_mm=5000);op(b,'coordinator','sea_level',level_mm=5000);hyd.change(reference,(i-1)*C,5000)
            if i==4:
                op(a,'coordinator','sea_level',level_mm=0);op(b,'coordinator','sea_level',level_mm=0);hyd.change(reference,(i-1)*C,0)
            op(a,'coordinator','step',to=i*C);op(b,'coordinator','step',to=i*C);hyd.step(reference,(i-1)*C,i*C)
            x=a.snapshot();y=b.snapshot();assert y['natural']==reference and y['natural']['irrigation_out_ng']==0
            pa=a.observe();pb=b.observe();assert pa==p.reference(x) and pb==p.reference(y)
            records.append(dict(cycle=i,civil_irrigation_ng=x['natural']['irrigation_out_ng'],natural_irrigation_ng=y['natural']['irrigation_out_ng'],natural_reference_equal=True,civil_area_mm2=pa['area_mm2'],civil_road_area_mm2=pa['registered_use_area_mm2']['road'],civil_wet_road_mm2=pa['ocean_overlay_area_mm2']['road'],natural_area_mm2=pb['area_mm2'],civil_state_hash=digest(x),natural_state_hash=digest(y)))
        assert a.verify()==x and b.verify()==y;a.checkpoint();b.checkpoint();a.close();b.close()
        expected=p.reference(x);assert p.project(x)==expected
        samples=[];n=2000
        for trial in range(5):
            row={}
            for name,f in ([('reference',p.reference),('indexed',p.project)] if trial%2==0 else [('indexed',p.project),('reference',p.reference)]):
                start=time.perf_counter()
                for _ in range(n): result=f(x)
                row[name+'_s']=time.perf_counter()-start;assert result==expected
            samples.append(row)
        r=statistics.median(z['reference_s'] for z in samples);o=statistics.median(z['indexed_s'] for z in samples)
        return dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,platform=platform.platform(),records=records,benchmark=dict(scope='100 cells, two completed projects; warm same-host projection only',calls_per_trial=n,paired_trials=samples,reference_median_s=r,indexed_median_s=o,reduction_pct=(r-o)/r*100,output_sha256=digest(expected)))
if __name__=='__main__':print(json.dumps(run(),indent=2))

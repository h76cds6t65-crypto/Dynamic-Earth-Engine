"""Fixed synthetic workload; fresh process vs same process/fresh database."""
import json, pathlib, statistics, subprocess, sys, tempfile, time
from src.m0_v7 import World, command
from src.surface import NS

def run():
    start=time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'world.db')
        try:
            for v,h in enumerate((1000,2000,0,-2000,5000,0)):
                s=w.snapshot(); w.execute('coordinator',command(f'sea{v}',s['version'],'sea_level',level_mm=h),1)
                s=w.snapshot(); w.execute('coordinator',command(f'step{v}',s['version'],'step',to=s['tick']+NS),1)
            s=w.verify()['natural']; h=w.checkpoint()
            error=sum(s['water_ng'].values())-(s['initial_ng']+s['rain_in_ng']+s['sea_in_ng']-s['runoff_out_ng']-s['sea_out_ng'])
            assert error==0
        finally: w.close()
    return {'seconds':time.perf_counter()-start,'hash':h,'balance_error_ng':error}

def main():
    if '--worker' in sys.argv:
        print(json.dumps(run())); return
    cold=[]; warm=[]
    for _ in range(5):
        t=time.perf_counter(); p=subprocess.run([sys.executable,'-m','tools.benchmark_m1c','--worker'],capture_output=True,text=True,check=True); cold.append(dict(json.loads(p.stdout),wall_seconds=time.perf_counter()-t))
    for _ in range(5):warm.append(run())
    assert len({r['hash'] for r in cold+warm})==1
    print(json.dumps({'fixture':'six sea-level changes and six 1-s steps, replay/checkpoint, fresh DB each','cold':cold,'warm':warm,'median_cold_wall_s':statistics.median(r['wall_seconds'] for r in cold),'median_warm_s':statistics.median(r['seconds'] for r in warm)},indent=2))
if __name__=='__main__':main()

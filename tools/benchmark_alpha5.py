"""Preregistered fixed-load local baseline, not equivalent A/B."""
import json, pathlib, statistics, subprocess, sys, tempfile, time, platform, sqlite3, resource
from src.m0_v5 import World, command
from src import natural

def run():
    t=time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'world.db')
        try:
            for i in range(20): w.execute('coordinator',command(f'step-{i}',i,'step',to=(i+1)*natural.NS),1)
            s=w.verify(); h=w.checkpoint(); n=s['natural']; assert n['rain_in_ng']==4400*natural.NS; assert sum(n['water_ng'].values())+n['ocean_out_ng']==4500*natural.NS
        finally:w.close()
    return dict(seconds=time.perf_counter()-t,checkpoint=h,rain_ng=n['rain_in_ng'],out_ng=n['ocean_out_ng'],stock_ng=sum(n['water_ng'].values()),process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

def main():
    if '--child' in sys.argv: print(json.dumps(run())); return
    cold=[]; warm=[]
    for _ in range(5):
        t=time.perf_counter(); r=json.loads(subprocess.check_output([sys.executable,'-m','tools.benchmark_alpha5','--child'])); r['wall_seconds']=time.perf_counter()-t;cold.append(r)
    for _ in range(5):warm.append(run())
    assert len({r['checkpoint'] for r in cold+warm})==1
    print(json.dumps(dict(fixture='20 x 1 s M1a fixed grid steps; full replay and checkpoint',python=sys.version,sqlite=sqlite3.sqlite_version,platform=platform.platform(),cold=cold,warm=warm,cold_median_s=statistics.median(r['wall_seconds'] for r in cold),warm_median_s=statistics.median(r['seconds'] for r in warm),limitations='Linux ru_maxrss is process lifetime peak; warm not per-run RSS; no cache flush, no equivalent A/B, same host'),indent=2))
if __name__=='__main__':main()

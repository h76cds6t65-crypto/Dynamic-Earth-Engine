"""Candidate baseline; new DB each repetition, no cache eviction."""
import json, pathlib, platform, resource, sqlite3, statistics, subprocess, sys, tempfile, time
from src.m0_v2 import World,intent,GENESIS

def run():
    start=time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        w=World(str(pathlib.Path(d)/'world.db'))
        try:
            for n in range(100):
                a,b,actor=('A','B','alice') if n%2==0 else ('B','A','bob')
                w.transfer(actor,intent(str(n),source=a,destination=b,expected_version=n,tick=n+1),1)
            s=w.verify()
            if s != dict(version=100,tick=100,stock=GENESIS): raise RuntimeError('fixture mismatch')
        finally: w.close()
    return {'seconds':time.perf_counter()-start,'process_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'verified_transfers':100}

def main():
    if '--child' in sys.argv: print(json.dumps(run())); return
    cold=[]; warm=[]
    for _ in range(5):
        start=time.perf_counter(); p=subprocess.run([sys.executable,'-m','tools.benchmark','--child'],capture_output=True,text=True,check=True,timeout=60); elapsed=time.perf_counter()-start
        cold.append(dict(json.loads(p.stdout),subprocess_wall_seconds=elapsed))
    for _ in range(5): warm.append(run())
    print(json.dumps({'fixture':'100 transfers, fresh SQLite DB; no OS cache flush','python':sys.version,'sqlite':sqlite3.sqlite_version,'platform':platform.platform(),'cold':cold,'warm':warm,'cold_wall_median_seconds':statistics.median(x['subprocess_wall_seconds'] for x in cold),'warm_median_seconds':statistics.median(x['seconds'] for x in warm),'note':'n=5; max not stable p95; RSS high water includes interpreter. Candidate baseline only; no A/B.'},indent=2))
if __name__=='__main__': main()

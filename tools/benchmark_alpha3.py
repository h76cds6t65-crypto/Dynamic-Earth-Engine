"""Candidate scheduler baseline, no OS cache eviction, not an alpha2 A/B."""
import json,pathlib,platform,sqlite3,statistics,subprocess,sys,tempfile,time
from src.m0_v3 import World,command,movement,genesis
try: import resource
except ImportError: resource=None

def run():
    start=time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        w=World(str(pathlib.Path(d)/'world.db'))
        try:
            version=0
            for i in range(30):
                kind='water' if i%2==0 else 'grain'
                w.execute('alice',command(f's{i}',version,'schedule',event_id=f'e{i}',due=i+1,priority=0,move=movement(kind=kind)),1);version+=1
            for end in (10,20,30):
                r=w.execute('coordinator',command(f'a{end}',version,'advance',to=end),1);version+=1
                if len(r['effects'])!=10 or any(e['status']!='APPLIED' for e in r['effects']): raise RuntimeError('event count')
            s=w.verify(); expected=genesis();expected.update(tick=30,version=33,stock={'water':{'A':69985,'B':30015},'grain':{'A':11985,'B':8015}})
            if s!=expected: raise RuntimeError('fixture mismatch')
            h=w.checkpoint()
        finally:w.close()
    return {'seconds':time.perf_counter()-start,'peak_rss_native_units':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None,'events':30,'commands':33,'checkpoint_hash':h}
def main():
    if '--child' in sys.argv:print(json.dumps(run()));return
    cold=[];warm=[]
    for _ in range(5):
        start=time.perf_counter();p=subprocess.run([sys.executable,'-m','tools.benchmark_alpha3','--child'],capture_output=True,text=True,check=True,timeout=60);cold.append(dict(json.loads(p.stdout),wall_seconds=time.perf_counter()-start))
    for _ in range(5):warm.append(run())
    assert len({x['checkpoint_hash'] for x in cold+warm})==1
    print(json.dumps(dict(fixture='30 scheduled transfers + 3 advance commands; full replay and checkpoint',python=sys.version,sqlite=sqlite3.sqlite_version,platform=platform.platform(),cold=cold,warm=warm,cold_wall_median_seconds=statistics.median(x['wall_seconds'] for x in cold),warm_median_seconds=statistics.median(x['seconds'] for x in warm),note='RSS Linux KiB/macOS bytes; process lifetime high water. n=5; no stable p95, no OS cache eviction, no alpha2 equivalence or absolute performance claim.'),indent=2))
if __name__=='__main__':main()

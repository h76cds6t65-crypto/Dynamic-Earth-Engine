"""Bounded coupling fixture baseline, not equivalent to earlier discrete benchmarks."""
import json, pathlib, platform, sqlite3, statistics, subprocess, sys, tempfile, time
from src.m0_v4 import World, command, genesis, REGISTRY, FRAME
from src.coupling import NS, proposal, read, write, flow
try:
    import resource
except ImportError:
    resource=None

def run():
    start=time.perf_counter()
    with tempfile.TemporaryDirectory() as d:
        w=World(pathlib.Path(d)/'world.db')
        try:
            for i in range(10):
                ps=[]
                for kind,a,b,rate in [('water',70000,30000,3),('grain',12000,8000,2)]:
                    r=REGISTRY[kind]
                    ps.append(proposal(kind,r['owner'],[read(kind,'A',a-i*rate),read(kind,'B',b+i*rate)],
                                       [write(kind,'A'),write(kind,'B')],flow(kind,r['owner'],r['unit'],FRAME,'A','B',rate)))
                receipt=w.execute('coordinator',command(f'step-{i}',i,'couple',to=(i+1)*NS,proposals=ps),1)
                if len(receipt['effects'])!=2:raise RuntimeError('receipt count')
            expected=genesis();expected.update(tick=10*NS,version=10,stock={'water':{'A':69970,'B':30030},'grain':{'A':11980,'B':8020}})
            s=w.verify()
            if s!=expected:raise RuntimeError('fixture mismatch')
            h=w.checkpoint()
        finally:w.close()
    return dict(seconds=time.perf_counter()-start,peak_rss_native_units=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None,commands=10,proposals=20,checkpoint_hash=h)

def main():
    if '--child' in sys.argv:print(json.dumps(run()));return
    cold=[];warm=[]
    for _ in range(5):
        start=time.perf_counter();p=subprocess.run([sys.executable,'-m','tools.benchmark_alpha4','--child'],capture_output=True,text=True,check=True,timeout=60);cold.append(dict(json.loads(p.stdout),wall_seconds=time.perf_counter()-start))
    for _ in range(5):warm.append(run())
    if len({x['checkpoint_hash'] for x in cold+warm})!=1:raise RuntimeError('nondeterminism')
    print(json.dumps(dict(fixture='10 steps, 20 independent flux proposals, full replay and checkpoint',python=sys.version,sqlite=sqlite3.sqlite_version,platform=platform.platform(),cold=cold,warm=warm,cold_wall_median_seconds=statistics.median(x['wall_seconds'] for x in cold),warm_median_seconds=statistics.median(x['seconds'] for x in warm),note='No OS cache flush; n=5 each; RSS process lifetime high water (Linux KiB); no equivalent A/B or production performance claim.'),indent=2))
if __name__=='__main__':main()

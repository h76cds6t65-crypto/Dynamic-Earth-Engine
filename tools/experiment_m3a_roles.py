"""Paired local projection timing; no physical advancement during benchmark."""
import json, platform, statistics, tempfile, time
from pathlib import Path
from src import m0_v18 as runtime, player_roles as roles
from src.m0 import digest

def main():
    with tempfile.TemporaryDirectory() as d:
        w=runtime.World(Path(d)/'world.db')
        try:
            s=w.snapshot(); h=digest(s); session=roles.Session('alice','person','overview')
            baseline=roles.view(s,session,reference=True); candidate=roles.view(s,session)
            assert baseline==candidate
            times={'reference':[],'indexed':[]}; signatures=[]
            for i in range(5):
                for name in (('reference','indexed') if i%2==0 else ('indexed','reference')):
                    start=time.perf_counter_ns()
                    for _ in range(1000):result=roles.view(s,session,reference=name=='reference')
                    times[name].append(time.perf_counter_ns()-start)
                    assert result==baseline;signatures.append(digest(result))
            assert digest(w.verify())==h
            med={k:statistics.median(v) for k,v in times.items()}
            result=dict(environment=platform.platform(),python=platform.python_version(),cells=len(s['natural']['water_ng']),visible_cells=len(candidate['cells']),repetitions=1000,times_ns=times,median_ns=med,reduction_percent=(1-med['indexed']/med['reference'])*100,output_hashes=signatures,unchanged_world_hash=h,observer=roles.observe(w,session.select(mode='observer')),person=candidate,scope='local synthetic read-only; no auth/intent or scientific admission')
            print(json.dumps(result,indent=2,sort_keys=True))
        finally:w.close()
if __name__=='__main__':main()

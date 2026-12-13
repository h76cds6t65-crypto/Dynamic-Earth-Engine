"""Segmented retry of matched full-chain cost; no change in workload or thresholds."""
import argparse,gc,json,time,tracemalloc
from pathlib import Path
from tools.audit_m0r236_chain import verify

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('pins');p.add_argument('output');p.add_argument('--peak',action='store_true');a=p.parse_args();pins=json.loads(Path(a.pins).read_text());ref=None
    # Separate peak pass uses an untimed reference, as in the frozen protocol.
    if a.peak:
        ref=verify(a.directory,pins)
        for s in (False,True):
            gc.collect();tracemalloc.start();out=verify(a.directory,pins,streaming=s);peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop();assert out==ref
            with open(a.output,'a') as f:f.write(json.dumps({'streaming':s,'peak':peak})+'\n')
    else:
        for i in range(5):
            row={}
            for s in ([False,True] if i%2==0 else [True,False]):
                gc.collect();t=time.perf_counter_ns();out=verify(a.directory,pins,streaming=s);row['stream' if s else 'read']=time.perf_counter_ns()-t
                if ref is None:ref=out
                assert out==ref
            with open(a.output,'a') as f:f.write(json.dumps(row)+'\n')

import json,statistics,time,tracemalloc,tempfile
from pathlib import Path
from src.r02_joint_checkpoint import context,Journal
from tools.experiment_r02_joint_checkpoint import scenarios


def benchmark():
    _,a,b,_,c,x=next(s for s in scenarios() if s[1].side==300 and s[3]=='moving')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'bench.db';j=Journal(path,c,x)
        for _ in range(2):j.commit(j.head()[0],250000,2)
        j.close()
        def run(cached):
            cc=c if cached else context(a,b,c.bed,c.epoch)
            j=Journal(path,cc,x)
            try:return j.verify()
            finally:j.close()
        pairs=[];peaks=[]
        for i in range(7):
            t={};out={}
            for flag in ((False,True) if i%2==0 else (True,False)):
                start=time.perf_counter_ns();out[flag]=run(flag);t[flag]=time.perf_counter_ns()-start
            assert out[False]==out[True];pairs.append([t[False],t[True]])
        for flag in (False,True):
            tracemalloc.start();run(flag);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
        return dict(scope='full 2-window replay, cached context preparation excluded',cells=len(x),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

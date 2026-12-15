import json,statistics,tempfile,time,tracemalloc
from pathlib import Path
from functools import partial
from src.r02_journal_tiers import Mirror,chain
from tools.experiment_r02_journal_tiers import physical_rows,physics


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        m=Mirror(Path(tmp)/'mirror.db');rows=physical_rows(1,'pulse',12)
        m.refresh(rows,None,chain(rows),partial(physics,1,'pulse'))
        queries=(0,4,8,12,3,7,11,12)*4
        def run(indexed):
            return tuple(m.lookup(k) if indexed else next(r for r in m.rows() if r[0]==k) for k in queries)
        pairs=[];peaks=[]
        for i in range(7):
            t={};out={}
            for flag in ((False,True) if i%2==0 else (True,False)):
                start=time.perf_counter_ns();out[flag]=run(flag);t[flag]=time.perf_counter_ns()-start
            assert out[False]==out[True]==tuple(rows[k] for k in queries);pairs.append([t[False],t[True]])
        for flag in (False,True):
            tracemalloc.start();run(flag);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
        m.close()
    return dict(scope='32 mixed hot/cold point lookups; existing mirror, no physical replay or construction',queries=len(queries),hot_queries=queries.count(12),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),python_peaks_bytes=peaks)

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

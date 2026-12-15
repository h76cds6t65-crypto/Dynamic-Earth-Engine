import json,statistics,tempfile,time,tracemalloc
from pathlib import Path
from src.m0_v2 import connect
from src.r02_journal_archive import export,verify,encode,decode,MAX_ROWS
from tools.experiment_r02_journal_archive import fixture
from tools.experiment_r02_worker_checkpoint import cases


def benchmark():
    *_,c,x=next(v for v in cases() if v[0]==0 and v[1:3]==(300,200) and not v[3])
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'source.db';j=fixture(path,c,x,8);expected=j.head()[0]
        rows=tuple(j.db.execute('SELECT seq,pin,body FROM joint ORDER BY seq'))
        batches=tuple(rows[i:i+MAX_ROWS] for i in range(0,len(rows),MAX_ROWS))
        def run(level):return tuple(encode(b,level) for b in batches)
        def check(encoded):return tuple(r for b,e in zip(batches,encoded,strict=True) for r in decode((b[0][0],b[-1][0],*e)))
        sizes={str(k):sum(len(e[2]) for e in run(k)) for k in (1,6,9)}
        for k in (1,6,9):assert check(run(k))==rows
        pairs=[];peaks=[]
        for i in range(7):
            t={}
            for k in ((1,6) if i%2==0 else (6,1)):
                start=time.perf_counter_ns();out=run(k);t[k]=time.perf_counter_ns()-start;assert check(out)==rows
            pairs.append([t[1],t[6]])
        for k in (1,6):
            tracemalloc.start();run(k);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
        dest=Path(tmp)/'archive.db';export(j,dest,expected);db=connect(dest);replay_pairs=[]
        for i in range(7):
            t={};out={}
            for k in ((0,1) if i%2==0 else (1,0)):
                start=time.perf_counter_ns();out[k]=j.verify() if k==0 else verify(j,db,expected);t[k]=time.perf_counter_ns()-start
            assert out[0]==out[1];replay_pairs.append([t[0],t[1]])
        db.close();j.close()
    return dict(scope='3:2 wet 8-step actual rows; encode includes serialization, replay excludes export and opening DB',compressed_bytes=sizes,encode_pairs_ns=pairs,level1_over_6_median=statistics.median(a/b for a,b in pairs),level1_wins=sum(a<b for a,b in pairs),python_peaks_bytes=peaks,replay_pairs_ns=replay_pairs,archive_over_source_median=statistics.median(b/a for a,b in replay_pairs),archive_wins=sum(b<a for a,b in replay_pairs))

if __name__=='__main__':print(json.dumps(benchmark(),sort_keys=True))

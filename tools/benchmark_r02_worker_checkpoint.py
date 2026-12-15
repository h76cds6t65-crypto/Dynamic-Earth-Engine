"""Measure verification relocation, not solver speed; identical proposal and journal result."""
from contextlib import contextmanager
from concurrent.futures import ProcessPoolExecutor
import json,multiprocessing as mp,statistics,tempfile,time
from pathlib import Path
import src.r02_joint_checkpoint as jc
from src.r02_regional_workers import propose
from tools.experiment_r02_worker_checkpoint import cases,DT,STEPS


def science():
    *_,c,x=next(v for v in cases() if v[1:3]==(300,200) and not v[3]);ctx=mp.get_context('spawn')
    with tempfile.TemporaryDirectory() as tmp:
        j=jc.Journal(Path(tmp)/'proposal.db',c,x)
        with ProcessPoolExecutor(1,mp_context=ctx) as a,ProcessPoolExecutor(1,mp_context=ctx) as b:
            p,_=propose(j,j.head()[0],DT,STEPS,workers={'A':a,'B':b})
        j.close();orig=jc.tx;records=[];n=0
        def run(pre):
            nonlocal n
            n+=1;j=jc.Journal(Path(tmp)/f'b{n}.db',c,x);lock=[]
            @contextmanager
            def measured(db):
                with orig(db):
                    t=time.perf_counter_ns()
                    try:yield
                    finally:lock.append(time.perf_counter_ns()-t)
            jc.tx=measured
            try:
                t=time.perf_counter_ns();result=j.commit(p.expected,DT,STEPS,proposal=p,preverify=pre);elapsed=time.perf_counter_ns()-t
            finally:jc.tx=orig
            assert j.verify()[1:]==result;j.close();return result,elapsed,lock[0]
        for i in range(7):
            d={k:run(k) for k in ((False,True) if i%2==0 else (True,False))};assert d[False][0]==d[True][0]
            records.append([d[False][1],d[True][1],d[False][2],d[True][2]])
        return {'scope':'one 3:2 fixed-bed two-step proposal; lock-held body excludes SQLite lock acquisition and final commit; includes insert; no IPC or proposal generation','pairs_ns':records,'elapsed_median_ratio':statistics.median(b/a for a,b,_,_ in records),'lock_body_median_ratio':statistics.median(d/c for _,_,c,d in records),'lock_body_wins':sum(d<c for _,_,c,d in records),'elapsed_wins':sum(b<a for a,b,_,_ in records)}

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

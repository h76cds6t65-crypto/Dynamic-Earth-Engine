"""Bounded actual native replay and recovery comparisons; deterministic science."""
import json, sqlite3, tempfile, subprocess, sys, time, statistics, tracemalloc
from contextlib import closing
from pathlib import Path
from src.m0 import canonical, digest, Rejected
from src.physical_durable_candidate import World, command
from src.streaming_history_candidate import StreamingWorld, compare_outbox
from tools.experiment_m0r166_physical_durable import case, dump
from tools.experiment_m0r163_aquifer_river import forcing as wf, check as wc
from tools.experiment_m0r164_biomass import forcing as bf, check as bc, independent_totals

LENGTHS=(1,8,32,64)

def make_history(path,i,n,cls=World):
    c,s,df=case(i); w=cls(path,c,s); cur=s; cmds=[]; receipts=[]
    w.checkpoint()
    for j in range(n+1):
        kind='water' if j<n else 'biomass'
        f=wf(c,cur,df,q=100 if i>=2 and j==0 else 0,x=50 if i==2 and j==0 else 0,a=50 if i>=2 and j==0 else 0,b=-20 if i>=2 and j==0 else 0) if kind=='water' else bf(c,cur,df)
        cmd=command(w,cur,j,str(j),kind,f); ref=(wc if kind=='water' else bc)(c,cur,f)
        r=w.execute(cmd); assert json.loads(r)['native']==json.loads(canonical(ref))
        cur=ref['state']; assert independent_totals(cur['state'])==independent_totals(s['state'])
        cmds.append(cmd); receipts.append(r)
        if j in (0,n//2,n): w.checkpoint()
    rows=dump(w); assert w.verify()==cur; w.close()
    return c,s,cur,cmds,receipts,rows

def reject(fn):
    try: fn()
    except Rejected: return 1
    raise AssertionError('accepted invalid input')

def child(path,i,cmdfile,when):
    c,s,_=case(i); w=StreamingWorld(path,c,s)
    w.execute(json.loads(Path(cmdfile).read_text()),crash=when)
    raise AssertionError('no exit')

def copy_db(src,dst):
    with closing(sqlite3.connect(src)) as a, closing(sqlite3.connect(dst)) as b:a.backup(b)

def science():
    records=[]; faults=[]; corruptions=0; rejects=0; retries=0
    with tempfile.TemporaryDirectory() as d:
        for i,n in enumerate(LENGTHS):
            p=Path(d)/f'ref{i}'; c,s,final,cmds,receipts,rows=make_history(p,i,n)
            # Same historical DB, both original and candidate, no writes on verify.
            before=p.read_bytes()
            for cls in (World,StreamingWorld):
                w=cls(p,c,s); assert w.verify()==final and dump(w)==rows
                for j in (0,n):
                    assert w.execute(cmds[j])==receipts[j]; retries+=1
                for bad in (dict(cmds[0],id='stale'),dict(cmds[0],tick=999),dict(cmds[0],identity='foreign'),command(w,final,n+1,'terminal','water',{})):
                    rejects+=reject(lambda:w.execute(bad))
                assert dump(w)==rows; w.close()
            assert p.read_bytes()==before
            # Independent outbox corruption shapes, each checked by both validators.
            controls=["UPDATE head SET pin='bad'","UPDATE journal SET receipt='{}' WHERE seq=1","DELETE FROM outbox WHERE seq=1","UPDATE outbox SET receipt='{}' WHERE seq=1","INSERT INTO outbox VALUES(999,'extra')","UPDATE checkpoint SET pin='bad' WHERE seq=0","INSERT INTO checkpoint VALUES(999,'bad')","UPDATE outbox SET receipt=NULL WHERE seq=1"]
            for k,sql in enumerate(controls):
                bad=Path(d)/f'bad{i}-{k}';copy_db(p,bad)
                with closing(sqlite3.connect(bad)) as db, db:db.execute(sql)
                damaged=bad.read_bytes()
                for cls in (World,StreamingWorld):
                    corruptions+=reject(lambda:cls(bad,c,s))
                assert bad.read_bytes()==damaged
            records.append(dict(case=i,water_commands=n,commits=n+1,native_stages=6*n+8,checkpoints=len(rows['checkpoint']),state_pin=digest(final),logical_pin=digest(rows),totals=independent_totals(final['state']),db_bytes=p.stat().st_size))
        # Actual subprocess exits on candidate, reference independently committed history.
        for i in (0,2):
            p=Path(d)/f'faultref{i}'; c,s,final,cmds,receipts,rows=make_history(p,i,1); q=Path(d)/f'fault{i}'; w=StreamingWorld(q,c,s);w.checkpoint();w.close()
            for j,cmd in enumerate(cmds):
                cf=Path(d)/'command.json';cf.write_text(canonical(cmd))
                for when,code in [('before',81),('after',82)]:
                    proc=subprocess.run([sys.executable,'-m','tools.experiment_m0r175_history','child',str(q),str(i),str(cf),when],capture_output=True,text=True)
                    assert proc.returncode==code,(proc.returncode,proc.stderr)
                    w=StreamingWorld(q,c,s); st=w.verify(); assert w._head()[2]==j+(when=='after')
                    assert digest(st)==(json.loads(receipts[j])['after'] if when=='after' else cmd['before'])
                    if when=='after':
                        assert w.execute(cmd)==w.execute(cmd,indexed=False)==receipts[j]; retries+=2;w.checkpoint()
                    w.close(); faults.append(dict(case=i,seq=j+1,when=when,exit=code))
            w=World(q,c,s);assert dump(w)==rows and w.verify()==final;w.close()
    return dict(records=records,process_exits=faults,corruption_rejected=corruptions,command_rejected=rejects,retries=retries)

def cost():
    profiles=[];pairs=[]
    with tempfile.TemporaryDirectory() as d:
        for i,n in enumerate(LENGTHS):
            p=Path(d)/f'cost{i}'; c,s,final,_,_,rows=make_history(p,i,n); before=p.read_bytes(); peak={}; times={}; outbox_peak={}
            worlds=[World(p,c,s),StreamingWorld(p,c,s)]
            try:
                for k,w in enumerate(worlds):
                    # Separate allocation run from wall-time run. Existing open connections, no OS cold claim.
                    start=time.perf_counter_ns();assert w.verify()==final;times[str(k)]=time.perf_counter_ns()-start
                    tracemalloc.start();assert w.verify()==final;_,peak[str(k)]=tracemalloc.get_traced_memory();tracemalloc.stop()
                    # Isolate exact comparison memory to separate from native replay peak.
                    w.db.execute('BEGIN')
                    try:
                        tracemalloc.start()
                        if k:compare_outbox(w.db)
                        else:assert list(w.db.execute('SELECT seq,receipt FROM journal ORDER BY seq'))==list(w.db.execute('SELECT * FROM outbox ORDER BY seq'))
                        _,outbox_peak[str(k)]=tracemalloc.get_traced_memory();tracemalloc.stop()
                    finally:w.db.rollback()
                if n==LENGTHS[-1]:
                    for j in range(5):
                        pair={}
                        for k in ([0,1] if j%2==0 else [1,0]):
                            start=time.perf_counter_ns()
                            for _ in range(2):assert worlds[k].verify()==final
                            pair[str(k)]=time.perf_counter_ns()-start
                        pairs.append(pair)
                assert all(dump(w)==rows for w in worlds)
            finally:
                for w in worlds:w.close()
            assert p.read_bytes()==before
            profiles.append(dict(commits=n+1,db_bytes=p.stat().st_size,verify_ns=times,python_peak_bytes=peak,outbox_peak_bytes=outbox_peak))
    ratios=[p['1']/p['0'] for p in pairs];med=statistics.median(ratios);fast=sum(x<1 for x in ratios)
    # Predetermined: bounded speed nonregression <= 1.05 median and >= 25% reduction of full replay Python peak at largest history.
    memory_ratio=profiles[-1]['python_peak_bytes']['1']/profiles[-1]['python_peak_bytes']['0']
    return dict(profiles=profiles,pairs_ns=pairs,calls_per_side=2,median_ratio=med,faster_pairs=fast,memory_ratio=memory_ratio,adopted=med<=1.05 and memory_ratio<=.75,thresholds=dict(time_ratio=1.05,memory_ratio=.75),scope='full native replay; streaming outbox equality only')

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='child':child(sys.argv[2],int(sys.argv[3]),sys.argv[4],sys.argv[5])
    else:print(canonical(cost() if 'cost' in sys.argv else science()))

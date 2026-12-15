"""Synthetic transaction-layer controls; no R02 hydraulic validation."""
import hashlib
import json
import multiprocessing as mp
from pathlib import Path
import tempfile
import sqlite3
from statistics import median
from time import perf_counter_ns
from src.r02_epoch_ledger import Ledger, canonical, pin, token


INITIAL = {'cells':[24,0], 'mesh':'coarse'}


def model(state, kind, req):
    cells = state['cells']
    if kind == 'advance':
        if set(req) != {'dt_ns','amount'} or type(req['amount']) is not int or not 0 <= req['amount'] <= cells[0]:
            raise ValueError('synthetic transfer')
        q=req['amount']
        out=[cells[0]-q,cells[1]+q]+cells[2:]
        return {'cells':out,'mesh':state['mesh']}, {'amount':q}
    if set(req) != {'mesh'} or req['mesh'] == state['mesh']:
        raise ValueError('synthetic remap')
    if req['mesh']=='fine' and state['mesh']=='coarse' and all(v%2==0 for v in cells):
        out=[x for v in cells for x in (v//2,v//2)]
    elif req['mesh']=='coarse' and state['mesh']=='fine':
        out=[cells[0]+cells[1],cells[2]+cells[3]]
    else:
        raise ValueError('synthetic mesh')
    return {'cells':out,'mesh':req['mesh']}, {'total':sum(out)}


def child(path, head, mode):
    l=Ledger(path,INITIAL,model)
    l.commit(head,'remap',{'mesh':'fine'},crash=mode)


def reject(fn):
    try:fn()
    except ValueError:return 1
    raise AssertionError('accepted')


def science(*, processes=True):
    counts=dict(events=0,remaps=0,advances=0,rejections=0,crashes=0,forged=0)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'world.db'; l=Ledger(path,INITIAL,model)
        head=token(l.genesis())
        # Two actual subprocess exits, one before and one after transaction commit.
        for mode,exitcode in ([('before',81),('after',82)] if processes else []):
            p=mp.get_context('spawn').Process(target=child,args=(path,head,mode))
            p.start();p.join(20)
            if p.is_alive():p.terminate();p.join();raise RuntimeError('timeout')
            assert p.exitcode==exitcode
            l.close();l=Ledger(path,INITIAL,model)
            if mode=='after':
                head=token(l.next(l.genesis(),'remap',{'mesh':'fine'}))
                counts['events']+=1;counts['remaps']+=1
            assert l.verify(head)['tick']==0
            counts['crashes']+=1
        if not processes:
            head=l.commit(head,'remap',{'mesh':'fine'})
            counts['events']+=1;counts['remaps']+=1
        for i in range(8):
            old=head
            head=l.commit(head,'advance',{'dt_ns':250000,'amount':2})
            counts['events']+=1;counts['advances']+=1
            counts['rejections']+=reject(lambda:l.commit(old,'advance',{'dt_ns':1,'amount':0}))
            mesh='coarse' if i%2==0 else 'fine'
            head=l.commit(head,'remap',{'mesh':mesh})
            counts['events']+=1;counts['remaps']+=1
            assert head[2]==(i+1)*250000 and sum(l.verify(head)['state']['cells'])==24
        for bad in (head[:2]+(float(head[2]),)+head[3:],head[:-1]+('bad',)):
            counts['rejections']+=reject(lambda:l.verify(bad))
        for kind,req in [('advance',{'dt_ns':0,'amount':0}),('advance',{'dt_ns':True,'amount':0}),('remap',{'mesh':'coarse','dt_ns':10}),('remap',{'mesh':'fine'})]:
            counts['rejections']+=reject(lambda:l.commit(head,kind,req))
        assert l.verify(head)['tick']==2000000
        original=l.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq').fetchall()
        # Rehash entire forged chain and supply forged external head: physical callback must still reject.
        for type_only in (True,False):
            previous=None
            for seq,h,raw in original:
                b=json.loads(raw)
                if seq==1:b['receipt']['total']=24.0 if type_only else 25
                b['prior']=previous
                previous=pin(b)
                l.db.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',(previous,canonical(b),seq))
            counts['forged']+=reject(lambda:l.verify(head[:-1]+(previous,)))
            l.db.executemany('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',[(h,raw,seq) for seq,h,raw in original])
        assert l.verify(head)['tick']==2000000
        # Deletion of latest event is not accepted with the caller's retained anchor.
        l.db.execute('DELETE FROM epoch_events WHERE seq=?',(head[0],))
        counts['rejections']+=reject(lambda:l.verify(head))
        l.db.execute('INSERT INTO epoch_events VALUES(?,?,?)',original[-1])
        # Force SQLite to abort insertion; transaction must leave old head intact.
        l.db.execute("CREATE TRIGGER deny_event BEFORE INSERT ON epoch_events BEGIN SELECT RAISE(ABORT,'test fault'); END")
        try:
            l.commit(head,'advance',{'dt_ns':1,'amount':0})
        except sqlite3.IntegrityError:
            counts['sql_rollbacks']=1
        else:
            raise AssertionError('insert fault accepted')
        l.db.execute('DROP TRIGGER deny_event')
        assert l.verify(head)['tick']==2000000
        # Stale writer connection cannot advance an older head.
        other=Ledger(path,INITIAL,model)
        newer=l.commit(head,'advance',{'dt_ns':1,'amount':0})
        counts['events']+=1;counts['advances']+=1
        counts['rejections']+=reject(lambda:other.commit(head,'advance',{'dt_ns':1,'amount':0}))
        assert other.verify(newer)==l.verify(newer)
        other.close();l.close()
    return dict(counts=counts,head=newer,scope='synthetic transaction model; real hydraulic integration NOT_RUN',process_exit_test=processes)


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        l=Ledger(Path(tmp)/'bench.db',INITIAL,model)
        head=token(l.genesis())
        for i in range(100):
            head=l.commit(head,'advance',{'dt_ns':1,'amount':0})
        pairs=[]
        for i in range(9):
            times={}
            for reuse in ((False,True) if i%2==0 else (True,False)):
                t=perf_counter_ns()
                for _ in range(10):
                    assert token(l._replay(reuse_bytes=reuse))==head
                times[reuse]=perf_counter_ns()-t
            pairs.append([times[False],times[True]])
        l.close()
        ratios=[b/a for a,b in pairs]
        return dict(pairs_ns=pairs,median_ratio=median(ratios),wins=sum(x<1 for x in ratios),rows=101,scope='synthetic full replay, redundant canonical serialization removed')


if __name__=='__main__':
    import sys
    print(json.dumps(benchmark() if '--bench' in sys.argv else science(processes='--local' not in sys.argv),sort_keys=True))

# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Parallel plain R02 verification for a recovered copy. No external prefix trust.

Each worker rederives every canonical row in [lo, hi) from the preceding
committed body. Join by the verified predecessor hash and consecutive index,
never by the timestamp alone. Recheck every database byte against these pins
before authorizing the first append and again before and after the seal.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from multiprocessing import get_context
from multiprocessing.util import Finalize
import os
from pathlib import Path
import sqlite3
from time import monotonic

from follow_front import finish
from run_basin import LocalBasin,DB,MS,Bridge,need,settled,sha,bound
from run_sea_front import SeaFront,POLICY,DB as FRONT_DB,batch,seal


def init(root,path,factor,front):
    global oracle,uri,bridge
    model = (SeaFront if front else LocalBasin)(root,factor,cached=False)
    from src.r02_epoch_ledger import Ledger
    oracle = Ledger(':memory:',model.initial,model)
    uri = path.resolve().as_uri()+'?mode=ro'
    bridge = Bridge(root).installed()
    bridge.__enter__()
    Finalize(None,bridge.__exit__,args=(None,None,None),exitpriority=1)


def verify_range(lo,hi):
    from src.r02_epoch_ledger import canonical
    need(0<=lo<hi and hi-lo<=32,'range size')
    # Release the read snapshot before recomputing the physics.
    with closing(sqlite3.connect(uri,uri=True,isolation_level=None,timeout=30)) as db:
        rows = db.execute('select seq,hash,body from epoch_events where seq>=? and seq<? order by seq',
                          (max(0,lo-1),hi)).fetchall()
    prev = old = None
    if lo:
        n,prev,raw = rows.pop(0)
        need(n==lo-1 and sha256(raw.encode()).hexdigest()==prev,'opening body')
        old = json.loads(raw)
    pins = []
    for i,(n,h,raw) in zip(range(lo,hi),rows,strict=True):
        need(n==i and sha256(raw.encode()).hexdigest()==h,'stored body')
        if i:
            b = json.loads(raw)
            old = oracle.next(old,b['kind'],b['request'])
        else:
            old = oracle.genesis()
        need(old['seq']==i and canonical(old)==raw,'replay mismatch')
        pins.append(h)
    return lo,hi,prev,pins


def join(pins,proof):
    lo,hi,prev,block = proof
    need(len(pins)==lo and hi-lo==len(block)>0 and
         (pins[-1] if pins else None)==prev,'range gap, overlap or divergent predecessor')
    pins.extend(block)


def rejoin(root,directory,factor,head,*,front=False,workers=2,stop=1000):
    start = monotonic()
    path = directory/(FRONT_DB if front else DB)
    meta = directory/'writer.json'
    settled(path)
    need(not os.path.lexists(meta) and type(stop) is int and 0<=head[2]<stop*MS<=10**9 and
         factor in (1,2,4) and type(factor) is int and 1<=workers<=4,'unsealed copy or limits')
    fast = (SeaFront if front else LocalBasin)(root,factor,cached=True)
    from src.r02_epoch_ledger import token
    from session_ledger import SessionLedger
    head = tuple(head)
    pins,queue = [],[]
    issued = ranges = 0
    production = 0.

    def submit(end):
        nonlocal issued,ranges
        need(issued<end,'new committed records only')
        while issued<end:
            hi = min(issued+16,end)
            queue.append(pool.submit(verify_range,issued,hi))
            issued = hi
            ranges += 1

    def collect(leave):
        while len(queue)>leave:
            join(pins,queue.pop(0).result())
            print(json.dumps(dict(unsealed_through=len(pins)-1,elapsed=monotonic()-start)),flush=True)
            need(monotonic()-start-production<2400,'replay budget')

    with Bridge(root).installed(),closing(SessionLedger(path,fast.initial,fast)) as writer, \
         ProcessPoolExecutor(max_workers=workers,mp_context=get_context('spawn'),
                             initializer=init,initargs=(root,path,factor,front)) as pool:
        db = writer.db
        submit(head[0]+1)
        collect(0)
        db.execute('BEGIN IMMEDIATE')
        try:
            finish(db,pins)
            last = json.loads(db.execute('select body from epoch_events where seq=?',(head[0],)).fetchone()[0])
            writer._check(head,last)
            need(head[2]==last['state']['tick']==(head[0]-head[1])*MS and
                 (not last['state']['pending'] if front else not head[1]),'opening synchronization')
            db.commit()
        except BaseException:
            db.rollback()
            raise
        writer._prefix = (tuple(pins),last)
        while head[2]<stop*MS:
            need(production<2400 and path.stat().st_size<4*1024**3,'writer budget')
            t = monotonic()
            left = stop-head[2]//MS
            head = (batch(writer,head,min(16,left)) if front else
                    writer.advance_many(head,min(32,left),MS))
            production += monotonic()-t
            print(json.dumps(dict(head=head,production_seconds=production)),flush=True)
            submit(head[0]+1)
            collect(workers+1)
        collect(0)
        finish(db,pins)
        last = writer._prefix[1]
        need(len(pins)==head[0]+1 and head==token(last) and head[-1]==pins[-1] and
             last['tick']==last['state']['tick']==stop*MS and
             (not last['state']['pending'] if front else not last['epoch']),'closing state')
    settled(path)
    ident = dict(controller=POLICY,windows=stop) if front else dict(model=fast.model,steps=stop)
    w = dict(ident,factor=factor,head=list(head),status='PENDING_REPLAY',
             db_bytes=path.stat().st_size,db_sha256=sha(path))
    if not front:
        w['context'] = fast.context
    with meta.open('x') as dst:
        json.dump(w,dst,sort_keys=True,indent=2)
    trust = sha(meta)
    bind = seal if front else bound
    need(bind(directory,trust)==(path,w),'changed archive')
    from parallel_replay import ro
    with closing(ro(path)) as db:
        finish(db,pins)
    need(bind(directory,trust)==(path,w),'changed after scan')
    return dict(ident,factor=factor,head=list(head),one_second=stop==1000,full_chain='PASS',
                integrity='PASS',same_model=True,mode='all_ranges',workers=workers,
                ranges=ranges,rows=len(pins),elapsed_s=monotonic()-start,
                production_seconds=production,independent_solver='NOT_RUN',formal='NOT_ADMITTED'),trust


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4))
    p.add_argument('resume_head',type=json.loads)
    p.add_argument('--front',action='store_true')
    p.add_argument('--workers',type=int,default=2)
    a = p.parse_args()
    result,trust = rejoin(Path(os.environ['M1_ROOT']).resolve(),a.directory,a.factor,a.resume_head,
                          front=a.front,workers=a.workers)
    print(json.dumps(result,sort_keys=True))
    print(trust)

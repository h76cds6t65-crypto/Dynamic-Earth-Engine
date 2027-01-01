# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Recover an interrupted copy and replay all transitions with one Node worker.

The verified prefix exists only in this process. Recompute from genesis with a
plain callback, produce new batches with the cached one and verify their rows
with the plain callback. No persistent shortcut. Rehash all prior rows under
the writer transaction, then rescan and bind the entire sealed database.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import resource
from time import monotonic

from follow_front import finish
from run_basin import LocalBasin,DB,MS,Bridge,need,settled,sha,bound
from run_sea_front import SeaFront,POLICY,DB as FRONT_DB,batch,seal


def paired(root,directory,factor,head,*,front=False,stop=1000):
    path = directory/(FRONT_DB if front else DB)
    meta = directory/'writer.json'
    settled(path)
    need(not os.path.lexists(meta) and type(stop) is int and
         0<=head[2]<stop*MS<=10**9 and type(factor) is int and factor in (1,2,4),
         'incomplete unsealed copy required')
    ctor = SeaFront if front else LocalBasin
    plain = ctor(root,factor,cached=False)
    fast = ctor(root,factor,cached=True)
    from src.r02_epoch_ledger import Ledger,canonical,token
    from session_ledger import SessionLedger
    need(canonical(plain.initial)==canonical(fast.initial),'origins differ')
    head = tuple(head)
    times = dict(replay=0.,production=0.)
    pins = []
    old = None
    def progress():
        print(json.dumps(dict(unsealed_through=len(pins)-1,times=times,
                              max_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),
              flush=True)
    with Bridge(root).installed(),closing(Ledger(':memory:',plain.initial,plain)) as oracle, \
         closing(SessionLedger(path,fast.initial,fast)) as writer:
        db = writer.db
        while True:
            start = monotonic()
            db.execute('BEGIN IMMEDIATE')
            try:
                # The writer will separately check the same prefix inside each
                # batch. Do not publish a prefix on a failed read or commit.
                cur = db.execute('select seq,hash,body from epoch_events where seq>=? order by seq',
                                 (len(pins),))
                for n,h,raw in cur:
                    need(n==len(pins) and hashlib.sha256(raw.encode()).hexdigest()==h,'source row')
                    if not n:
                        old = oracle.genesis()
                    else:
                        b = json.loads(raw)
                        old = oracle.next(old,b['kind'],b['request'])
                    need(canonical(old)==raw,'full transition mismatch')
                    pins.append(h)
                    if len(pins)%32==0:
                        progress()
                oracle._check(head,old)
                need(old['tick']==old['state']['tick']==(old['seq']-old['epoch'])*MS and
                     ((front and not old['state']['pending'] and old['epoch']==old['state']['epoch'])
                      or (not front and old['epoch']==0)),'synchronized endpoint')
                db.commit()
            except BaseException:
                db.rollback()
                raise
            times['replay'] += monotonic()-start
            progress()
            need(times['replay']<2400,'replay budget')
            if head[2]==stop*MS:
                finish(db,pins)
                break
            start = monotonic()
            writer._prefix = (tuple(pins),old)
            need(times['production']<2400 and path.stat().st_size<4*1024**3,'production budget')
            left = stop-head[2]//MS
            head = (batch(writer,head,min(16,left)) if front else
                    writer.advance_many(head,min(32,left),MS))
            times['production'] += monotonic()-start
            print(json.dumps(dict(head=head,seconds=times['production'])),flush=True)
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
    proof = dict(ident,factor=factor,head=list(head),one_second=stop==1000,
                 full_chain='PASS',integrity='PASS',same_model=True,mode='interleaved',
                 seconds=times['replay'],production_seconds=times['production'],
                 independent_solver='NOT_RUN',formal='NOT_ADMITTED')
    return proof,trust


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4))
    p.add_argument('resume_head',type=json.loads)
    p.add_argument('--front',action='store_true')
    a = p.parse_args()
    proof,trust = paired(Path(os.environ['M1_ROOT']).resolve(),a.directory,a.factor,
                         a.resume_head,front=a.front)
    print(json.dumps(proof,sort_keys=True))
    print(trust)

# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Closed uniform trial. Produce new snapshots and independently pin a plain replay."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import shutil
from time import monotonic

from free_basin import FreeBasin, LocalBasin, MODEL, LOCAL
from run_common import need, sha
from worker import Bridge

MODELS = {MODEL:FreeBasin, LOCAL:LocalBasin}
MS = 10**6
DB = 'basin.sqlite'


def settled(path):
    need(path.is_file() and not path.is_symlink() and
         not any(os.path.lexists(str(path)+suffix) for suffix in ('-wal','-shm','-journal')),
         'unsafe database or sidecars')


def bound(directory,trust):
    meta,path = directory/'writer.json',directory/DB
    need(meta.is_file() and not meta.is_symlink(),'writer')
    raw = meta.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==trust,'writer digest')
    w = json.loads(raw)
    settled(path)
    n,f = w['steps'],w['factor']
    need(w['model'] in MODELS and type(n) is int and 0<n<=1000 and
         type(f) is int and f in (1,2,4) and w['head'][:3]==[n,0,n*MS] and
         path.stat().st_size==w['db_bytes'] and sha(path)==w['db_sha256'],'sealed world')
    return path,w


def produce(root,directory,factor,through=1000,*,resume=None,cached=True,model=MODEL):
    start = monotonic()
    need(type(through) is int and 0<through<=1000,'requested duration')
    m = MODELS[model](root,factor,cached=cached)
    from src.r02_epoch_ledger import token
    from bounded import fraction
    from session_ledger import SessionLedger
    path = directory/DB
    if resume is None:
        directory.mkdir()
    else:
        settled(path)
        need(not os.path.lexists(directory/'writer.json') and
             0<=resume[0]<through and resume[1]==0 and resume[2]==resume[0]*MS,
             'resume only incomplete run')
    with Bridge(root).installed(),closing(SessionLedger(path,m.initial,m)) as ledger:
        head = token(ledger.genesis()) if resume is None else tuple(resume)
        while head[0]<through:
            need(monotonic()-start<2400 and path.stat().st_size<4*1024**3,'production budget')
            head = ledger.advance_many(head,min(32,through-head[0]),MS)
            s = ledger._prefix[1]['state']
            print(json.dumps(dict(head=head,seconds=monotonic()-start,
                                  cells=len(s['wet']),level_m=float(fraction(s['head_m'])))),flush=True)
    settled(path)
    w = dict(model=m.model,factor=factor,context=m.context,steps=through,head=head,
             db_bytes=path.stat().st_size,db_sha256=sha(path),status='PENDING_REPLAY')
    with (directory/'writer.json').open('x') as dst:
        json.dump(w,dst,sort_keys=True,indent=2)
    return sha(directory/'writer.json')


def extend(root,source,trust,directory,through):
    path,w = bound(source,trust)
    need(w['steps']<through<=1000,'extension horizon')
    directory.mkdir()
    with path.open('rb') as f,(directory/DB).open('xb') as dst:
        shutil.copyfileobj(f,dst,1024*1024)
    need(sha(directory/DB)==w['db_sha256'] and bound(source,trust)==(path,w),'copy mismatch')
    return produce(root,directory,w['factor'],through,resume=w['head'],model=w['model'])


def replay(root,directory,trust):
    start = monotonic()
    path,w = bound(directory,trust)
    m = MODELS[w['model']](root,w['factor'],cached=False)
    from src.r02_epoch_ledger import Ledger,token
    need(w['context']==m.context,'physical origin')
    # Never let the ledger initialize a missing or empty sealed archive.
    with Bridge(root).installed(),closing(Ledger(':memory:',m.initial,m)) as ledger:
        from parallel_replay import ro
        ledger.db.close()
        ledger.db = ro(path)
        need(ledger.db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and
             ledger.db.execute('PRAGMA foreign_key_check').fetchall()==[],'database integrity')
        last = ledger.verify(tuple(w['head']))
        need(last['tick']==last['state']['tick']==w['steps']*MS,'clock')
    need(bound(directory,trust)==(path,w),'changed during replay')
    return dict(model=m.model,factor=w['factor'],head=token(last),steps=w['steps'],
                one_second=w['steps']==1000,full_chain='PASS',integrity='PASS',
                same_model=True,independent_solver='NOT_RUN',formal='NOT_ADMITTED',
                seconds=monotonic()-start)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    op = p.add_mutually_exclusive_group(required=True)
    op.add_argument('--produce',type=int,choices=(1,2,4))
    op.add_argument('--extend',nargs=2,metavar=('SOURCE','WRITER_SHA256'))
    op.add_argument('--replay')
    p.add_argument('--local',action='store_true',help='use resolved columns for a new run')
    p.add_argument('--resume-head',type=json.loads)
    p.add_argument('--through-ms',type=int,default=1000)
    a = p.parse_args()
    root = Path(os.environ['M1_ROOT']).resolve()
    need(a.produce or (a.resume_head is None and not a.local),'resume only a production')
    if a.replay:
        print(json.dumps(replay(root,a.directory,a.replay),sort_keys=True))
    elif a.extend:
        print(extend(root,Path(a.extend[0]),a.extend[1],a.directory,a.through_ms))
    else:
        print(produce(root,a.directory,a.produce,a.through_ms,resume=a.resume_head,
                      model=LOCAL if a.local else MODEL))

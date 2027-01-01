# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""New or explicitly resumed Fan8 run. A writer result always needs replay."""
import argparse
from contextlib import closing
import hashlib
import json
import os
import shutil
from pathlib import Path
from time import monotonic

from front import Front, NS, POLICY
from clock_front import ClockFront, CLOCK
from resume import sha, need
from worker import Bridge

DB = 'front.sqlite'


def batch(ledger, expected, windows, *, crash=None):
    """Use I61 prefix checks and R02 event format, including remaps in the batch."""
    from src.r02_epoch_ledger import canonical,token
    need(type(windows) is int and 1<=windows<=64 and crash in (None,'before','after'),
         'window batch')
    db = ledger.db
    db.execute('BEGIN IMMEDIATE')
    try:
        if ledger._prefix is None:
            old = ledger._replay()
            pins = tuple(h for h, in db.execute('SELECT hash FROM epoch_events ORDER BY seq'))
        else:
            pins,old = ledger._prefix
            ledger._scan(pins)
        ledger._check(expected,old)
        need(not old['state']['pending'],'incomplete opening')
        appended = []
        for _ in range(windows):
            while True:
                kind,q,_,_ = ledger.model.plan(old['state'])
                old = ledger.next(old,kind,q)
                raw = canonical(old)
                h = hashlib.sha256(raw.encode()).hexdigest()
                db.execute('INSERT INTO epoch_events VALUES(?,?,?)',(old['seq'],h,raw))
                appended.append(h)
                if kind=='advance':
                    break
        head = token(old)
        need(not old['state']['pending'] and head[2]==expected[2]+windows*NS and
             head[3]==appended[-1],'closing state')
        if crash=='before':
            os._exit(81)
        db.commit()
    except BaseException:
        ledger._prefix = None
        db.rollback()
        raise
    ledger._prefix = (pins+tuple(appended),old)
    if crash=='after':
        os._exit(82)
    return head


def produce(root,directory,factor,stop=1000,resume=None,*,cached=False,dyadic=False):
    start = monotonic()
    if cached:
        from front_cache import CachedClockFront,CachedFront
        m = (CachedClockFront if dyadic else CachedFront)(root,factor)
    else:
        m = (ClockFront if dyadic else Front)(root,factor)
    from src.r02_epoch_ledger import token
    from session_ledger import SessionLedger
    path = directory/DB
    if resume is None:
        directory.mkdir()
    else:
        need(path.is_file() and not path.is_symlink() and not (directory/'writer.json').exists(),
             'resume only incomplete production')
    with Bridge(root).installed(), closing(SessionLedger(path,m.initial,m)) as ledger:
        head = token(ledger.genesis()) if resume is None else tuple(resume)
        need(type(stop) is int and 0<=head[2]<stop*NS<=10**9,'end time')
        while head[2]<stop*NS:
            head = batch(ledger,head,min(32,stop-head[2]//NS))
            print(json.dumps(dict(head=head,wall_s=monotonic()-start)),flush=True)
    result = dict(controller=m.controller,factor=factor,windows=stop,head=head,
                  db_bytes=path.stat().st_size,db_sha256=sha(path),status='PENDING_REPLAY')
    with (directory/'writer.json').open('x') as dst:
        json.dump(result,dst,sort_keys=True,indent=2)
    return result


def extend(root,base,trust,directory,stop,*,cached=False):
    """Reopen a sealed world only in a fresh directory. Recompute the entire
    saved prefix in the first batch before appending. No trust in cached rows.
    """
    path,w = bound(base,trust)
    need(type(stop) is int and w['windows']<stop<=1000,'extension horizon')
    directory.mkdir()
    with path.open('rb') as src,(directory/DB).open('xb') as dst:
        shutil.copyfileobj(src,dst,1024*1024)
    need(sha(directory/DB)==w['db_sha256'] and bound(base,trust)==(path,w),
         'snapshot changed')
    return produce(root,directory,w['factor'],stop,tuple(w['head']),cached=cached,
                   dyadic=w['controller']==CLOCK)


def bound(directory,trust):
    meta = directory/'writer.json'
    path = directory/DB
    need(meta.is_file() and not meta.is_symlink() and
         not any(os.path.lexists(str(path)+s) for s in ('-wal','-shm','-journal')),
         'unsealed sidecar or missing metadata')
    raw = meta.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==trust,'writer digest')
    w = json.loads(raw)
    need(w['controller'] in (POLICY,CLOCK) and type(w['windows']) is int and 0<w['windows']<=1000
         and w['head'][2]==w['windows']*NS and w['head'][0]==w['head'][1]+w['windows']
         and path.is_file() and not path.is_symlink()
         and path.stat().st_size==w['db_bytes'] and sha(path)==w['db_sha256'],'wrong world')
    return path,w


def verify(root,directory,trust):
    path,w = bound(directory,trust)
    m = (ClockFront if w['controller']==CLOCK else Front)(root,w['factor'])
    from src.r02_epoch_ledger import Ledger
    with Bridge(root).installed(), closing(Ledger(path,m.initial,m)) as ledger:
        b = ledger.verify(tuple(w['head']))
        s = b['state']
        need(not s['pending'] and s['tick']==b['tick'] and s['epoch']==b['epoch'] and
             ledger.db.execute('pragma integrity_check').fetchall()==[('ok',)] and
             ledger.db.execute('pragma foreign_key_check').fetchall()==[],'incomplete world')
    need(bound(directory,trust)==(path,w),'verification mutation')
    return dict(controller=m.controller,factor=w['factor'],windows=w['windows'],head=w['head'],
                full_saved_chain='PASS',one_second=w['windows']==1000,formal='NOT_ADMITTED')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--produce',type=int,choices=(1,2,4))
    mode.add_argument('--extend-from',nargs=2,metavar=('SOURCE','WRITER_SHA256'))
    mode.add_argument('--verify',metavar='WRITER_SHA256')
    p.add_argument('--resume',type=json.loads,help='externally retained JSON head from this same run')
    p.add_argument('--cached',action='store_true')
    p.add_argument('--dyadic',action='store_true',help='distinct controller from native origin')
    p.add_argument('--through-ms',type=int,default=1000)
    a = p.parse_args()
    root = Path(os.environ['M1_ROOT']).resolve()
    if a.verify is not None:
        need(a.resume is None and not a.cached and not a.dyadic and a.through_ms==1000,
             'replay uses the sealed controller, without caches')
        print(json.dumps(verify(root,a.directory,a.verify),sort_keys=True))
    elif a.extend_from:
        need(a.resume is None and not a.dyadic,'extension inherits controller and head')
        source,trust = a.extend_from
        extend(root,Path(source),trust,a.directory,a.through_ms,cached=a.cached)
    else:
        produce(root,a.directory,a.produce,a.through_ms,resume=a.resume,cached=a.cached,dyadic=a.dyadic)

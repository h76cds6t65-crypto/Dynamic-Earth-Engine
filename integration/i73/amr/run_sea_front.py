# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Offline, distinct ledger for the moving water / moving mesh experiment."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
from time import monotonic

from parallel_replay import ro
from run_basin import settled
from run_front import batch,DB,need,sha,Bridge
from sea_front import SeaFront,POLICY,NS


def seal(directory,trust):
    path,meta = directory/DB,directory/'writer.json'
    settled(path)
    need(meta.is_file() and not meta.is_symlink(),'writer file')
    raw = meta.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==trust,'writer pin')
    w = json.loads(raw)
    need(w['controller']==POLICY and type(w['windows']) is int and 0<w['windows']<=1000
         and w['head'][0]==w['windows']+w['head'][1] and w['head'][2]==NS*w['windows']
         and path.stat().st_size==w['db_bytes'] and sha(path)==w['db_sha256'],'front archive')
    return path,w


def produce(root,directory,factor,stop=1000,resume=None):
    start = monotonic()
    m = SeaFront(root,factor,cached=True)
    from src.r02_epoch_ledger import token
    from session_ledger import SessionLedger
    from bounded import fraction
    path = directory/DB
    if resume is None:
        directory.mkdir()
    else:
        settled(path)
        need(not os.path.lexists(directory/'writer.json'),'sealed source')
    with Bridge(root).installed(),closing(SessionLedger(path,m.initial,m)) as ledger:
        head = token(ledger.genesis()) if resume is None else tuple(resume)
        need(0<=head[2]<stop*NS<=10**9,'end time')
        while head[2]<stop*NS:
            need(monotonic()-start<2400 and path.stat().st_size<4*1024**3,'budget')
            head = batch(ledger,head,min(16,stop-head[2]//NS))
            s = ledger._prefix[1]['state']
            print(json.dumps(dict(head=head,seconds=monotonic()-start,marine=len(s['wet']),
                                  level_m=float(fraction(s['head_m'])),
                                  cells=len(s['physical']['stocks']))),flush=True)
    settled(path)
    w = dict(controller=POLICY,factor=factor,windows=stop,head=head,status='PENDING_REPLAY',
             db_bytes=path.stat().st_size,db_sha256=sha(path))
    with (directory/'writer.json').open('x') as dst:
        json.dump(w,dst,sort_keys=True,indent=2)
    return sha(directory/'writer.json')


def verify(root,directory,trust):
    start = monotonic()
    path,w = seal(directory,trust)
    m = SeaFront(root,w['factor'],cached=False)
    from src.r02_epoch_ledger import Ledger,token
    with Bridge(root).installed(),closing(Ledger(':memory:',m.initial,m)) as ledger:
        ledger.db.close()
        ledger.db = ro(path)
        b = ledger.verify(tuple(w['head']))
        s = b['state']
        need(not s['pending'] and s['epoch']==b['epoch'] and s['tick']==b['tick'] and
             ledger.db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and
             not ledger.db.execute('PRAGMA foreign_key_check').fetchall(),'incomplete front')
    need(seal(directory,trust)==(path,w),'changed during replay')
    return dict(controller=POLICY,factor=w['factor'],head=token(b),windows=w['windows'],
                one_second=b['tick']==10**9,full_chain='PASS',integrity='PASS',same_model=True,
                formal='NOT_ADMITTED',independent_solver='NOT_RUN',seconds=monotonic()-start)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--produce',type=int,choices=(1,2,4))
    mode.add_argument('--replay')
    p.add_argument('--through-ms',type=int,default=1000)
    p.add_argument('--resume-head',type=json.loads)
    a = p.parse_args()
    root = Path(os.environ['M1_ROOT']).resolve()
    if a.produce:
        print(produce(root,a.directory,a.produce,a.through_ms,a.resume_head))
    else:
        need(a.resume_head is None and a.through_ms==1000,'whole sealed world only')
        print(json.dumps(verify(root,a.directory,a.replay),sort_keys=True))

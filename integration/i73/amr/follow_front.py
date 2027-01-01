# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Full serial R02 recomputation overlapping production, with a final byte scan.
Never trust a live database snapshot or issue a transferable partial seal.
"""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
from time import monotonic, sleep
from front import Front, NS
from clock_front import ClockFront
from run_front import DB, bound
from resume import need
from worker import Bridge


def fetch(db, start):
    # Release short read snapshots before evaluating physics. A live file
    # must never be opened with SQLite immutable=1.
    try:
        return db.execute('SELECT seq,hash,body FROM epoch_events WHERE seq>=? '
                          'ORDER BY seq LIMIT 32',(start,)).fetchall()
    except sqlite3.OperationalError as e:
        if e.sqlite_errorcode!=sqlite3.SQLITE_BUSY:
            raise
        return None


def finish(db, pins):
    need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and
         not db.execute('pragma foreign_key_check').fetchall(),'SQLite integrity')
    cur = db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq')
    for i,((seq,h,raw),want) in enumerate(zip(cur,pins,strict=True)):
        need(i==seq and h==want==hashlib.sha256(raw.encode()).hexdigest(),
             'changed after replay')


def follow(root,directory,factor,trust_file,*,idle=480,dyadic=False):
    m = (ClockFront if dyadic else Front)(root,factor)
    from src.r02_epoch_ledger import Ledger, canonical, token
    path = directory/DB
    pins = []
    last = monotonic()
    final = trusted = None
    uri = path.resolve().as_uri()+'?mode=ro'
    with closing(sqlite3.connect(uri,uri=True,timeout=1,isolation_level=None)) as db, \
         Bridge(root).installed(),closing(Ledger(':memory:',m.initial,m)) as ledger:
        while True:
            need(monotonic()-last<=idle,'no new committed rows or missing seal')
            data = fetch(db,len(pins))
            if data:
                for seq,h,raw in data:
                    need(seq==len(pins) and hashlib.sha256(raw.encode()).hexdigest()==h,
                         'sequence or digest')
                    if not seq:
                        final = ledger.genesis()
                    else:
                        b = json.loads(raw)
                        final = ledger.next(final,b['kind'],b['request'])
                    need(canonical(final)==raw,'full transition mismatch')
                    pins.append(h)
                last = monotonic()
                print(json.dumps(dict(unsealed_through=seq,tick=final['tick'])),
                      file=sys.stderr,flush=True)
            elif data is not None and trusted is not None:
                break
            elif trust_file.is_file() and trust_file.stat().st_size:
                trust = trust_file.read_text().strip()
                if len(trust)==64:
                    _,trusted = bound(directory,trust)
                    need(trusted['factor']==factor and trusted['controller']==m.controller,'factor or driver')
                sleep(.1)
            else:
                sleep(.25)
        need(final is not None and not final['state']['pending'] and
             list(token(final))==trusted['head'] and
             final['tick']==final['state']['tick']==trusted['windows']*NS and
             final['epoch']==final['state']['epoch'],'terminal token')
        finish(db,pins)
    need(trust_file.read_text().strip()==trust and bound(directory,trust)==(path,trusted),
         'final digest changed')
    return dict(controller=m.controller,factor=factor,windows=trusted['windows'],head=trusted['head'],
                full_saved_chain='PASS',one_second=trusted['windows']==1000,formal='NOT_ADMITTED')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4))
    p.add_argument('trust_file',type=Path)
    p.add_argument('--dyadic',action='store_true')
    a = p.parse_args()
    print(json.dumps(follow(Path(os.environ['M1_ROOT']).resolve(),a.directory,
                            a.factor,a.trust_file,dyadic=a.dyadic),sort_keys=True))

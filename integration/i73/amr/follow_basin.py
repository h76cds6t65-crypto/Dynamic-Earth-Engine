# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Overlap unsealed serial basin replay with a single producer. Never skip physics."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import sys
from time import monotonic,sleep

from follow_front import fetch,finish
from free_basin import LocalBasin
from run_basin import DB,MS,bound,need,Bridge


def follow(root,directory,factor,seal,*,idle=2400,front=False):
    start = monotonic()
    if front:
        from run_sea_front import SeaFront,POLICY,seal as bind,DB as name
        m = SeaFront(root,factor,cached=False)
        counter = 'windows'
    else:
        m = LocalBasin(root,factor,cached=False)
        bind,name,counter = bound,DB,'steps'
    from src.r02_epoch_ledger import Ledger,canonical,token
    uri = (directory/name).resolve().as_uri()+'?mode=ro'
    rows = []
    last = monotonic()
    final = trusted = None
    with closing(sqlite3.connect(uri,uri=True,timeout=1,isolation_level=None)) as db, \
         Bridge(root).installed(),closing(Ledger(':memory:',m.initial,m)) as ledger:
        while True:
            need(monotonic()-last<idle,'no committed rows or missing writer seal')
            part = fetch(db,len(rows))
            if part:
                for n,h,raw in part:
                    need(n==len(rows) and sha256(raw.encode()).hexdigest()==h,'row identity')
                    if not n:
                        final = ledger.genesis()
                    else:
                        event = json.loads(raw)
                        final = ledger.next(final,event['kind'],event['request'])
                    need(canonical(final)==raw and final['tick']==(n-final['epoch'])*MS,'full event mismatch')
                    rows.append(h)
                print('unsealed',len(rows)-1,file=sys.stderr,flush=True)
                last = monotonic()
            elif part is not None and trusted is not None:
                break
            elif seal.is_file() and seal.stat().st_size:
                trust = seal.read_text().strip()
                need(len(trust)==64,'writer pin')
                _,trusted = bind(directory,trust)
                need(trusted['factor']==factor,'resolution')
                if front:
                    need(trusted['controller']==POLICY,'controller')
                else:
                    need(trusted['model']==m.model and trusted['context']==m.context,'writer model')
            else:
                sleep(.25)
        if front:
            need(final and not final['state']['pending'] and
                 final['epoch']==final['state']['epoch'],'front synchronization')
        need(final and list(token(final))==trusted['head'] and
             final['tick']==final['state']['tick']==trusted[counter]*MS,'closing event')
        finish(db,rows)
    need(seal.read_text().strip()==trust and bind(directory,trust)==(directory/name,trusted),
         'sealed world changed')
    identity = dict(controller=POLICY) if front else dict(model=m.model)
    return dict(identity,factor=factor,head=token(final),**{counter:trusted[counter]},
                one_second=trusted[counter]==1000,full_chain='PASS',integrity='PASS',
                same_model=True,independent_solver='NOT_RUN',formal='NOT_ADMITTED',
                mode='follow',seconds_including_wait=monotonic()-start)


if __name__=='__main__':
    need(sys.argv[4:] in ([],['--front']),'unknown replay option')
    print(json.dumps(follow(Path(os.environ['M1_ROOT']).resolve(),Path(sys.argv[1]),
                            int(sys.argv[2]),Path(sys.argv[3]),front=len(sys.argv)==5),sort_keys=True))

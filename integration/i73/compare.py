"""Unmerged Fraction reference. First 128 independent; later points are local."""
import json
import os
from pathlib import Path
from contextlib import closing
import sqlite3
import sys
import time

from adaptive_coast import choose
from compact import Compact, projection
from resume import environment, need
from spatial_carbon import fresh


def read(path, seq):
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=300)) as db:
        row = db.execute('SELECT hash,body FROM epoch_events WHERE seq=?',(seq,)).fetchone()
    need(row is not None, 'uncommitted event')
    from src.r02_epoch_ledger import pin
    b = json.loads(row[1])
    need(b['seq']==seq and pin(b)==row[0], 'event pin')
    return b,row[0]


def reference(root,folder,f,local):
    environment()
    m = Compact(root,f)
    _,ref,head = fresh(root,f)
    from src.r02_epoch_ledger import canonical, pin
    need(head==m.origin, 'origin drift')
    path = folder/f'f{f}.sqlite'
    times = []
    checks = (460,900,1000) if local else range(1,129)
    if not local:
        init,prev = read(path,0)
        state = ref.initial
        need(canonical(projection(ref,state))==canonical(m.inner(init['state'])), 'genesis')
    for seq in checks:
        if local:
            opening,prev = read(path,seq-1)
            state = m.inner(opening['state'])
        b,h = read(path,seq)
        t = time.perf_counter()
        dt,trials = choose(ref,state,10**9)
        nxt,r = ref(state,'advance',dict(opening=pin(state),dt_ns=dt))
        elapsed = time.perf_counter()-t
        need(dt==b['request']['dt_ns'] and b['prior']==prev and r['cfl']==trials[-1][1]<=.4
             and canonical(r)==canonical(b['receipt']), 'reference receipt')
        need(canonical(projection(ref,nxt))==canonical(m.inner(b['state'])),
             'nonzero ordered-profile or physical error')
        state,prev = nxt,h
        times.append([seq,h,elapsed])
    return dict(factor=f,scope='local' if local else 'independent_unmerged_from_genesis',
                events=len(times),checked=times,receipt_exact=True,projected_physics_exact=True,
                max_absolute_error=0,max_relative_error=0)


if __name__=='__main__':
    f = int(sys.argv[1])
    print(json.dumps(reference(Path(os.environ['M1_ROOT']).resolve(),Path(sys.argv[2]),
                               f,sys.argv[3]=='local')))

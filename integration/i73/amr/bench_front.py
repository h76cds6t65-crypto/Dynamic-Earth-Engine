# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Measure the last f1 front advance, two passes per child, five children per mode.
Compare each complete R02 row with the production row. OS page cache is uncontrolled.
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter
from contextlib import closing
from tempfile import TemporaryDirectory

from bench import io,summarize
from cases import fixture,insert
from front import Front,POLICY
from front_cache import CachedFront
from run_front import DB,bound
from parallel_replay import ro
from run_common import sha,need
from worker import Bridge


def pair(base, mode):
    root = Path(os.environ['M1_ROOT']).resolve()
    m = (CachedFront if mode=='cached' else Front)(root,1)
    from src.r02_epoch_ledger import Ledger,canonical,pin
    with closing(ro(base/DB)) as db:
        rows = db.execute('select seq,hash,body from epoch_events order by seq desc limit 2').fetchall()[::-1]
    a,b = map(lambda row:json.loads(row[2]),rows)
    need(b['kind']=='advance' and b['tick']==10**9 and
         a['seq']+1==b['seq'] and pin(a)==b['prior']==rows[0][1] and pin(b)==rows[1][1],
         'adjacency')
    samples = []
    with TemporaryDirectory() as tmp, Bridge(root).installed(), closing(Ledger(':memory:',m.initial,m)) as ledger:
        for run in ('cold','warm'):
            with closing(fixture(Path(tmp)/(run+'.sqlite'))) as db:
                before = io()
                start = perf_counter()
                prev = ledger.next(a,b['kind'],b['request'])
                raw = canonical(prev)
                insert(db,(prev['seq'],hashlib.sha256(raw.encode()).hexdigest(),raw))
                elapsed = perf_counter()-start
                after = io()
                need(db.execute('select * from epoch_events order by seq').fetchall()==rows[1:]
                     and canonical(a)==rows[0][2], 'nonidentical event or opening')
                samples.append(dict(run=run,s=elapsed,rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                                    io={k:after[k]-before[k] for k in before}))
    return dict(mode=mode,factor=1,seq=b['seq'],through=b['seq'],body_bytes=sum(len(r[2].encode()) for r in rows[1:]),
                canonical_rows_exact=True,samples=samples)


def run(base, trusted):
    _,w = bound(base,trusted)
    need(w['controller']==POLICY and w['windows']==1000 and w['factor']==1,'f1 full only')
    records = []
    for i in range(5):
        modes = ['plain','cached']
        for mode in modes[::(-1 if i%2 else 1)]:
            data = json.loads(subprocess.check_output([sys.executable,__file__,str(base),'--pair',mode]))
            records.append(dict(data,replicate=i+1))
    need(bound(base,trusted)[1]==w,'input changed')
    return dict(scope='f1 last R02 advance with serialization, hash and FULL SQLite insert, cold and warm after model setup, Python RSS and IO',
                summary=summarize(records),raw=records)


if __name__=='__main__':
    base = Path(sys.argv[1]).resolve()
    result = pair(base,sys.argv[3]) if len(sys.argv)==4 and sys.argv[2]=='--pair' else run(base,sys.argv[2])
    print(json.dumps(result,sort_keys=True,indent=2))

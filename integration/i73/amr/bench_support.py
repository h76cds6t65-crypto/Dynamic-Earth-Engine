"""Time R02 events 35 and 36 together, with/without reusing spatial support.

Five fresh child processes per mode, each doing a cold then a warm pair.
Process cold, not disk cold. RSS and I/O are the Python process only.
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
from coastal_amr import CoastalAMR
from cycle import DB,DRIVER
from parallel_replay import ro
from run_common import sha,need
from worker import Bridge


def pair(base, mode):
    root = Path(os.environ['M1_ROOT']).resolve()
    m = CoastalAMR(root,1)
    from src.r02_epoch_ledger import Ledger,canonical,pin
    if mode=='rebuild':
        m.grid = m._grid
    with closing(ro(base/DB)) as db:
        rows = db.execute('select seq,hash,body from epoch_events where seq between 34 and 36 order by seq').fetchall()
    need([x[0] for x in rows]==[34,35,36], 'fixture')
    a,b,c = map(lambda row:json.loads(row[2]),rows)
    need([b['kind'],c['kind']]==['remap','advance'] and
         pin(a)==b['prior']==rows[0][1] and pin(b)==c['prior']==rows[1][1], 'adjacency')
    samples = []
    with TemporaryDirectory() as tmp, Bridge(root).installed(), closing(Ledger(':memory:',m.initial,m)) as ledger:
        for run in ('cold','warm'):
            with closing(fixture(Path(tmp)/(run+'.sqlite'))) as db:
                before = io()
                start = perf_counter()
                prev = a
                for event in (b,c):
                    prev = ledger.next(prev,event['kind'],event['request'])
                    raw = canonical(prev)
                    insert(db,(prev['seq'],hashlib.sha256(raw.encode()).hexdigest(),raw))
                elapsed = perf_counter()-start
                after = io()
                need(db.execute('select * from epoch_events order by seq').fetchall()==rows[1:]
                     and canonical(a)==rows[0][2], 'nonidentical event or opening')
                samples.append(dict(run=run,s=elapsed,rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                                    io={k:after[k]-before[k] for k in before}))
    return dict(mode=mode,factor=1,seq=35,through=36,body_bytes=sum(len(r[2].encode()) for r in rows[1:]),
                canonical_rows_exact=True,samples=samples)


def run(base, trusted):
    meta = base/'writer.json'
    need(sha(meta)==trusted,'writer')
    w = json.loads(meta.read_bytes())
    need(w['driver']==DRIVER and sha(base/DB)==w['db_sha256'],'DB')
    records = []
    for i in range(5):
        modes = ['rebuild','cached']
        for mode in modes[::(-1 if i%2 else 1)]:
            data = json.loads(subprocess.check_output([sys.executable,__file__,str(base),'--pair',mode]))
            records.append(dict(data,replicate=i+1))
    need(sha(meta)==trusted and sha(base/DB)==w['db_sha256'],'input changed')
    return dict(scope='f1 R02 events 35-36 incl. two FULL SQLite inserts, process cold then warm, Python RSS and IO',
                summary=summarize(records),raw=records)


if __name__=='__main__':
    base = Path(sys.argv[1]).resolve()
    result = pair(base,sys.argv[3]) if len(sys.argv)==4 and sys.argv[2]=='--pair' else run(base,sys.argv[2])
    print(json.dumps(result,sort_keys=True,indent=2))

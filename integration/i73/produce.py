"""One command per factor, fresh candidate only. v1 storage. Never import I65 history."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
from time import monotonic

from adaptive_coast import choose, ledger_class
from compact import Compact, MODEL
from exact_writer import accelerated
from fast_step import event_cache, encode
from growth_probe import settled
from resume import environment, need, sha
from worker import Bridge

TARGET = 10**9


def publish(path,record):
    tmp = path.with_suffix('.tmp')
    with tmp.open('w') as w:
        json.dump(record,w,sort_keys=True,indent=2)
        w.write('\n')
        w.flush()
        os.fsync(w.fileno())
    os.replace(tmp,path)


def batch(l,opening,limit):
    from src.r02_epoch_ledger import canonical, token
    need(type(limit) is int and 0<limit<=64, 'batch limit')
    l.db.execute('BEGIN IMMEDIATE')
    try:
        if l._prefix is None:
            old = l._replay()
            pins = tuple(h for h, in l.db.execute('SELECT hash FROM epoch_events ORDER BY seq'))
        else:
            pins,old = l._prefix
            l._scan(pins)
        l._check(opening,old)
        m = l.model
        prev = pins[-1]
        additional = []
        for _ in range(limit):
            if old['tick']==TARGET:
                break
            inner = m.inner(old['state'])
            with event_cache(m.core,inner,canonical(inner)):
                dt,trials = choose(m.core,inner,TARGET)
                seq,h,raw = encode(old,prev,m,dt,trials,canonical(old['state']))
            need(seq==len(pins)+len(additional), 'append order')
            l.db.execute('INSERT INTO epoch_events VALUES(?,?,?)',(seq,h,raw))
            old = json.loads(raw)
            prev = h
            additional.append(h)
        result = token(old)
        need(result[3]==prev, 'canonical closing pin')
        l.db.commit()
    except BaseException:
        l._prefix = None
        l.db.rollback()
        raise
    l._prefix = (pins+tuple(additional),old)
    return result


def run(root,f,folder):
    environment()
    m = Compact(root,f)
    from src.r02_epoch_ledger import token
    db = folder/f'f{f}.sqlite'
    log = folder/f'writer{f}.json'
    need(not log.exists() and not any(os.path.lexists(str(db)+p)
                                     for p in ('','-journal','-wal','-shm')), 'fresh output required')
    with db.open('xb'):
        pass
    l = ledger_class()(db,m.initial,m)
    evolve(root,f,folder,l,token(l.genesis()))


def evolve(root,f,folder,l,h,checkpoint=None,*,max_batches=None):
    """Same transaction path for a fresh genesis or an authenticated closed prefix."""
    db = folder/f'f{f}.sqlite'
    log = folder/f'writer{f}.json'
    m = l.model
    start = monotonic()
    steps = []
    record = dict(model=MODEL, origin=m.origin, context=m.context, factor=f, cells=len(m.keys),
                  initial_water_m3=str(m.water0), initial_solid_kg=str(m.solid0),
                  initial_carbon_ng=m.carbon0, batches=steps, target_ns=TARGET)
    if checkpoint is not None:
        record.update(verified_prefix=list(h),checkpoint_sha256=checkpoint)
    try:
        with Bridge(root).installed() as node, accelerated(m.core):
            while h[2]<TARGET:
                if ((max_batches is not None and len(steps)>=max_batches)
                        or (folder/'STOP').exists() or monotonic()-start>2100
                        or shutil.disk_usage(folder).free < 512*1024**2
                        or sum(p.stat().st_size for p in folder.glob('f*.sqlite'))>3.5*1024**3):
                    break
                then = monotonic()
                h = batch(l,h,32)
                row = dict(head=h,seconds=monotonic()-then,bytes=db.stat().st_size)
                steps.append(row)
                record.update(head=h,status='COMMITTED_PENDING_REPLAY',node_calls=node.seq)
                publish(log,record)
                print(json.dumps(row),flush=True)
    finally:
        l.close()
    settled(db)
    record.update(head=h,db_bytes=db.stat().st_size,db_sha256=sha(db),
                  status='WRITTEN_PENDING_REPLAY' if h[2]==TARGET else 'STOPPED_AT_BATCH',
                  elapsed_s=monotonic()-start)
    publish(log,record)
    need(h[2]==TARGET, 'partial history')


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('factor',type=int,choices=(1,2,4))
    cli.add_argument('folder',type=Path)
    a = cli.parse_args()
    run(Path(os.environ['M1_ROOT']).resolve(),a.factor,a.folder.resolve())

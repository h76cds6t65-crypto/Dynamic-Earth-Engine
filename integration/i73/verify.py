"""Unaccelerated reference replay on every event using I69 and I72 checks.

Inject only the new model factory in a private function namespace. The I69
worker code, node invocations, CFL, original I58 audit, I72 row bindings,
and v1 SQLite coverage rules are unchanged. Never modify historical modules.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from contextlib import closing
import json
import os
from pathlib import Path
from time import monotonic, sleep
from types import FunctionType

import audit_ranges
from parallel_replay import worker, aggregate, ro
from compact import Compact, MODEL
from resume import environment, need, sha
from growth_probe import settled
from produce import publish, TARGET


def one(root, folder, output, f, lo, hi):
    environment()
    def factory(args):
        need(args.factor==f,'factor')
        return Compact(root,f)
    basic = FunctionType(worker.__code__,dict(worker.__globals__,model_for=factory))
    snapshot = audit_ranges.check_range
    check = FunctionType(snapshot.__code__,dict(snapshot.__globals__,worker=basic))
    return check(root,f,folder/f'f{f}.sqlite',lo,hi,output)


def bind(root,folder,out,f,writer):
    path = folder/f'f{f}.sqlite'
    settled(path)
    head = writer['head']
    need(writer['model']==MODEL and writer['factor']==f and head[2]==TARGET
         and writer['status']=='WRITTEN_PENDING_REPLAY'
         and writer['db_sha256']==sha(path) and writer['db_bytes']==path.stat().st_size,'writer pin')
    m = Compact(root,f)
    need(m.context==writer['context'] and list(m.origin)==writer['origin'], 'context and origin')
    parts = [json.loads(p.read_text()) for p in sorted(out.glob(f'f{f}_*.json'))]
    with closing(ro(path)) as db:
        need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)] and
             not db.execute('PRAGMA foreign_key_check').fetchall(),'integrity')
        need(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()==[('epoch_events',)],
             'schema')
        rows = iter(db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'))
        audit_ranges.check_bindings(parts,rows,f,head)
    r = aggregate(parts,head)
    settled(path)
    need(sha(path)==writer['db_sha256'],'settled DB changed')
    r.update(factor=f,db_sha256=writer['db_sha256'], db_bytes=path.stat().st_size,
             model=MODEL, context=m.context, origin=m.origin, ranges=len(parts),
             worker_seconds=sum(x['seconds'] for x in parts),
             scope='I69 original replay worker with compact model factory. Same host, all events.')
    publish(out/f'result{f}.json',r)
    return r


def verify(root,folder,out,workers,watch,timeout=2100):
    environment()
    need(1<=workers<=8, 'worker count')
    start = monotonic()
    out.mkdir(exist_ok=False)
    cursor = {1:0,2:0,4:0}
    jobs = {}
    completed = set()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        while len(completed)<3:
            need(monotonic()-start<timeout,'verification time limit')
            for f in (4,2,1):
                if f in completed:
                    continue
                meta = folder/f'writer{f}.json'
                if not meta.exists():
                    need(watch,'writer metadata missing')
                    continue
                record = json.loads(meta.read_text())
                count = record['head'][0]
                done = record['status']=='WRITTEN_PENDING_REPLAY'
                need(record['status']!='STOPPED_AT_BATCH' and (watch or done), 'partial writer')
                if cursor[f]<count and len(jobs)<2*workers:
                    lo = cursor[f]+1
                    hi = min(count,lo+15)
                    jobs[pool.submit(one,root,folder,out,f,lo,hi)] = f
                    cursor[f] = hi
                elif done and cursor[f]==count and f not in jobs.values():
                    r = bind(root,folder,out,f,record)
                    completed.add(f)
                    print(json.dumps([f,'PASS',r['receipt_audits'],r['max_cfl']]),flush=True)
            if jobs:
                finished,_ = wait(jobs,timeout=.25,return_when=FIRST_COMPLETED)
                for task in finished:
                    print(json.dumps(task.result()),flush=True)
                    del jobs[task]
            elif len(completed)<3:
                sleep(1)
    print(json.dumps(dict(total_s=monotonic()-start,workers=workers)),flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--workers',type=int,default=4)
    cli.add_argument('--watch',action='store_true')
    a = cli.parse_args()
    verify(Path(os.environ['M1_ROOT']).resolve(),a.folder.resolve(),
           a.output.resolve(),a.workers,a.watch)

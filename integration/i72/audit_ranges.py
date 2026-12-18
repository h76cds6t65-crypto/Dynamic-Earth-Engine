"""Replay the original I65 model over committed I72 rows while writers keep running.
Logs are scheduling hints only. Final acceptance binds all audited rows to the settled DB.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import time

from parallel_replay import worker, aggregate, ro
from resume import environment, PINS, parent_pin, clean, need, sha

QUERY = 'SELECT seq,hash,body FROM epoch_events WHERE seq BETWEEN ? AND ? ORDER BY seq'


def copy_rows(source, dst, lo, hi):
    """Include the preceding row, in one SQLite read snapshot. Never use immutable on a writer."""
    with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro', uri=True, timeout=900)) as db:
        rows = db.execute(QUERY, (lo-1, hi)).fetchall()
    need(len(rows) == hi-lo+2 and rows[0][0] == lo-1 and rows[-1][0] == hi, 'uncommitted range')
    with closing(sqlite3.connect(dst)) as db:
        db.execute('CREATE TABLE epoch_events(seq INTEGER PRIMARY KEY, hash TEXT NOT NULL, body TEXT NOT NULL)')
        db.executemany('INSERT INTO epoch_events VALUES(?,?,?)', rows)
        db.commit()
    return [row[1] for row in rows]


def check_range(root, f, source, lo, hi, out):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'slice.sqlite'
        hashes = copy_rows(source, path, lo, hi)
        # Unchanged worker checks every raw canonical byte, command, state, clock and receipt.
        part = worker(root, f, path, lo, hi, sha(path))
        need(hashes[0] == part['opening'] and hashes[-1] == part['closing'], 'snapshot endpoints')
        part.update(factor=f, hashes=hashes)
    name = out/f'f{f}_{lo:06d}.json'
    with name.open('x') as w:
        json.dump(part, w, sort_keys=True, indent=2)
        w.write('\n')
    return f, lo, hi, part['seconds']


def check_bindings(parts, rows, f, head):
    """Compare the replayed events directly against the settled history including both endpoints."""
    need(parts and head[0] > 0 and head[1] == 0, 'empty/foreign history')
    previous = None
    n = 0
    for part in parts:
        hashes = part['hashes']
        need(part['factor'] == f and part['lo'] == n+1 and part['hi'] >= part['lo']
             and len(hashes) == part['hi']-part['lo']+2 and hashes[0] == part['opening']
             and hashes[-1] == part['closing'], 'part identity')
        if previous is not None:
            need(hashes[0] == previous, 'range boundary')
        first = part['lo'] if previous is not None else 0
        for n, h in enumerate(hashes[int(previous is not None):], start=first):
            row = next(rows, None)
            need(row is not None and row[:2] == (n, h)
                 and hashlib.sha256(row[2].encode()).hexdigest() == h, 'settled history differs')
            previous = h
    need(next(rows, None) is None and n == head[0] and previous == head[-1], 'unverified rows')


def finish(root, f, world, out):
    p = world/f'f{f}.sqlite'
    record = json.loads(p.with_suffix('.json').read_text())
    head = record['head']
    need(record['factor'] == f and record['parent_sha256'] == PINS[f][0]
         and tuple(record['parent_head']) == parent_pin(root/'I70'/p.name, f)
         and clean(p) and record['db_bytes'] == p.stat().st_size
         and record['db_sha256'] == sha(p), 'settled DB pin')
    parts = [json.loads(path.read_text()) for path in sorted(out.glob(f'f{f}_*.json'))]
    with closing(ro(p)) as db:
        need(db.execute('pragma integrity_check').fetchall() == [('ok',)]
             and not db.execute('pragma foreign_key_check').fetchall(), 'integrity')
        rows = iter(db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'))
        check_bindings(parts, rows, f, head)
    result = aggregate(parts, head)
    need(sha(p) == record['db_sha256'] and clean(p) and head[2] == 10**9, 'final state')
    result.update(factor=f, db_sha256=record['db_sha256'], db_bytes=record['db_bytes'],
                  ranges=len(parts), worker_seconds=sum(x['seconds'] for x in parts),
                  scope='I69 original-model parallel replay from genesis and receipt audit, same host')
    with (out/f'result{f}.json').open('x') as w:
        json.dump(result, w, indent=2, sort_keys=True)
        w.write('\n')
    return result


def watch(root, world, logs, out, workers):
    environment()
    need(1 <= workers <= 8, 'worker count')
    out.mkdir(exist_ok=False)
    frontier, pending, written = {}, set(), {}
    for f in (2, 4):
        parent_pin(root/'I70'/f'f{f}.sqlite', f)
        frontier[f] = 0
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        while True:
            for f in (4, 2):
                p = world/f'f{f}.sqlite'
                count = PINS[f][2]
                if (logs/f'write{f}.exit').exists() and p.with_suffix('.json').exists():
                    need((logs/f'write{f}.exit').read_text().strip() == '0','writer failure')
                    written[f] = json.loads(p.with_suffix('.json').read_text())['head'][0]
                    count = written[f]
                elif (logs/f'write{f}.exit').exists():
                    raise ValueError('writer exited without a settled record')
                elif (logs/f'write{f}.log').exists():
                    for line in (logs/f'write{f}.log').read_text().splitlines(keepends=True):
                        if line.endswith('\n') and line.startswith('{"head":'):
                            count = json.loads(line)['head'][0]
                # Keep each process independent of the writer. Never replay uncommitted rows.
                if frontier[f] < count and len(pending) < 2*workers:
                    lo = frontier[f]+1
                    prefix = PINS[f][2]
                    size = 8 if f==4 and lo>prefix else 16
                    hi = min(count, lo+size-1, prefix if lo <= prefix else count)
                    src = root/'I70'/p.name if hi <= prefix else p
                    pending.add(pool.submit(check_range, root, f, src, lo, hi, out))
                    frontier[f] = hi
            if pending:
                done, pending = wait(pending, timeout=0.25, return_when=FIRST_COMPLETED)
                for job in done:
                    print(json.dumps(job.result()), flush=True)
            elif frontier == written:
                break
            else:
                time.sleep(2)
    for f in (2, 4):
        print(json.dumps(finish(root, f, world, out)), flush=True)
    print(json.dumps(dict(elapsed=time.monotonic()-start)), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('root','world','logs','out'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--workers', type=int, default=5)
    a = parser.parse_args()
    watch(a.root.resolve(), a.world.resolve(), a.logs.resolve(), a.out.resolve(), a.workers)

"""I72. Resume only the two I70 databases qualified by the recorded Dots replay.
I70 prefix validation and I65 adaptive ledger with I67 write aggregation.
The writer emits unqualified output. Audit every batch separately before use.
"""
import json, os, platform, sqlite3, subprocess, sys
from pathlib import Path
from run_uniform import model_for, ledger_class, need, sha, DT, INPUTS
from exact_aggregate import exact_aggregate
from parallel_replay import model_args, worker
from time import perf_counter
import shutil

PINS = {
    2: ('f924a785b0d36fcb11275d44049b87926fbd12d9a5177a4fb709c3c7566aeb11', 197750784, 480, 'a687580c3184b371a72f5c2698970196497a042eaf840769da413f50abf381d7'),
    4: ('460332873851487d4e3bdf3dd0289bd20f49464ebfa2bcf234444c5973f59e88', 283787264, 280, '90c122003cc1dce8bbf0526828020b8955be406056e5f71704db37ef47a3c7b7'),
}
QUALIFICATION = 'I70 Dots VERIFIED_RESTORE, index blob e9899a887cc99719802c763143321b7378644773, 760 serial audits'

def environment():
    need(__debug__ and os.getenv('PYTHONHASHSEED') == '0', 'assertions and hash seed')
    need(platform.python_version() == '3.13.5' and sqlite3.sqlite_version == '3.46.1', 'runtime')
    need(subprocess.check_output(['node', '-v'], text=True).strip() == 'v22.16.0', 'Node runtime')
    for name, digest in [('exact_aggregate', 'd867549e24a2adc3fbdea4eec1b889b437c78e9bdd7a34cae6f13c7d2b55d32b'),
                         ('run_uniform', 'c2f2ef655540a706670009596e06d76e2aa2d9baf2a4fee173e90625abe0dc01'),
                         ('parallel_replay', '46c65b84c4c2161c1cf6fa5c598278a09589eb1865b71f7bc04f82730e1d1e84')]:
        need(sha(Path(sys.modules[name].__file__)) == digest, name + ' digest')

def clean(p):
    return not any(Path(str(p) + s).exists() for s in ('-journal', '-wal', '-shm'))

def parent_pin(p, f):
    h, size, n, head = PINS[f]
    need(clean(p) and p.stat().st_size == size and sha(p) == h, 'qualified exact parent pin')
    return n, 0, n * DT, head

def seed(ledger, prefix, dest, digest):
    from src.r02_epoch_ledger import canonical, pin, token
    db = ledger.db
    pins, prev, old = [], None, None
    db.execute('BEGIN IMMEDIATE')
    try:
        need(db.execute('pragma integrity_check').fetchall() == [('ok',)]
             and not db.execute('pragma foreign_key_check').fetchall(), 'integrity')
        query = 'SELECT seq,hash,body FROM epoch_events ORDER BY seq'
        for i, (seq, h, raw) in enumerate(db.execute(query)):
            b = json.loads(raw)
            need(seq == i == b['seq'] and b['prior'] == prev and b['epoch'] == 0
                 and b['tick'] == b['state']['tick'] == i * DT and canonical(b) == raw
                 and pin(b) == h, 'prefix chain')
            need(i != 0 or b == ledger.genesis(), 'genesis')
            pins.append(h)
            prev, old = h, b
        need(len(pins) == prefix[0] + 1 and token(old) == prefix and sha(dest) == digest,
             'prefix head/digest')
        db.commit()
    except BaseException:
        db.rollback()
        raise
    ledger._prefix = (tuple(pins), old)

def run(root, f, dest, batch=32, *, optimized=False):
    from exact_writer import accelerated
    strategy = accelerated if optimized else exact_aggregate
    environment()
    need(f in PINS and 1 <= batch <= 128, 'factor/batch')
    p = root/'I70'/f'f{f}.sqlite'
    head = prefix = parent_pin(p, f)
    a = model_args(root, f)
    digest = PINS[f][0]
    probe = worker(root, f, p, prefix[0], prefix[0], digest)
    need(probe['closing'] == prefix[3], 'same-environment transition')
    print(json.dumps(dict(qualification=QUALIFICATION, preflight=probe)), flush=True)
    m = model_for(a)
    need(clean(dest) and not dest.with_suffix('.json').exists(), 'fresh output')
    with p.open('rb') as src, dest.open('xb') as dst:
        shutil.copyfileobj(src, dst)
    need(sha(dest) == digest and parent_pin(p, f) == prefix, 'copy pin')
    ledger = ledger_class()(dest, m.initial, m)
    times = []
    try:
        t = perf_counter()
        seed(ledger, prefix, dest, digest)
        opening = perf_counter() - t
        print(json.dumps(dict(qualified_prefix=prefix, seconds=opening)), flush=True)
        while head[2] < a.target:
            t = perf_counter()
            with strategy(m):
                head, steps = ledger.advance_to(head, a.target, batch, a.max_dt)
            times.append(perf_counter() - t)
            print(json.dumps(dict(head=head, steps=len(steps), seconds=times[-1])), flush=True)
    finally:
        ledger.close()
    need(clean(dest) and parent_pin(p, f) == prefix and sha(a.source) == INPUTS[f][0],
         'settled/source pin')
    result = dict(factor=f, head=head, parent_head=prefix, parent_sha256=digest, db_sha256=sha(dest),
                  db_bytes=dest.stat().st_size, new_events=head[0]-prefix[0], opening_seconds=opening,
                  batch_seconds=times, target_ns=a.target, qualification=QUALIFICATION,
                  optimized=optimized, status='WRITER_ONLY_REPLAY_REQUIRED_NOT_ADMITTED')
    with dest.with_suffix('.json').open('x') as w:
        json.dump(result, w, sort_keys=True, indent=2)
        w.write('\n')

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('factor', type=int, choices=(2,4))
    parser.add_argument('out', type=Path)
    parser.add_argument('--optimized', action='store_true')
    args = parser.parse_args()
    run(args.root.resolve(), args.factor, args.out.absolute(), optimized=args.optimized)

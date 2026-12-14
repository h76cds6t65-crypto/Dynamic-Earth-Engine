"""Fresh public reconstruction. Never open a supplied database for writing."""
import argparse
import hashlib
import json
from pathlib import Path
import time

from src import m1_coast_durable as d
from src.m0 import digest
from m1_coast_research_resume_v6 import blob, inspect, need, source_pins
from m1_coast_transport import Transport

ROOT = Path(__file__).resolve().parents[1]
T = 10**9
MS = 10**6
FACTORS = (1, 2, 4)


def pins():
    source_pins()
    raw = (ROOT / 'validation/m1_coast_staged_continuation.json').read_bytes()
    need(blob(raw) == 'fb4cc4fd882af9f645eb8cff979089e76d2b28c5', 'anchor inventory')
    return json.loads(raw)


def head(world):
    state = world.snapshot()
    x = state['coast']
    w, m = d.b.totals(x['cells'])
    return dict(tick=x['tick'], version=state['version'], state_hash=digest(state),
                chain=world.row()[1], solid_out_ng=x['solid_out'],
                water_residual_ng=w-x['initial'][0]-x['rain']-x['sea_in']+x['sea_out'],
                solid_residual_ng=m+x['solid_out']-x['initial'][1])


def emit(tag, row):
    print(tag, json.dumps(row, sort_keys=True, separators=(',', ':')), flush=True)


def stats():
    return dict(steps=0, faces=0, solid_rows=0, retries=0, wet=0, dry=0,
                max_projection_ng=0, max_momentum_residual=0,
                gross_ng={k: 0 for k in ('E', 'D', 'B', 'T', 'dry')})


def record(st, receipt):
    for e in receipt['effects']:
        q = e['receipt']
        st['steps'] += 1
        st['retries'] += len(e['rejected_ns'])
        st['faces'] += len(q['water'])
        st['solid_rows'] += len(q['solid'])
        st['wet'] += q['wet']
        st['dry'] += q['dry']
        st['max_projection_ng'] = max(st['max_projection_ng'], q['max_projection_ng'])
        st['max_momentum_residual'] = max(st['max_momentum_residual'],
                                           *q['external_momentum_residual'])
        for r in q['solid']:
            st['gross_ng'][r['kind']] += r['amount_ng']


def run(f, root):
    ref = pins()
    anchor = next(x for x in ref['rows'] if x['factor'] == f)
    root.mkdir(parents=True, exist_ok=True)
    db = root / f'f{f}.sqlite'
    need(not db.is_symlink() and not db.exists(), 'fresh database required')
    start = time.monotonic()
    st = stats()
    series = []
    row = dict(factor=f, stats=st, samples=series, anchor_match=False, common_match=False)
    with Transport() as worker:
        w = d.World(db, f)
        try:
            for version, level in enumerate((5000, 0)):
                w.execute('coordinator', d.command(f, f'sea-{level}', version,
                          'sea_level', level_mm=level), 1)
            previous = head(w)
            for end in range(d.MAX_COMMAND, T+1, d.MAX_COMMAND):
                cmd = d.command(f, f'step-{end}', previous['version'], 'step', to=end)
                try:
                    r = w.execute('coordinator', cmd, 1)
                except Exception as error:
                    row.update(previous, failed=cmd, error=repr(error),
                               atomic_unchanged=previous == head(w))
                    emit('M1_FAILED', row)
                    raise
                record(st, r)
                current = head(w)
                need(current['tick'] == end and r['state_hash'] == current['state_hash'],
                     'state or clock')
                need(current['water_residual_ng'] == current['solid_residual_ng'] == 0,
                     'budget')
                if end == anchor['tick']:
                    row['anchor'] = current
                    row['anchor_match'] = all(current[k] == anchor[k] for k in current)
                    emit('M1_ANCHOR', [f, row['anchor_match'], current])
                if end == ref['common_time']['ns']:
                    row['common_match'] = (current['solid_out_ng'] ==
                        ref['common_time']['exports_ng'][FACTORS.index(f)])
                if end % (50*MS) == 0:
                    x = w.snapshot()['coast']
                    series.append([end//MS, current['solid_out_ng'], len(x['sea'])])
                    emit('M1_PROGRESS', [f, series[-1], round(time.monotonic()-start, 2)])
                previous = current
            row.update(previous, seconds=time.monotonic()-start, calls=worker.calls)
        finally:
            w.close()
    with db.open('rb') as stream:
        row.update(bytes=db.stat().st_size, db_sha256=hashlib.file_digest(stream, 'sha256').hexdigest())
    (root/f'run{f}.json').write_text(json.dumps(row))
    emit('M1_RUN', row)


def replay(f, root):
    pins()
    db = root / f'f{f}.sqlite'
    row = json.loads((root/f'run{f}.json').read_text())
    with db.open('rb') as stream:
        need(hashlib.file_digest(stream, 'sha256').hexdigest() == row['db_sha256'], 'database pin')
    start = time.monotonic()
    with Transport() as worker:
        w = d.World(db, f)  # constructor physically replays every command and checks outbox
        try:
            result = head(w)
            need(all(row[k] == v for k,v in result.items()), 'head mismatch')
            state, chain, steps = inspect(w.db, f)
            need(steps == row['stats']['steps'] and chain == result['chain'] and
                 digest(state) == result['state_hash'], 'structural audit')
            need(worker.calls == steps + row['stats']['retries'], 'replay calls')
        finally:
            w.close()
    check = dict(factor=f, chain=chain, steps=steps, version=state['version'],
                 seconds=time.monotonic()-start, calls=worker.calls, replay_exact=True)
    (root/f'replay{f}.json').write_text(json.dumps(check))
    emit('M1_REPLAY', check)


def criterion(exports):
    need(len(exports) == 3 and all(type(x) is int and x >= 0 for x in exports), 'exports')
    a, b, c = exports
    left, right = abs(b-a), abs(c-b)
    return dict(exports_ng=exports, gaps_ng=[left, right], strict_shrink=right < left,
                relative=right/c if c else None,
                candidate_pass=c > 0 and right < left and 10*right <= c)


def report(root):
    exports = []
    match = True
    for f in FACTORS:
        row = json.loads((root/f'run{f}.json').read_text())
        check = json.loads((root/f'replay{f}.json').read_text())
        need(check['replay_exact'] and check['chain'] == row['chain'] and
             row['factor'] == check['factor'] == f and row['tick'] == T and
             check['version'] == row['version'] == 102, 'incomplete run')
        match &= row['anchor_match'] and row['common_match']
        exports.append(row['solid_out_ng'])
    emit('M1_GATE', dict(anchors_match=match, gate=criterion(exports) if match else None,
                         exports_ng=exports, formal='NOT_RUN'))
    need(match, 'separate trajectory, not R8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['run', 'replay', 'report'])
    parser.add_argument('root', type=Path)
    parser.add_argument('factor', type=int, choices=FACTORS, nargs='?')
    args = parser.parse_args()
    if args.mode == 'report':
        report(args.root)
    else:
        need(args.factor in FACTORS, 'factor')
        (run if args.mode == 'run' else replay)(args.factor, args.root)

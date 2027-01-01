# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Deterministic offline experiment. Use only a fresh disposable event database."""
import argparse
import subprocess
import sys
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from amr_transport import END, Trial, layout, need, prepare, remesh, score

REFERENCE = '3c1786b01419345a93aab1b431db271db767daa7f04fe0c43eed40860c0ed648'


def baseline(n, direction):
    raw = (Path(__file__).resolve().parents[1]/'e018_reference_results.json').read_bytes()
    need(sha256(raw).hexdigest() == REFERENCE, 'reference pin')
    saved, = [r['dam'] for r in json.loads(raw)['cases'] if r['dx_m'] == 1/n and
              r['from_fine'] == (direction < 0) and r['path'] == 'I73']
    return saved


def sequence(db, event):
    """Generate events from the verified opening, stopping at a sync boundary."""
    from src.r02_epoch_ledger import token
    while event['tick'] < END:
        kind, request, _ = db.model.decide(event['state'])
        event = db.next(event, kind, request)
        state = event['state']
        need(event['epoch'] == state['epoch'] and
             event['tick'] == state['tick'] == state['core']['tick'], 'clock')
        yield token(event), event


def continue_batch(db, expected, uninterrupted):
    """I59 transaction pattern, including interleaved remaps. Replay before writing."""
    from src.r02_epoch_ledger import canonical
    db.db.execute('BEGIN IMMEDIATE')
    try:
        event = db._replay()
        db._check(expected, event)
        need(event['tick'] < END and uninterrupted[event['seq']] == expected, 'resume prefix')
        for key, event in sequence(db, event):
            need(uninterrupted[key[0]] == key, 'restart divergence')
            db.db.execute('INSERT INTO epoch_events VALUES(?,?,?)',
                          (key[0], key[-1], canonical(event)))
        need(key == uninterrupted[-1], 'incomplete continuation')
        db.db.commit()
        return key
    except BaseException:
        db.db.rollback()
        raise


def first_release(db, trial):
    """Test inverse loss rejection and stale request rejection before the valid merge."""
    from src.r02_epoch_ledger import pin, token
    head = token(db.genesis())
    for action in ('opening', 'hold'):
        state = db.verify(head)['state']
        kind, q, tag = trial.decide(state)
        need(tag == action, 'control schedule')
        head = db.commit(head, kind, q)
    state = db.verify(head)['state']
    old = layout(trial.n, tuple(state['columns']))
    try:
        remesh(old, layout(trial.n, ()), state['core'])
    except ValueError as exc:
        need(str(exc) == 'lossy coarsening: retain fine cells', 'unexpected inverse refusal')
    else:
        raise AssertionError('accepted lossy inverse')
    need(pin(state) == pin(db.verify(head)['state']), 'mutated opening')
    kind, q, action = trial.decide(state)
    need(action == 'release', 'no eligible remote merge')
    for bad in (dict(q, columns=[]), dict(q, opening='stale')):
        try:
            db.commit(head, kind, bad)
        except ValueError as exc:
            need(str(exc) == 'stale or unexpected action', 'wrong refusal')
        else:
            raise AssertionError('bad command accepted')
        need(token(db.verify(head)) == head, 'history changed')
    return db.commit(head, kind, q)


def summarize(db, trial, head, previous):
    from src.r02_epoch_physics import fraction
    from src.r02_epoch_ledger import pin
    from src.r02_joint_checkpoint import wire
    from e018_reference import geometry, settlement
    from window import HydroWindow
    n, d = trial.n, trial.direction
    gates = [F()]*4
    windows = entries = nonzero = samples = matched = 0
    history, captured = [], set()
    peak = 0.
    # Fresh fixed-strip solution with the original physical opening. Do not use
    # the changing mesh values as input to this comparator.
    fixed = geometry(n)
    x = tuple((F(a), F(), F(), F(a)) if right == (d < 0) else (F(),)*4
              for a, right in zip(fixed.mesh.areas, fixed.right, strict=True))
    dt = F(trial.half, 10**9)
    bed = (F(),)*len(x)
    fixed_flux = [F()]*4
    for raw, in db.db.execute('SELECT body FROM epoch_events ORDER BY seq'):
        e = json.loads(raw)
        state = e['state']
        t, columns = e['tick'], state['columns']
        grid = layout(n, tuple(columns))
        r = e['receipt']
        if e['kind'] != 'advance':
            history.append(dict(ns=t, cells=len(grid.mesh.keys), columns=columns,
                                epoch=e['epoch'], action=r['action'] if r else 'initial'))
            if r and r['action'] == 'follow':
                captured.update(set(columns)-set(history[-2]['columns']))
            if r and r['action'] == 'release':
                need(state['core']['stocks'] == wire(x), 'first released state differs')
            continue
        lo, mid, hi = r['interval_ns']
        need(t == hi and lo == windows*2*trial.half and mid-lo == hi-mid == trial.half
             and r['grid'] == grid.identity, 'substep time or mesh')
        windows += 1
        peak = max(peak, *r['cfl'])
        need([row[0] for row in r['register']] == list(grid.interface), 'register keys')
        entries += len(r['register'])
        nonzero += sum(any(fraction(a) for a in row[-1]) for row in r['register'])
        samples += 2*len(grid.mesh.faces)
        reference = HydroWindow(fixed, dt)
        for gate in r['gates']:
            gates = [a+fraction(b) for a, b in zip(gates, gate, strict=True)]
            y, log = reference(fixed.mesh, x, dt, 1, bed, ratio=1)
            amounts = settlement(fixed, x, y, log[0][2])
            fixed_flux = [a+b for a, b in zip(fixed_flux, amounts, strict=True)]
            x = y
        if windows > 1 and not captured:
            need(grid.mesh.keys == fixed.mesh.keys and state['core']['stocks'] == wire(x)
                 and gates == fixed_flux, 'fixed comparison divergence')
            matched += 1
    need(t == END and e['seq'] == head[0] and not state['pending']
         and windows*2*trial.half == t and gates[0] == gates[3], 'closing')
    need(not captured or trial.track, 'unrequested refinement')
    end = grid.model.validate(state['core'])[0]
    def metrics(g, values, transfers):
        return score(g, d, values, F(t, 10**9),
                     dict(gate_volume_m3=d*float(transfers[0]),
                          gate_normal_momentum_m4_s=float(transfers[1])))
    control = metrics(fixed, x, fixed_flux)
    need(all(previous[k] == value for k, value in control.items()), 'fixed reference changed')
    touched = sorted({c for c, row in zip(grid.col, end, strict=True)
                      if c in captured and row[0]})
    # A positive numerical tail can trigger the mask ahead of the analytic front.
    from e018_reference import C
    extent = 2*C*t/1e9
    ahead = sorted(c for c in captured if ((c-2*n if d > 0 else 2*n-c-1)/n) >= extent)
    tail = sum(row[0] for c, row in zip(grid.col, end, strict=True) if c in ahead)
    return dict(n=n, direction=d, track=trial.track, head=head, topology=history,
                ritter_distance_m=extent, follow_wholly_beyond_front=ahead,
                volume_in_those_columns_m3=float(tail),
                follow_columns_later_wet=touched, windows=windows, peak_micro_cfl=peak,
                face_payments=samples, corrections=entries, nonzero_corrections=nonzero,
                fixed_matching_post_release_windows=matched, fixed_metrics_match=True,
                measurement=metrics(grid, end, gates), fixed=control,
                final_stock_sha256=pin(state['core']['stocks']),
                release_exact=True, lossy_rejected=True, stale_rejected=True,
                restart_all_events_match=True, replay='SAME_MODEL_LOCAL',
                water_tracer_xy_after_walls_absolute_residual=[0, 0, 0, 0])


def run(n, direction, track):
    from src.r02_epoch_ledger import Ledger, token
    previous = baseline(n, direction)
    trial = Trial(n, direction, track)
    with TemporaryDirectory() as folder:
        path = Path(folder)/'joint.sqlite'
        with closing(Ledger(path, trial.initial, trial)) as db:
            genesis = db.genesis()
            uninterrupted = [token(genesis)]
            uninterrupted.extend(key for key, _ in sequence(db, genesis))
            head = first_release(db, trial)
            need(head == uninterrupted[3], 'prefix mismatch')
        again = Trial(n, direction, track)
        with closing(Ledger(path, again.initial, again)) as db:
            head = continue_batch(db, head, uninterrupted)
        final = Trial(n, direction, track)
        with closing(Ledger(path, final.initial, final)) as db:
            need(db.db.execute('pragma integrity_check').fetchall() == [('ok',)], 'SQLite')
            db.verify(head)
            result = summarize(db, final, head, previous)
        need(path.stat().st_size < 100_000_000, 'disk budget')
        return result


if __name__ == '__main__':
    if sys.argv[1:] == ['--suite']:
        results = []
        for scale in [1, 2, 4]:
            for direction in [1, -1]:
                for mode in ['fixed', 'track']:
                    raw = subprocess.check_output([sys.executable, __file__, str(scale),
                                                   str(direction), mode], timeout=180)
                    results.append(json.loads(raw))
        print(json.dumps(results, indent=2, sort_keys=True, allow_nan=False))
        sys.exit(0)
    parser = argparse.ArgumentParser()
    parser.add_argument('scale', type=int, choices=[1,2,4])
    parser.add_argument('direction', type=int, choices=[1,-1])
    parser.add_argument('mode', choices=['fixed', 'track'])
    args = parser.parse_args()
    prepare()
    print(json.dumps(run(args.scale, args.direction, args.mode == 'track'),
                     indent=2, sort_keys=True, allow_nan=False))

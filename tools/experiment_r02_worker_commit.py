"""R02-12. Reproduce the pinned R02-10 windows through two spawned owners."""
import json
import multiprocessing as mp
import os
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src import r02_joint_checkpoint as joint
from src.e018_subcycle import subcycle_bed
from src.m0 import canonical, digest
from src.r02_worker_session import RegionalSession
from tools.experiment_r02_joint_checkpoint import scenarios

DT = 250_000
ROOT = Path(__file__).resolve().parents[1]


def _attempt(path, context, initial, expected, mode, barrier):
    journal = joint.Journal(path, context, initial)
    original = joint._body

    def synchronize(*args):
        body = original(*args)
        if barrier is not None:
            # Force both contenders to finish the same opening before either writes.
            barrier.wait(20)
        return body

    try:
        with RegionalSession(context) as workers, patch.object(joint, '_body', synchronize):
            journal.commit(expected, DT, 2, crash=mode, workers=workers)
    except ValueError as error:
        if str(error) != 'stale topology/epoch/clock/head':
            raise
        raise SystemExit(83)
    finally:
        journal.close()


def attempt(path, c, x, expected, mode=None):
    ctx = mp.get_context('spawn')
    barrier = ctx.Barrier(2) if mode is None else None
    jobs = [ctx.Process(target=_attempt, args=(path, c, x, expected, mode, barrier))
            for _ in range(2 if barrier is not None else 1)]
    for job in jobs:
        job.start()
    try:
        for job in jobs:
            job.join(45)
            if job.is_alive():
                raise TimeoutError('coordinator')
        codes = sorted(job.exitcode for job in jobs)
    finally:
        for job in jobs:
            if job.is_alive():
                job.kill()
                job.join()
            job.close()
    if codes != {'before': [81], 'after': [82], None: [0, 83]}[mode]:
        raise AssertionError(('unexpected exits', codes))
    return codes


def fail_worker(journal, token, c, owner):
    with RegionalSession(c) as workers:
        exchange = workers._exchange
        def interrupt(phase, jobs):
            rows = exchange(phase, jobs)
            if phase == 'evaluate':
                child = workers.channels[owner][1]
                child.kill()
                child.join(5)
                assert child.exitcode is not None
            return rows
        with patch.object(workers, '_exchange', interrupt):
            try:
                journal.commit(token, DT, 2, workers=workers)
            except (EOFError, BrokenPipeError, ConnectionResetError):
                assert not workers.channels and not journal.db.in_transaction
            else:
                raise AssertionError('commit after worker exit')


def reject_stale(journal, token, workers):
    try:
        journal.commit(token, DT, 2, workers=workers)
    except ValueError as exc:
        assert 'stale' in str(exc)
    else:
        raise AssertionError('accepted stale head')


def science():
    frozen = json.loads((ROOT/'validation/r02_joint_checkpoint.json').read_text())['cases']
    rows = []
    with TemporaryDirectory() as tmp:
        for index, (scenario, prior) in enumerate(zip(scenarios(), frozen, strict=True)):
            axis, a, b, kind, c, x = scenario
            assert [axis, a.side, b.side, kind] == [prior['axis'], *prior['sides'], prior['kind']]
            path = Path(tmp)/f'{index}.db'
            j = joint.Journal(path, c, x)
            start = j.head()
            j.close()
            attempt(path, c, x, start[0], 'before')
            j = joint.Journal(path, c, x)
            try:
                assert j.verify() == (1, *start)
                if index < 2:
                    fail_worker(j, start[0], c, ('A','B')[index])
                    assert j.verify() == (1, *start)
                with RegionalSession(c) as workers:
                    pids = {p.pid for _, p in workers.channels.values()}
                    assert len(pids) == 2 and os.getpid() not in pids
                    first = j.commit(start[0], DT, 2, workers=workers)
                    reject_stale(j, start[0], workers)
            finally:
                j.close()
            attempt(path, c, x, first[0], 'after')
            j = joint.Journal(path, c, x)
            try:
                count, head, stock = j.verify()
                assert count == 3 and head[3] == 4*DT and head[4] == prior['head']
                assert j.head() == (head, stock)
                reject_stale(j, first[0], None)
                ref, log = subcycle_bed(c.mesh, x, F(1, 4000), 4, c.bed, ratio=1)
                assert stock == ref
                raw = [v[0] for v in j.db.execute('SELECT body FROM joint ORDER BY seq')]
                history = [json.loads(v) for v in raw[1:]]
                assert canonical([e for win in history for e in win['receipts']]) == canonical(joint.wire(log))
                seam_count = sum(len(win['seams']) for win in history)
                assert seam_count == prior['seam_rows']
                serial = joint.Journal(':memory:', c, x)
                try:
                    for _ in range(2):
                        serial.commit(serial.head()[0], DT, 2)
                    assert raw == [v[0] for v in serial.db.execute('SELECT body FROM joint ORDER BY seq')]
                finally:
                    serial.close()
                rows.append(dict(axis=axis, sides=[a.side, b.side], kind=kind,
                                 head=head[-1], rows_hash=digest(raw), seam_rows=seam_count))
            finally:
                j.close()
        _,_,_,_,c,x = next(scenarios())
        path = Path(tmp)/'race.db'
        j = joint.Journal(path,c,x)
        opening = j.head()[0]
        j.close()
        codes = attempt(path, c, x, opening)
        j = joint.Journal(path,c,x)
        try:
            assert j.verify() == (2, *j.head()) and j.head()[0][3] == 2*DT
        finally:
            j.close()
    return dict(status='ISOLATED_RESEARCH_ONLY', formal='NOT_RUN', cases=rows,
                committed_windows=2*len(rows), steps=4*len(rows), owners=2,
                seam_rows=sum(row['seam_rows'] for row in rows),
                stale_rejections=2*len(rows), worker_exits=2, writer_codes=codes,
                coordinator_before_exits=len(rows), coordinator_after_exits=len(rows),
                serial_rows_exact=True, pinned_heads_exact=True, full_physical_replay=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    print(json.dumps(science(), sort_keys=True))

"""R02-15 native candidate integration screen; execution pending."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
import json
import multiprocessing as mp
import os
from pathlib import Path
import tempfile

from src.e018_subcycle import subcycle_bed
from src.r02_joint_checkpoint import Journal, wire
from src.r02_journal_tiers import Mirror
from src.r02_journal_integration import refresh_from_journal, verify_stream
from src.r02_regional_workers import propose
from tools.experiment_r02_worker_checkpoint import cases, DT

WINDOWS = 5


def reject(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('unexpected acceptance')


def child_refresh(src, dst, c, x, previous, target, mode):
    j = Journal(src, c, x)
    m = Mirror(dst)
    refresh_from_journal(m, j, previous, target, crash=mode)
    os._exit(99)


def science():
    ctx = mp.get_context('spawn')
    counts = dict(cases=0, windows=0, steps=0, rejected=0,
                  crash_before=0, crash_after=0, cold_segments=0)
    pins = []
    with tempfile.TemporaryDirectory() as tmp, \
         ProcessPoolExecutor(1, mp_context=ctx) as wa, \
         ProcessPoolExecutor(1, mp_context=ctx) as wb:
        workers = {'A': wa, 'B': wb}
        for axis, a, b, dry, c, x in cases():
            src = Path(tmp) / f'{axis}-{a}-{b}-{dry}-src.db'
            dst = Path(tmp) / f'{axis}-{a}-{b}-{dry}-mirror.db'
            j, m = Journal(src, c, x), Mirror(dst)
            try:
                old, _ = j.head()
                assert refresh_from_journal(m, j, None, old) == j.verify()
                for w in range(1, WINDOWS + 1):
                    p, pids = propose(j, old, DT, 1, workers=workers)
                    assert len(pids) == 2 and os.getpid() not in pids
                    target, _ = j.commit(old, DT, 1, proposal=p, preverify=True)
                    # Crash during rollover in the first case.
                    mode = None
                    if counts['cases'] == 0 and w in (4, 5):
                        mode = 'before' if w == 4 else 'after'
                    if mode:
                        proc = ctx.Process(target=child_refresh,
                                           args=(src, dst, c, x, old, target, mode))
                        proc.start()
                        proc.join(60)
                        if proc.is_alive():
                            proc.terminate()
                            proc.join()
                            raise RuntimeError('child timeout')
                        assert proc.exitcode == (81 if mode == 'before' else 82)
                        m.close()
                        m = Mirror(dst)
                        if mode == 'before':
                            assert verify_stream(m, j, old)[1] == old
                            counts['crash_before'] += 1
                        else:
                            assert verify_stream(m, j, target) == j.verify()
                            counts['crash_after'] += 1
                    if mode != 'after':
                        assert refresh_from_journal(m, j, old, target) == j.verify()
                    assert verify_stream(m, j, target) == j.verify()
                    assert tuple(m.rows()) == tuple(j.db.execute(
                        'SELECT seq,pin,body FROM joint ORDER BY seq'))
                    reject(lambda: refresh_from_journal(m, j, old, target))
                    reject(lambda: verify_stream(m, j, old))
                    counts['rejected'] += 2
                    old = target
                    counts['windows'] += 1
                    counts['steps'] += 1
                y, logs = subcycle_bed(c.mesh, x, F(DT, 10**9),
                                       WINDOWS, c.bed, ratio=1)
                assert j.verify()[2] == y
                actual = [v for row in m.rows()
                          for v in json.loads(row[2])['receipts']]
                assert actual == wire(logs)
                segments = m.db.execute('SELECT count(*) FROM cold').fetchone()[0]
                assert segments >= 1
                counts['cold_segments'] += segments
                if counts['cases'] == 0:
                    # Destructive fault injection only on disposable test mirror.
                    m.db.execute('BEGIN IMMEDIATE')
                    try:
                        m.db.execute('DELETE FROM cold')
                        try:
                            from src.r02_journal_archive import replay
                            reject(lambda: replay(j, m.rows(), old))
                        finally:
                            m.db.rollback()
                    except BaseException:
                        m.db.rollback()
                        raise
                    assert verify_stream(m, j, old) == j.verify()
                    counts['rejected'] += 1
                pins.append(old[-1])
                counts['cases'] += 1
            finally:
                m.close()
                j.close()
    return dict(counts=counts, pins=pins,
                scope='local fixed-bed actual Journal, isolated candidate only')


if __name__ == '__main__':
    print(json.dumps(science(), sort_keys=True))

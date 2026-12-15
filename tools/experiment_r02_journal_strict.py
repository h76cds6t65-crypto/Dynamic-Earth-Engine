"""Type-preserving replay controls on actual R02 Journal rows."""
import json
from pathlib import Path
import tempfile
from src.m0 import canonical, digest
from src.r02_archive_codec import encode, decode
from src.r02_joint_checkpoint import Journal
from src.r02_journal_tiers import Mirror
from src.r02_journal_integration import refresh_from_journal, verify_stream
from tools.experiment_r02_worker_checkpoint import cases, DT


def reject(fn):
    try:
        fn()
    except ValueError:
        return 1
    raise AssertionError('unexpected acceptance')


def science():
    counts = dict(source=0, journal=0, mirror=0, head=0, rollback=0)
    with tempfile.TemporaryDirectory() as tmp:
        _, _, _, _, c, x = next(cases())
        j = Journal(Path(tmp) / 'source.db', c, x)
        m = Mirror(Path(tmp) / 'mirror.db')
        old = j.head()[0]
        refresh_from_journal(m, j, None, old)
        target, _ = j.commit(old, DT, 1)
        row = j.db.execute('SELECT seq,pin,body FROM joint WHERE seq=1').fetchone()
        for field in ('numeric_type', 'physical_value'):
            seq, pin, raw = row
            b = json.loads(raw)
            v = b['receipts'][0][2][0][0]
            assert type(v) is int
            b['receipts'][0][2][0][0] = float(v) if field == 'numeric_type' else v + 1
            forged = (seq, digest(b), canonical(b))
            j.db.execute('UPDATE joint SET pin=?,body=? WHERE seq=1', forged[1:])
            forged_head = target[:-1] + (forged[1],)
            counts['source'] += reject(lambda: refresh_from_journal(m, j, old, forged_head))
            counts['journal'] += reject(j.verify)
            assert verify_stream(m, j, old)[1] == old
            counts['rollback'] += 1
            j.db.execute('UPDATE joint SET pin=?,body=? WHERE seq=1', row[1:])
        refresh_from_journal(m, j, old, target)
        counts['head'] += reject(lambda: verify_stream(m, j, target[:2] + (1.0,) + target[3:]))
        for _ in range(4):
            old = target
            target, _ = j.commit(old, DT, 1)
            refresh_from_journal(m, j, old, target)
        original = tuple(m.rows())
        # Change a receipt, then recompute every subsequent row hash, segment hash and head.
        for type_only in (True, False):
            forged_rows = []
            prior = None
            for seq, _, raw in original:
                b = json.loads(raw)
                if seq == 1:
                    v = b['receipts'][0][2][0][0]
                    b['receipts'][0][2][0][0] = float(v) if type_only else v + 1
                b['prior'] = prior
                prior = digest(b)
                forged_rows.append((seq, prior, canonical(b)))
            forged_head = target[:-1] + (prior,)
            # Exercise verify_stream, not merely the archive replay helper.
            cold = m.db.execute('SELECT lo,hi,n,pin,blob FROM cold ORDER BY lo').fetchall()
            hot = m.db.execute('SELECT seq,pin,body FROM hot ORDER BY seq').fetchall()
            try:
                for lo, hi, _, _, _ in cold:
                    m.db.execute('UPDATE cold SET n=?,pin=?,blob=? WHERE lo=?', (*encode(forged_rows[lo:hi+1]), lo))
                for seq, _, _ in hot:
                    m.db.execute('UPDATE hot SET pin=?,body=? WHERE seq=?', (*forged_rows[seq][1:], seq))
                m.db.execute('UPDATE anchor SET head=?', (canonical(forged_head),))
                counts['mirror'] += reject(lambda: verify_stream(m, j, forged_head))
            finally:
                for lo, _, n, pin, blob in cold:
                    m.db.execute('UPDATE cold SET n=?,pin=?,blob=? WHERE lo=?', (n,pin,blob,lo))
                for seq,pin,raw in hot:
                    m.db.execute('UPDATE hot SET pin=?,body=? WHERE seq=?', (pin,raw,seq))
                m.db.execute('UPDATE anchor SET head=?', (canonical(target),))
            assert verify_stream(m, j, target) == j.verify()
        j.close()
        m.close()
    return counts


if __name__ == '__main__':
    print(json.dumps(science(), sort_keys=True))

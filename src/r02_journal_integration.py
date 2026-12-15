"""R02-15 candidate: actual Journal -> nonauthoritative streaming mirror.

Full physical replay is mandatory. No source writes, pruning, or authority transfer.
"""
import os

from src.m0 import canonical
from src.m0_v2 import tx
from src.r02_archive_codec import encode, MAX_ROWS, MAX_BYTES
from src.r02_journal_archive import replay


def _validate_head(head):
    if (type(head) is not tuple or len(head) != 5
            or type(head[0]) is not str or not head[0]
            or any(type(v) is not int or v < 0 for v in head[1:4])
            or type(head[4]) is not str or len(head[4]) != 64
            or any(ch not in '0123456789abcdef' for ch in head[4])):
        raise ValueError('external head identity')


def _hot(mirror, *, empty_ok=False):
    # Bound the number of SQL result rows even on corrupt input.
    rows = list(mirror.db.execute(
        'SELECT seq,pin,body FROM hot ORDER BY seq LIMIT ?', (MAX_ROWS + 1,)))
    if (not rows and not empty_ok) or len(rows) > MAX_ROWS:
        raise ValueError('hot row bound')
    if len(canonical(rows).encode('utf-8')) > MAX_BYTES:
        raise ValueError('hot byte bound')
    return rows


def verify_stream(mirror, journal, expected):
    """Verify all cold/hot physics against a caller-owned head, without tuple(history)."""
    _validate_head(expected)
    mirror.db.execute('BEGIN')
    try:
        _hot(mirror)
        if canonical(mirror.head()) != canonical(expected):
            raise ValueError('external mirror anchor')
        return replay(journal, mirror.rows(), expected)
    finally:
        mirror.db.rollback()


def refresh_from_journal(mirror, journal, previous, target, *, crash=None):
    """Read an exact source snapshot and atomically publish a verified mirror copy.

    Caller supplies independently retained old/new heads and trusted Journal context.
    A source which advanced beyond target before the snapshot is rejected, not truncated.
    """
    if crash not in (None, 'before', 'after'):
        raise ValueError('crash control')
    _validate_head(target)
    if previous is not None:
        _validate_head(previous)
    if target[:2] != (journal.c.identity, journal.c.epoch):
        raise ValueError('target context')
    if previous is not None and (
            previous[:2] != target[:2] or target[2] <= previous[2]):
        raise ValueError('previous head')
    journal.db.execute('BEGIN')
    try:
        if canonical(journal.head()[0]) != canonical(target):
            raise ValueError('source snapshot head')
        source = iter(journal.db.execute(
            'SELECT seq,pin,body FROM joint ORDER BY seq'))
        with tx(mirror.db):
            if canonical(mirror.head()) != canonical(previous):
                raise ValueError('stale mirror anchor')
            hot = _hot(mirror, empty_ok=previous is None)
            # Consume the old mirror cursor completely before changing its tables.
            count = 0
            last = None
            for old in mirror.rows():
                if old != next(source, None):
                    raise ValueError('mirror prefix mismatch')
                last = old
                count += 1
            if previous is None:
                if count:
                    raise ValueError('unanchored prefix')
            else:
                if last is None or count != previous[2] + 1:
                    raise ValueError('previous prefix length')
                pin, body = journal._read(last)
                token = (body['context'], body['epoch'], body['seq'], body['end'], pin)
                if canonical(token) != canonical(previous):
                    raise ValueError('previous prefix head')

            def roll():
                mirror.db.execute('INSERT INTO cold VALUES(?,?,?,?,?)',
                                  (hot[0][0], hot[-1][0], *encode(hot)))
                mirror.db.execute('DELETE FROM hot WHERE seq BETWEEN ? AND ?',
                                  (hot[0][0], hot[-1][0]))
                hot.clear()

            for row in source:
                if row[0] != count:
                    raise ValueError('source sequence')
                if len(canonical([row]).encode('utf-8')) > MAX_BYTES:
                    raise ValueError('oversize row')
                if hot and (len(hot) == MAX_ROWS or
                            len(canonical(hot + [row]).encode('utf-8')) > MAX_BYTES):
                    roll()
                mirror.db.execute('INSERT INTO hot VALUES(?,?,?)', row)
                hot.append(row)
                count += 1

            _hot(mirror)
            # Independently recompute every state and oriented receipt, not just hashes.
            result = replay(journal, mirror.rows(), target)
            if result[0] != count:
                raise ValueError('replay count')
            mirror.db.execute(
                'INSERT INTO anchor VALUES(1,?) ON CONFLICT(id) DO UPDATE SET head=excluded.head',
                (canonical(target),))
            if crash == 'before':
                os._exit(81)
        if crash == 'after':
            os._exit(82)
        return result
    finally:
        journal.db.rollback()

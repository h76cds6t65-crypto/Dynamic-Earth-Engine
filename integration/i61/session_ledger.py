"""Opt-in exact I59 batch ledger with process-local verified-prefix pins.
No persistent trust/checkpoint, no physical model change; every cached row is
rehashed under the write transaction. Fresh session performs full replay.
Assumes trusted deterministic callback and process memory, SHA-256 collision resistance.
"""
import hashlib
import os
from batch_ledger import BatchLedger, canonical, pin, token


class SessionLedger(BatchLedger):
    def __init__(self, path, initial, model):
        super().__init__(path, initial, model)
        self._prefix = None

    def _scan(self, pins):
        count = 0
        for seq, h, raw in self.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'):
            if (count >= len(pins) or seq != count or h != pins[count]
                    or type(raw) is not str or hashlib.sha256(raw.encode()).hexdigest() != h):
                raise ValueError('verified prefix mismatch')
            count += 1
        if count != len(pins):
            raise ValueError('verified prefix length mismatch')

    def advance_many(self, expected, count, dt_ns, *, crash=None):
        if type(count) is not int or not 1 <= count <= 128:
            raise ValueError('batch count')
        if type(dt_ns) is not int or not 1 <= dt_ns <= 1000000:
            raise ValueError('batch step')
        if crash not in (None, 'before', 'after'):
            raise ValueError('crash mode')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            if self._prefix is None:
                old = self._replay()
                pins = tuple(h for h, in self.db.execute('SELECT hash FROM epoch_events ORDER BY seq'))
            else:
                pins, old = self._prefix
                self._scan(pins)
            self._check(expected, old)
            new = []
            for _ in range(count):
                old = self.next(old, 'advance', dict(opening=pin(old['state']), dt_ns=dt_ns))
                raw = canonical(old)
                h = hashlib.sha256(raw.encode()).hexdigest()
                self.db.execute('INSERT INTO epoch_events VALUES(?,?,?)', (old['seq'], h, raw))
                new.append(h)
            if crash == 'before':
                os._exit(81)
            self.db.commit()
        except BaseException:
            self._prefix = None
            self.db.rollback()
            raise
        # Publish cached head only after commit. Fresh process never trusts these pins.
        self._prefix = (pins + tuple(new), old)
        if crash == 'after':
            os._exit(82)
        return token(old)

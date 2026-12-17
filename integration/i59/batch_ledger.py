"""Atomic bounded advance batch on the existing epoch ledger schema.
One full opening replay; retain every original event and full independent replay.
"""
import os
from src.r02_epoch_ledger import Ledger, canonical, pin, token


class BatchLedger(Ledger):
    def advance_many(self, expected, count, dt_ns, *, crash=None):
        if type(count) is not int or not 1 <= count <= 128:
            raise ValueError('batch count')
        if type(dt_ns) is not int or not 1 <= dt_ns <= 1000000:
            raise ValueError('batch step')
        if crash not in (None, 'before', 'after'):
            raise ValueError('crash mode')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            old = self._replay()
            self._check(expected, old)
            for _ in range(count):
                req = dict(opening=pin(old['state']), dt_ns=dt_ns)
                old = self.next(old, 'advance', req)
                self.db.execute('INSERT INTO epoch_events VALUES(?,?,?)',
                                (old['seq'], pin(old), canonical(old)))
            if crash == 'before':
                os._exit(81)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        if crash == 'after':
            os._exit(82)
        return token(old)

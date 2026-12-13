"""M212 isolated trusted-local atomic groups; NOT native runtime."""
import json
import os
from src.m0 import canonical, digest
from src.m0_v2 import tx
from src.natural import need
from src.physical_durable_candidate import World


class BatchWorld(World):
    def execute_group(self, commands, *, defer_head=False, crash=None):
        need(type(commands) in (list, tuple) and 0 < len(commands) <= 128, 'group size')
        need(type(defer_head) is bool and crash in (None, 'middle', 'before', 'after'), 'group options')
        receipts = []
        with tx(self.db):
            raw, pin, seq, terminal = self._head()
            state = json.loads(raw)
            need(digest(state) == pin, 'head pin')
            changed = False
            for i, cmd in enumerate(commands):
                payload = self._command(cmd)
                row = self.db.execute('SELECT payload,receipt FROM journal WHERE key=?', (cmd['id'],)).fetchone()
                if row is not None:
                    need(row[0] == payload, 'transaction conflict')
                    receipts.append(row[1])
                else:
                    need(digest(state) == pin, 'head pin')
                    state, receipt, terminal = self._advance(state, seq, terminal, cmd)
                    seq += 1
                    pin = digest(state)
                    self.db.execute('INSERT INTO journal VALUES(?,?,?,?,?)', (seq, cmd['id'], payload, receipt, pin))
                    self.db.execute('INSERT INTO outbox VALUES(?,?)', (seq, receipt))
                    if not defer_head:
                        self.db.execute('UPDATE head SET state=?,pin=?,seq=?,terminal=? WHERE id=1', (canonical(state), pin, seq, terminal))
                    receipts.append(receipt)
                    changed = True
                if i == 0 and crash == 'middle':
                    os._exit(83)
            if defer_head and changed:
                self.db.execute('UPDATE head SET state=?,pin=?,seq=?,terminal=? WHERE id=1', (canonical(state), pin, seq, terminal))
            if crash == 'before':
                os._exit(81)
        if crash == 'after':
            os._exit(82)
        return receipts

"""R02-17 isolated epoch event ledger; model callbacks are trusted, not authority."""
import hashlib
import json
import os
import sqlite3


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def pin(body):
    return hashlib.sha256(canonical(body).encode()).hexdigest()


def token(body):
    return (body['seq'], body['epoch'], body['tick'], pin(body))


class Ledger:
    def __init__(self, path, initial, model, *, reuse_prefix=False):
        if type(reuse_prefix) is not bool:raise ValueError('replay prefix flag')
        self._reuse_prefix = reuse_prefix
        self._prefix = ()
        self._prefix_model = model
        self.initial = json.loads(canonical(initial))
        self.model = model
        self.db = sqlite3.connect(path, isolation_level=None, timeout=10)
        self.db.execute('PRAGMA synchronous=FULL')
        try:
            self.db.execute('BEGIN IMMEDIATE')
            tables = {r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if tables and tables != {'epoch_events'}:
                raise ValueError('foreign schema')
            self.db.execute('CREATE TABLE IF NOT EXISTS epoch_events(seq INTEGER PRIMARY KEY, hash TEXT NOT NULL, body TEXT NOT NULL)')
            row = self.db.execute('SELECT hash,body FROM epoch_events WHERE seq=0').fetchone()
            g = self.genesis()
            if row is None:
                if self.db.execute('SELECT count(*) FROM epoch_events').fetchone()[0]:
                    raise ValueError('missing genesis')
                self.db.execute('INSERT INTO epoch_events VALUES(0,?,?)', (pin(g), canonical(g)))
            elif row != (pin(g), canonical(g)):
                raise ValueError('genesis mismatch')
            self.db.commit()
        except BaseException:
            self.db.rollback()
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def genesis(self):
        return dict(seq=0, epoch=0, tick=0, prior=None, kind='genesis',
                    request=None, state=self.initial, receipt=None)

    def next(self, old, kind, request):
        if kind not in ('advance', 'remap') or type(request) is not dict:
            raise ValueError('event kind/request')
        dt = request.get('dt_ns') if kind == 'advance' else 0
        if (type(dt) is not int or (kind == 'advance' and dt <= 0)
                or (kind == 'remap' and 'dt_ns' in request)):
            raise ValueError('time step')
        # Detach callback inputs; preserve original hashed request/state.
        request = json.loads(canonical(request))
        state, receipt = self.model(json.loads(canonical(old['state'])), kind,
                                    json.loads(canonical(request)))
        tick = old['tick'] + dt
        if tick >= 2**63:
            raise ValueError('clock overflow')
        return dict(seq=old['seq']+1, epoch=old['epoch']+(kind=='remap'),
                    tick=tick, prior=pin(old), kind=kind, request=request,
                    state=json.loads(canonical(state)), receipt=json.loads(canonical(receipt)))

    def _replay(self, *, reuse_bytes=True):
        old = None
        # Opt-in in-process reuse only. Every previously verified row is still
        # read and rehashed inside the current transaction. No persisted trust,
        # no cache across model/genesis changes, no skipping unverified suffix.
        use = self._reuse_prefix and reuse_bytes and self.db.in_transaction
        prefix = self._prefix if use else ()
        if prefix and (self.model is not self._prefix_model or prefix[0] != pin(self.genesis())):
            raise ValueError('trusted replay model/genesis changed')
        hashes = []
        for seq, h, raw in self.db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'):
            if len(hashes)<len(prefix):
                if seq!=len(hashes) or h!=prefix[seq] or hashlib.sha256(raw.encode()).hexdigest()!=h:
                    raise ValueError('trusted replay prefix changed')
                hashes.append(h)
                if len(hashes)==len(prefix):old=json.loads(raw)
                continue
            b = json.loads(raw)
            want = self.genesis() if old is None else self.next(old,b['kind'],b['request'])
            encoded = canonical(want)
            want_hash = hashlib.sha256(encoded.encode()).hexdigest() if reuse_bytes else pin(want)
            if seq != want['seq'] or raw != encoded or h != want_hash:
                raise ValueError('event replay mismatch')
            old = want
            hashes.append(want_hash)
        if len(hashes)<len(prefix):raise ValueError('trusted replay prefix truncated')
        if old is None:
            raise ValueError('empty ledger')
        if use:self._prefix=tuple(hashes)
        return old

    @staticmethod
    def _check(expected, body):
        if (type(expected) is not tuple or len(expected)!=4
                or any(type(v) is not int for v in expected[:3])
                or type(expected[3]) is not str or expected != token(body)):
            raise ValueError('external head mismatch')

    def verify(self, expected):
        self.db.execute('BEGIN')
        try:
            b = self._replay()
            self._check(expected,b)
            return b
        finally:
            self.db.rollback()

    def commit(self, expected, kind, request, *, crash=None):
        if crash not in (None,'before','after'):
            raise ValueError('crash mode')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            old = self._replay()
            self._check(expected,old)
            b = self.next(old,kind,request)
            self.db.execute('INSERT INTO epoch_events VALUES(?,?,?)',(b['seq'],pin(b),canonical(b)))
            if crash=='before':
                os._exit(81)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        if crash=='after':
            os._exit(82)
        return token(b)

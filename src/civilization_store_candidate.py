"""Offline trusted-host SQLite civilization journal; not runtime/player authority."""
from dataclasses import asdict
from pathlib import Path
import hashlib
import hmac
import json
import os
import sqlite3
from src.civilization_coupling_candidate import State, Request, genesis, step
from src.population_food_candidate import Event
from src.seasonal_food_candidate import Parameters

LIMIT = 128
BYTES = 1 << 20


def canonical(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)
    if len(raw) > BYTES:
        raise ValueError('record size limit')
    return raw


def load(raw):
    if type(raw) is not str or len(raw) > BYTES:
        raise ValueError('record size/type')
    value = json.loads(raw)
    if canonical(value) != raw:
        raise ValueError('noncanonical record')
    return value


class Store:
    def __init__(self, path, world, key, initial, *, create=False):
        if type(world) is not str or not 0 < len(world) <= 128 or type(key) is not bytes or len(key) < 32:
            raise ValueError('world/key')
        if type(initial) is not State or initial != genesis(initial.villages, initial.routes):
            raise ValueError('trusted genesis')
        self.path = Path(path).resolve()
        self.key, self.world, self.initial = key, world, initial
        self.root = self._mac(['DEE-M0R47-v1', world, asdict(initial)])
        if create:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
            db = self._connect()
            try:
                db.execute('BEGIN IMMEDIATE')
                db.execute('CREATE TABLE head (slot INTEGER PRIMARY KEY CHECK(slot=1), version INTEGER NOT NULL, tag TEXT NOT NULL, root TEXT NOT NULL)')
                db.execute('CREATE TABLE journal (version INTEGER PRIMARY KEY, id TEXT UNIQUE NOT NULL, command TEXT NOT NULL, receipt TEXT NOT NULL, tag TEXT NOT NULL)')
                db.execute('INSERT INTO head VALUES (1,0,?,?)', (self.root, self.root))
                db.commit()
            finally:
                db.close()
        self.head()

    def _connect(self):
        db = sqlite3.connect(self.path.as_uri()+'?mode=rw', uri=True, isolation_level=None, timeout=5)
        db.execute('PRAGMA synchronous=FULL')
        return db

    def _mac(self, value):
        return hmac.new(self.key, canonical(value).encode(), hashlib.sha256).hexdigest()

    def _tag(self, previous, version, id, command, receipt):
        return self._mac(['DEE-M0R47-entry-v1', self.world, previous, version, id, command, receipt])

    @staticmethod
    def _execute(state, command):
        return step(state, tuple(Event(**e) for e in command['events']),
                    tuple(Request(**r) for r in command['requests']), command['ceilings'],
                    Parameters(**command['parameters']))

    def _verified(self, db):
        heads = db.execute('SELECT version,tag,root FROM head LIMIT 2').fetchall()
        if len(heads) != 1:
            raise ValueError('head registry')
        version, tag, root = heads[0]
        if type(version) is not int or not 0 <= version <= LIMIT or root != self.root:
            raise ValueError('head/genesis mismatch')
        state, previous, seen = self.initial, self.root, {}
        rows = db.execute('SELECT version,id,command,receipt,tag FROM journal ORDER BY version LIMIT ?', (LIMIT+1,)).fetchall()
        if len(rows) != version:
            raise ValueError('journal length')
        for index, (v, id, command, receipt, seal) in enumerate(rows, 1):
            if v != index or id in seen or type(id) is not str or not 0 < len(id) <= 128:
                raise ValueError('journal sequence')
            if type(seal) is not str or not hmac.compare_digest(self._tag(previous,v,id,command,receipt), seal):
                raise ValueError('journal integrity')
            cmd, rec = load(command), load(receipt)
            if cmd['expected'] != v-1:
                raise ValueError('journal version')
            state, actual = self._execute(state, cmd)
            if canonical(actual) != receipt:
                raise ValueError('replay receipt mismatch')
            seen[id] = (command, rec, v)
            previous = seal
        if type(tag) is not str or not hmac.compare_digest(previous, tag):
            raise ValueError('head integrity')
        return state, (version, tag), seen

    def head(self, *, pin=None):
        db = self._connect()
        try:
            db.execute('BEGIN')
            state, head, _ = self._verified(db)
            if pin is not None and pin != head:
                raise ValueError('external head pin mismatch')
            return state, head
        finally:
            db.close()

    def _advance_head(self, db, version, tag):
        db.execute('UPDATE head SET version=?,tag=? WHERE slot=1', (version, tag))

    def submit(self, id, expected, events, requests, ceilings, p=Parameters()):
        if type(id) is not str or not 0 < len(id) <= 128 or type(expected) is not int or expected < 0:
            raise ValueError('command identity/version')
        if type(events) is not tuple or len(events)>128 or any(type(e) is not Event for e in events):
            raise ValueError('events')
        if type(requests) is not tuple or len(requests)>128 or any(type(r) is not Request for r in requests):
            raise ValueError('requests')
        if type(ceilings) is not dict or any(type(k) is not str or type(v) is not int or v<0 for k,v in ceilings.items()) or type(p) is not Parameters:
            raise ValueError('ceilings/parameters')
        cmd = dict(expected=expected, events=[asdict(e) for e in events], requests=[asdict(r) for r in requests], ceilings=ceilings, parameters=asdict(p))
        command = canonical(cmd)
        db = self._connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            state, (version, previous), seen = self._verified(db)
            if id in seen:
                old, receipt, original_version = seen[id]
                if old != command:
                    raise ValueError('command ID conflict')
                db.commit()
                return original_version, receipt
            if expected != version:
                raise ValueError('stale season')
            if version >= LIMIT:
                raise ValueError('journal budget')
            _, receipt = self._execute(state, load(command))
            raw = canonical(receipt)
            tag = self._tag(previous,version+1,id,command,raw)
            db.execute('INSERT INTO journal VALUES (?,?,?,?,?)', (version+1,id,command,raw,tag))
            self._advance_head(db, version+1, tag)
            db.commit()
            return version+1, load(raw)
        finally:
            db.close()

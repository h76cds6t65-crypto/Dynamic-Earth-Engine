"""M0-alpha1: local synthetic ledger, not a complete engine."""
import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager

MAX = 2**63 - 1
IDENT = dict(world="river-fixture", branch="main", schema=1,
             frame="local-static", owner="CORE", kind="water", unit="g")
GENESIS = {"A": 70000, "B": 30000}
OWNERS = {"A": "alice", "B": "bob"}
FIELDS = set(IDENT) | {"source", "destination", "amount", "expected_version", "tick", "key"}

class Rejected(ValueError):
    pass

def canonical(x):
    return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False)

def digest(x):
    return hashlib.sha256(canonical(x).encode("utf-8")).hexdigest()

def intent(key="t1", **kw):
    return dict(IDENT, source="A", destination="B", amount=1000,
                expected_version=0, tick=1, key=key) | kw

class World:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None, timeout=5)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("PRAGMA foreign_keys=ON")
        try:
            with self.tx():
                for sql in (
                    "CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY CHECK(id=1), tick INTEGER NOT NULL, version INTEGER NOT NULL, identity TEXT NOT NULL)",
                    "CREATE TABLE IF NOT EXISTS stock (id TEXT PRIMARY KEY, grams INTEGER NOT NULL CHECK(grams>=0))",
                    "CREATE TABLE IF NOT EXISTS events (version INTEGER PRIMARY KEY, actor TEXT NOT NULL, key TEXT NOT NULL, hash TEXT NOT NULL, payload TEXT NOT NULL, receipt TEXT NOT NULL, UNIQUE(actor,key))",
                    "CREATE TABLE IF NOT EXISTS outbox (version INTEGER PRIMARY KEY REFERENCES events(version), receipt TEXT NOT NULL)"
                ):
                    self.db.execute(sql)
                if self.db.execute("SELECT COUNT(*) FROM meta").fetchone()[0] == 0:
                    if any(self.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("stock", "events", "outbox")):
                        raise Rejected("incomplete database")
                    self.db.execute("INSERT INTO meta VALUES (1,0,0,?)", (canonical(IDENT),))
                    self.db.executemany("INSERT INTO stock VALUES (?,?)", GENESIS.items())
                if self.db.execute("SELECT identity FROM meta WHERE id=1").fetchone()[0] != canonical(IDENT):
                    raise Rejected("identity mismatch")
            self.verify()
        except BaseException:
            self.db.close()
            raise

    @contextmanager
    def tx(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def close(self):
        self.db.close()

    def snapshot(self):
        # Consistent read under the single local coordinator contract.
        tick, version = self.db.execute("SELECT tick,version FROM meta WHERE id=1").fetchone()
        return {"tick": tick, "version": version, "stock": dict(self.db.execute("SELECT id,grams FROM stock ORDER BY id"))}

    @staticmethod
    def validate(actor, p):
        if type(actor) is not str or type(p) is not dict or set(p) != FIELDS:
            raise Rejected("invalid envelope")
        if any(type(p[k]) is not type(v) or p[k] != v for k,v in IDENT.items()):
            raise Rejected("identity/owner/unit/schema mismatch")
        if type(p["key"]) is not str or not 0 < len(p["key"]) <= 128:
            raise Rejected("invalid key")
        for k in ("source", "destination"):
            if type(p[k]) is not str or p[k] not in GENESIS:
                raise Rejected("unknown stock")
        if p["source"] == p["destination"] or OWNERS[p["source"]] != actor:
            raise Rejected("unauthorized or self transfer")
        for k in ("amount", "expected_version", "tick"):
            if type(p[k]) is not int or not 0 <= p[k] <= MAX:
                raise Rejected("invalid integer")
        if p["amount"] == 0:
            raise Rejected("zero transfer")

    @staticmethod
    def calculate(actor, p, state):
        World.validate(actor, p)
        if p["expected_version"] != state["version"] or state["version"] >= MAX:
            raise Rejected("stale version or version limit")
        if p["tick"] <= state["tick"]:
            raise Rejected("non-forward time")
        a,b,n = p["source"],p["destination"],p["amount"]
        stock = state["stock"].copy()
        if stock[a] < n:
            raise Rejected("insufficient stock")
        stock[a] -= n
        stock[b] += n
        if sum(stock.values()) != sum(GENESIS.values()) or min(stock.values()) < 0:
            raise Rejected("conservation failure")
        result = {"tick": p["tick"], "version": state["version"]+1, "stock": stock}
        receipt = dict(result, actor=actor, key=p["key"], payload_hash=digest(p), delta={a:-n,b:n})
        return result, receipt

    def transfer(self, actor, p, *, _crash=None):
        self.validate(actor,p)
        h = digest(p)
        with self.tx():
            old = self.db.execute("SELECT hash,receipt FROM events WHERE actor=? AND key=?", (actor,p["key"])).fetchone()
            if old:
                if old[0] != h:
                    raise Rejected("idempotency conflict")
                return json.loads(old[1])
            state, receipt = self.calculate(actor,p,self.snapshot())
            for id_,grams in state["stock"].items():
                self.db.execute("UPDATE stock SET grams=? WHERE id=?", (grams,id_))
            self.db.execute("UPDATE meta SET tick=?,version=? WHERE id=1", (state["tick"],state["version"]))
            self.db.execute("INSERT INTO events VALUES (?,?,?,?,?,?)", (state["version"], actor,p["key"],h,canonical(p),canonical(receipt)))
            self.db.execute("INSERT INTO outbox VALUES (?,?)", (state["version"],canonical(receipt)))
            if _crash == "before":
                os._exit(71)  # test-only process fault injection
        if _crash == "after":
            os._exit(72)
        return receipt

    def verify(self):
        state = {"tick":0,"version":0,"stock":GENESIS.copy()}
        with self.tx():
            for version,actor,key,h,raw,r in self.db.execute("SELECT version,actor,key,hash,payload,receipt FROM events ORDER BY version"):
                p = json.loads(raw)
                state, receipt = self.calculate(actor,p,state)
                if key != p["key"] or h != digest(p) or version != state["version"] or r != canonical(receipt):
                    raise Rejected("journal mismatch")
            if state != self.snapshot():
                raise Rejected("snapshot mismatch")
            if list(self.db.execute("SELECT version,receipt FROM events ORDER BY version")) != list(self.db.execute("SELECT version,receipt FROM outbox ORDER BY version")):
                raise Rejected("outbox mismatch")
        return state

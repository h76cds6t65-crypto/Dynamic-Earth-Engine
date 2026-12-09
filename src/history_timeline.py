"""Privileged bounded schema19 history projection; no mutation or interpolation."""
from bisect import bisect_right
import json
from src import m0_v19 as rt, micro_world_map as maps
from src.m0 import canonical, digest, Rejected

MAX_COMMANDS = 128

def require(ok, reason):
    if not ok:
        raise Rejected(reason)

class Timeline:
    def __init__(self, world):
        # One consistent transaction; use existing runtime, never call execute.
        db = world.db
        require(world.profile == 'natural' and not db.in_transaction, 'natural idle world required')
        db.execute('BEGIN')
        try:
            rows = db.execute('SELECT version,actor,key,payload,receipt,chain FROM journal19 ORDER BY version LIMIT ?', (MAX_COMMANDS+1,)).fetchall()
            require(len(rows) <= MAX_COMMANDS, 'history budget')
            cps = {v:(raw,chain,h) for v,raw,chain,h in db.execute('SELECT version,state,chain,hash FROM checkpoint19')}
            s = rt.genesis(world.profile); chain = rt.ZERO
            states = [canonical(s)]; receipts = [None]; hashes = [digest(s)]; ticks = [s['tick']]
            def check():
                v = s['version']
                if v in cps:
                    require(cps.pop(v) == (canonical(s),chain,digest([s,chain])), 'checkpoint mismatch')
            check()
            for v,actor,key,raw,receipt,stored_chain in rows:
                p = json.loads(raw); s,r = rt.apply(actor,p,s,partition=world.partition)
                chain = digest([chain,actor,p,r])
                require(v == len(states) == s['version'] and key == p['key'] and raw == canonical(p) and receipt == canonical(r) and stored_chain == chain, 'journal mismatch')
                require(s['tick'] >= ticks[-1], 'clock order')
                check(); states.append(canonical(s)); receipts.append(receipt); hashes.append(r['state_hash']); ticks.append(s['tick'])
            require(not cps, 'extra checkpoint')
            require(list(db.execute('SELECT version,receipt FROM outbox19 ORDER BY version')) == [(r[0],r[4]) for r in rows], 'outbox mismatch')
            require(world._row() == (canonical(s),chain,canonical(world.identity)), 'head mismatch')
            self._states=tuple(states); self._receipts=tuple(receipts); self._hashes=tuple(hashes); self._ticks=tuple(ticks)
            self._identity=canonical(world.identity); self.head_chain=chain
        finally:
            db.rollback()  # read transaction, also on failure
    @property
    def count(self): return len(self._states)
    def version_at(self,tick_ns):
        require(type(tick_ns) is int and self._ticks[0] <= tick_ns <= self._ticks[-1], 'tick outside committed history')
        return bisect_right(self._ticks,tick_ns)-1
    def snapshot(self,version):
        require(type(version) is int and 0 <= version < self.count, 'version outside committed history')
        return json.loads(self._states[version])
    def receipt(self,version):
        self.snapshot(version)
        return json.loads(self._receipts[version]) if version else None
    def index(self):
        return [dict(version=i,tick_ns=str(t),state_hash=self._hashes[i],receipt_hash=digest(self.receipt(i)) if i else None) for i,t in enumerate(self._ticks)]
    def view(self,version):
        return maps.project(self.snapshot(version),json.loads(self._identity),self._hashes[version],baseline=self.snapshot(0),baseline_hash=self._hashes[0])
    def at(self,tick_ns):
        return self.view(self.version_at(tick_ns))

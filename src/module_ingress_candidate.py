"""Versioned host-owned schema19 ingress; not a sandbox or production activation."""
import base64, hashlib, json
from dataclasses import dataclass
from src import owner_contract as contract, m0_v19 as native
from src.m0 import canonical, digest, Rejected

PREFIX = 'mi1:'

def _hash(text):
    return base64.urlsafe_b64encode(hashlib.sha256(text.encode('utf-8')).digest()).decode('ascii').rstrip('=')

@dataclass(frozen=True)
class Ticket:
    port: object
    raw: str

class Port:
    def __init__(self, owner):
        self._owner = owner
    def proposal(self, packet):
        # Snapshot at issuance, so later mutation of caller object cannot change proposal.
        try:
            return Ticket(self, canonical(packet))
        except (TypeError, ValueError, OverflowError, RecursionError) as exc:
            raise Rejected('packet encoding') from exc

def prepare(key, version, start, end, entries):
    native.base.label(key)
    if key.startswith(PREFIX): raise Rejected('reserved logical key')
    # Compile first, including strict metadata and payload checks. Stable order by proposal ID.
    cmd = contract.compile_step(key, version, start, end, entries)
    envelope = dict(policy='module-ingress-v1', key=key, version=version, start=start, end=end,
                    submissions=sorted(entries, key=lambda row: row[1]['proposal']['id']))
    prefix = PREFIX + _hash(canonical(key)) + ':'
    proof = _hash(canonical(envelope))
    cmd['key'] = prefix + proof
    return prefix, cmd

class Host:
    """Host-only object. Expose bound ports, not Host/World/DB, to modules."""
    def __init__(self, path):
        self._world = native.World(path)
        self._ports = {owner: Port(owner) for owner in contract.MODULES}
        self._principals = {p: contract.MODULES[owner] for owner,p in self._ports.items()}
    def port(self, owner):
        if type(owner) is not str or owner not in self._ports: raise Rejected('unknown host principal')
        return self._ports[owner]
    def close(self): self._world.close()
    def trusted_execute(self, actor, cmd, generation):
        # No module route to this method; preserve internal core and original replay.
        if type(cmd) is dict and type(cmd.get('key')) is str and cmd['key'].startswith(PREFIX):
            raise Rejected('reserved ingress namespace')
        return self._world.execute(actor, cmd, generation)
    def submit(self, key, version, start, end, tickets, generation):
        if type(tickets) is not list or not 1 <= len(tickets) <= contract.c.MAX_PROPOSALS:
            raise Rejected('ticket budget')
        entries=[]
        for t in tickets:
            if type(t) is not Ticket or type(t.port) is not Port or t.port not in self._principals or type(t.raw) is not str:
                raise Rejected('unbound port or raw command')
            try: packet=json.loads(t.raw)
            except (TypeError,ValueError,RecursionError) as exc: raise Rejected('packet encoding') from exc
            if canonical(packet)!=t.raw: raise Rejected('noncanonical ticket')
            entries.append((self._principals[t.port],packet))
        prefix, cmd=prepare(key,version,start,end,entries)
        return self._commit(prefix,cmd,start,generation)
    def _commit(self,prefix,p,start,generation):
        # Versioned atomic adapter, mirrors native.World.execute transaction with one additional
        # logical key and interval guard. Native apply/replay unchanged, no new DB table.
        w=self._world; actor='coordinator'; native.validate(actor,p,w.profile)
        with native.tx(w.db):
            raw,prev,_=w._row(); prior=json.loads(raw)
            if type(generation) is not int or generation!=prior['generation']: raise Rejected('stale lease')
            old=w.db.execute('SELECT key,payload,receipt FROM journal19 WHERE actor=? AND key>=? AND key<?',(actor,prefix,prefix[:-1]+';')).fetchall()
            if old:
                if len(old)!=1 or old[0][0]!=p['key'] or old[0][1]!=canonical(p): raise Rejected('logical key conflict')
                return json.loads(old[0][2])
            if prior['version']!=p['expected_version'] or prior['tick']!=start: raise Rejected('stale version or interval start')
            s,r=native.apply(actor,p,prior,partition=w.partition)
            h=digest([prev,actor,p,r]); v=s['version']; rr=canonical(r)
            w.db.execute('INSERT INTO journal19 VALUES(?,?,?,?,?,?)',(v,actor,p['key'],canonical(p),rr,h))
            w.db.execute('UPDATE state19 SET state=?,chain=? WHERE id=1',(canonical(s),h))
            w.db.execute('INSERT INTO outbox19(version,receipt) VALUES(?,?)',(v,rr))
        return r

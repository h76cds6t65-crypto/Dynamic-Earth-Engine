"""Trusted-local fixed-bed joint checkpoint; no distributed authority."""
from dataclasses import dataclass
from fractions import Fraction as F
from hashlib import sha256
import json
import os
from src.m0 import canonical, digest
from src.m0_v2 import connect, tx
from src.mixed_mesh_candidate import edge_index
from src.mixed_exchange_candidate import geometry_from_cells
from src.r02_independent_support import stitch
from src.r02_shared_face import prepare, advance_partitioned, audit_partitions


def wire(v):
    if type(v) is F:
        return [hex(v.numerator), hex(v.denominator)]
    if type(v) in (tuple,list):
        return [wire(x) for x in v]
    return v


def unstock(rows):
    x=tuple(tuple(F(int(n,16),int(d,16)) for n,d in row) for row in rows)
    if any(len(row)!=4 or row[0]<0 or row[3]<0 or (not row[0] and any(row[1:])) for row in x) or wire(x)!=rows:
        raise ValueError('stock wire')
    return x


@dataclass(frozen=True)
class Context:
    mesh: object
    plan: object
    bed: tuple
    epoch: int
    seams: tuple
    identity: str


def context(a,b,bed,epoch):
    p,s,d=stitch(a,b);m=geometry_from_cells(p)
    if type(epoch) is not int or epoch<0 or len(bed)!=len(m.keys) or type(bed) is not tuple or any(type(v) is not F for v in bed):
        raise ValueError('epoch/bed')
    plan=prepare(m,tuple(k.split(':')[0] for k in m.keys));ix={e:i for i,e in enumerate(edge_index(p))}
    seams=[]
    for e,k,l in s:
        i=ix[e];u,v=m.faces[i][:2]
        if v is None or {m.keys[u],m.keys[v]}!={k,l}:raise ValueError('seam owner')
        seams.append((i,e,m.keys[u],m.keys[v]))
    seams=tuple(seams)
    identity=digest(['joint-v1',d,plan.topology,plan.owners,wire(bed),epoch,seams])
    return Context(m,plan,bed,epoch,seams,identity)


def genesis(c,x):
    if type(x) is not tuple or len(x)!=len(c.mesh.keys) or any(type(r) is not tuple or len(r)!=4 or any(type(v) is not F for v in r) for r in x):raise ValueError('genesis shape')
    s=wire(x);unstock(s)
    return dict(context=c.identity,epoch=c.epoch,seq=0,start=0,end=0,prior=None,state=s,dt_ns=0,steps=0,receipts=[],seams=[])


def _window(old,dt_ns,steps):
    if type(dt_ns) is not int or type(steps) is not int or dt_ns<=0 or not 1<=steps<=128 or old['end']+dt_ns*steps>=2**63:
        raise ValueError('clock/window')

def evolve(c,old,prior,dt_ns,steps):
    _window(old,dt_ns,steps)
    x=unstock(old['state'])
    y,log=advance_partitioned(c.mesh,x,F(dt_ns,10**9),steps,c.bed,c.plan)
    audit_partitions(c.mesh,log,c.plan)
    return _body(c,old,prior,dt_ns,steps,y,log)


def _body(c,old,prior,dt_ns,steps,y,log):
    """One wire format across the serial solver and the joint worker path."""
    seam_rows=[]
    for k,(_,_,rs,_,_) in enumerate(log):
        t=old['end']+k*dt_ns
        for i,e,u,v in c.seams:
            seam_rows.append(wire((c.identity,c.epoch,t,t+dt_ns,e,u,v,rs[i][2],rs[i][3])))
    return dict(context=c.identity,epoch=c.epoch,seq=old['seq']+1,start=old['end'],end=old['end']+dt_ns*steps,prior=prior,state=wire(y),dt_ns=dt_ns,steps=steps,receipts=wire(log),seams=seam_rows)


class Journal:
    def __init__(self,path,c,x):
        self.c=c;self.initial=genesis(c,x);self.db=connect(path)
        try:
            with tx(self.db):
                self.db.execute('CREATE TABLE IF NOT EXISTS joint(seq INTEGER PRIMARY KEY, pin TEXT NOT NULL, body TEXT NOT NULL)')
                row=self.db.execute('SELECT pin,body FROM joint WHERE seq=0').fetchone()
                expected=(digest(self.initial),canonical(self.initial))
                if row is None:
                    if self.db.execute('SELECT count(*) FROM joint').fetchone()[0]:raise ValueError('missing genesis')
                    self.db.execute('INSERT INTO joint VALUES(0,?,?)',expected)
                elif row!=expected:raise ValueError('genesis/context mismatch')
        except BaseException:
            self.db.close();raise

    def close(self):self.db.close()

    def _read(self, row):
        if row is None:
            raise ValueError('missing checkpoint')
        seq, pin, raw = row
        if type(raw) is not str or sha256(raw.encode()).hexdigest() != pin:
            raise ValueError('checkpoint pin')
        b = json.loads(raw)
        if (type(b) is not dict or type(b.get('seq')) is not int or b['seq'] != seq
                or b.get('context') != self.c.identity or type(b.get('epoch')) is not int
                or b['epoch'] != self.c.epoch or type(b.get('end')) is not int):
            raise ValueError('checkpoint identity')
        return pin, b

    def _opening(self):
        row = self.db.execute('SELECT seq,pin,body FROM joint ORDER BY seq DESC LIMIT 1').fetchone()
        pin, b = self._read(row)
        if canonical(b) != row[2]:
            raise ValueError('noncanonical checkpoint')
        return (self.c.identity, self.c.epoch, b['seq'], b['end'], pin), b, row

    def head(self):
        token, b, _ = self._opening()
        return token, unstock(b['state'])

    def commit(self, expected, dt_ns, steps, *, crash=None, workers=None):
        """Compute on a snapshot. Publish only if the exact head is still current."""
        if crash not in (None, 'before', 'after'):
            raise ValueError('crash control')
        token, old, opening = self._opening()
        if (type(expected) is not tuple or token != expected or
                any(type(a) is not type(b) for a, b in zip(token, expected, strict=True))):
            raise ValueError('stale topology/epoch/clock/head')
        if workers is None:
            body = evolve(self.c, old, token[-1], dt_ns, steps)
        else:
            from src.r02_worker_session import RegionalSession
            if type(workers) is not RegionalSession or workers.context != self.c:
                raise ValueError('session context')
            _window(old, dt_ns, steps)
            y, log = workers.advance(token, unstock(old['state']), dt_ns, steps)
            body = _body(self.c, old, token[-1], dt_ns, steps, y, log)
            if crash is not None:
                # Exit tests must not leave any child processes behind.
                workers.close()
        raw = canonical(body)
        newpin = sha256(raw.encode()).hexdigest()
        result = ((self.c.identity, self.c.epoch, body['seq'], body['end'], newpin),
                  unstock(body['state']))
        with tx(self.db):
            current = self.db.execute(
                'SELECT seq,pin,body FROM joint ORDER BY seq DESC LIMIT 1').fetchone()
            if current != opening:
                raise ValueError('stale topology/epoch/clock/head')
            self.db.execute('INSERT INTO joint VALUES(?,?,?)', (body['seq'], newpin, raw))
            if crash == 'before':
                os._exit(81)
        if crash == 'after':
            os._exit(82)
        return result

    def verify(self):
        # Recompute from the trusted genesis, even for two-process commits.
        self.db.execute('BEGIN')
        try:
            previous = pin = None
            count = 0
            for row in self.db.execute('SELECT seq,pin,body FROM joint ORDER BY seq'):
                p, b = self._read(row)
                expected = (self.initial if previous is None else
                            evolve(self.c, previous, pin, b['dt_ns'], b['steps']))
                # Comparing native objects alone would accept True == 1, 0.0 == 0.
                if canonical(expected) != row[2]:
                    raise ValueError('journal replay mismatch')
                previous, pin = b, p
                count += 1
            if previous is None:
                raise ValueError('empty journal')
            return count, (self.c.identity, self.c.epoch, previous['seq'], previous['end'], pin), unstock(previous['state'])
        finally:
            self.db.rollback()

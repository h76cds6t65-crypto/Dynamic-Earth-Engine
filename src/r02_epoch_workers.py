"""R02-19 isolated trusted-local worker proposals across persisted epochs."""
from dataclasses import dataclass
from src.r02_epoch_ledger import canonical, pin, token
from src.r02_epoch_physics import build
from src.r02_joint_checkpoint import unstock, wire
from src.r02_regional_workers import advance


@dataclass(frozen=True)
class EpochProposal:
    head: tuple
    opening: str
    context: str
    dt_ns: int
    stocks: str
    physical: str
    seams: str


def propose(ledger, expected, dt_ns, workers):
    """Only proposals; no write or persistent worker identity."""
    old = ledger.verify(expected)
    s = old['state']
    if type(dt_ns) is not int or dt_ns <= 0 or old['tick'] + dt_ns >= 2**63:
        raise ValueError('worker clock')
    c = build(canonical([s['patches'], s['bed'], s['epoch']]))
    if c.identity != s['context'] or (c.epoch, s['tick']) != (old['epoch'], old['tick']):
        raise ValueError('worker context')
    if workers is None or set(workers) != set(c.plan.owners):
        raise ValueError('worker coverage')
    opening = pin(s)
    bound = (c.identity, c.epoch, old['seq'], old['tick'], expected[-1])
    (y, log), pids = advance(c, unstock(s['stocks']), dt_ns, 1,
                             start=old['tick'], workers=workers, opening=bound)
    rs = log[0][2]
    seams = [wire((c.identity,c.epoch,old['tick'],old['tick']+dt_ns,e,u,v,rs[i][2],rs[i][3]))
             for i,e,u,v in c.seams]
    return EpochProposal(expected, opening, c.identity, dt_ns, canonical(wire(y)),
                         canonical(wire(log)), canonical(seams)), pids


def commit_proposal(ledger, expected, proposal):
    """One write transaction, full reference replay and independent recompute.

    Proposal provenance is not persisted; original event format stays unchanged.
    Worker output cannot substitute for the coordinator's reference computation.
    """
    if type(proposal) is not EpochProposal or type(proposal.dt_ns) is not int:
        raise ValueError('proposal type')
    ledger.db.execute('BEGIN IMMEDIATE')
    try:
        old = ledger._replay()
        ledger._check(expected, old)
        ledger._check(proposal.head, old)
        s = old['state']
        if proposal.opening != pin(s) or proposal.context != s['context']:
            raise ValueError('proposal opening')
        b = ledger.next(old, 'advance', dict(dt_ns=proposal.dt_ns, opening=proposal.opening))
        r = b['receipt']
        if (proposal.stocks, proposal.physical, proposal.seams) != tuple(map(canonical, (
                b['state']['stocks'], r['physical'], r['seams']))):
            raise ValueError('proposal physics mismatch')
        head = token(b)
        ledger.db.execute('INSERT INTO epoch_events VALUES(?,?,?)', (b['seq'],head[-1],canonical(b)))
        ledger.db.commit()
    except BaseException:
        ledger.db.rollback()
        raise
    return head

"""R02-22 local morph worker proposal, exact coordinator revalidation."""
from dataclasses import dataclass
from fractions import Fraction as F
import os
from src.r02_epoch_ledger import canonical, pin, token
from src.r02_epoch_morph import unpack, state_for, encode
from src.r02_stitched_morph import advance


@dataclass(frozen=True)
class Proposal:
    head: tuple
    opening: str
    context: str
    dt_ns: int
    state: str
    receipt: str


def propose(ledger, expected, dt_ns, workers):
    old=ledger.verify(expected);s=old['state']
    if type(dt_ns) is not int or dt_ns<=0 or dt_ns%2 or old['tick']+dt_ns>=2**63:
        raise ValueError('window clock')
    if workers is None or (s['epoch'],s['tick'])!=(old['epoch'],old['tick']):
        raise ValueError('worker context')
    pair,m,x,b,p,d=unpack(s)
    opening=(s['context'],s['epoch'],old['seq'],old['tick'],expected[-1])
    r,a,pids=advance(pair,m,x,b,p,d,F(dt_ns,2*10**9),tick=s['tick'],workers=workers,epoch=s['epoch'],opening=opening)
    state=state_for(pair,s['epoch'],s['tick']+dt_ns,*r[:3],d)
    receipt=dict(physical=encode(r),audit=a,start=s['tick'],end=s['tick']+dt_ns,epoch=s['epoch'],context=s['context'])
    return Proposal(expected,pin(s),s['context'],dt_ns,canonical(state),canonical(receipt)),pids


def valid_head(h):
    return type(h) is tuple and len(h)==4 and all(type(v) is int for v in h[:3]) and type(h[3]) is str


def commit_proposal(ledger,expected,proposal,*,early=True,crash=None):
    if type(proposal) is not Proposal or type(proposal.dt_ns) is not int or type(early) is not bool or crash not in (None,'before','after'):
        raise ValueError('proposal type')
    # Reject mutually inconsistent caller tokens before expensive replay. Never
    # accept on this basis: even matching forged heads undergo full replay.
    if early and (not valid_head(expected) or not valid_head(proposal.head) or proposal.head!=expected):
        raise ValueError('proposal head mismatch')
    ledger.db.execute('BEGIN IMMEDIATE')
    try:
        old=ledger._replay();ledger._check(expected,old);ledger._check(proposal.head,old)
        s=old['state']
        context=s['context'] if s.get('model')!='r02-25-passive-carbon-v1' else (s['base']['physical'] if s['mode']=='amr' else s['base'])['context']
        if proposal.opening!=pin(s) or proposal.context!=context:
            raise ValueError('proposal opening')
        nxt=ledger.next(old,'advance',dict(dt_ns=proposal.dt_ns,opening=proposal.opening))
        if (proposal.state,proposal.receipt)!=(canonical(nxt['state']),canonical(nxt['receipt'])):
            raise ValueError('proposal physics mismatch')
        h=token(nxt);ledger.db.execute('INSERT INTO epoch_events VALUES(?,?,?)',(nxt['seq'],h[-1],canonical(nxt)))
        if crash=='before':os._exit(81)
        ledger.db.commit()
    except BaseException:
        ledger.db.rollback();raise
    if crash=='after':os._exit(82)
    return h

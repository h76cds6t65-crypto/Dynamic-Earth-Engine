"""M1 shared closed-domain candidate: regional workers + morph + AMR + carbon.

One epoch ledger and full reference replay; no schema21 coastal migration.
"""
from fractions import Fraction as F
from src.r02_epoch_ledger import canonical, pin
from src.r02_epoch_morph import state_for, encode
from src.r02_epoch_morph_workers import Proposal, commit_proposal as commit_checked
from src.r02_carbon_carriers import CarbonModel
from src.r02_stitched_morph import advance


def propose(ledger, expected, dt_ns, workers):
    if type(ledger.model) is not CarbonModel:
        raise ValueError('carbon runtime model')
    old=ledger.verify(expected);s=old['state'];req=dict(opening=pin(s),dt_ns=dt_ns)
    state,full,context,pids=advance_worker(ledger.model,s,old['seq'],old['epoch'],old['tick'],expected[-1],dt_ns,workers)
    return Proposal(expected,pin(s),context,dt_ns,canonical(state),canonical(full)),pids


def advance_worker(model,s,seq,epoch,tick,head,dt_ns,workers):
    """Reuse the same real worker path with an enclosing authoritative head."""
    if type(model) is not CarbonModel:
        raise ValueError('carbon runtime model')
    req=dict(opening=pin(s),dt_ns=dt_ns)
    prepared=model.prepare(s,req)
    mode,base,phys,pair,m,x,b,p,d,c=prepared
    if type(dt_ns) is not int or dt_ns<=0 or dt_ns%2 or tick+dt_ns>=2**63:
        raise ValueError('window clock')
    if workers is None or (phys['epoch'],phys['tick'])!=(epoch,tick):
        raise ValueError('worker context')
    opening=(phys['context'],phys['epoch'],seq,tick,head)
    result,audit,pids=advance(pair,m,x,b,p,d,F(dt_ns,2*10**9),
        tick=phys['tick'],workers=workers,epoch=phys['epoch'],opening=opening,ratio=model.ratio)
    nxt=state_for(pair,phys['epoch'],phys['tick']+dt_ns,*result[:3],d)
    receipt=dict(physical=encode(result),audit=audit,start=phys['tick'],
        end=phys['tick']+dt_ns,epoch=phys['epoch'],context=phys['context'])
    updated=dict(base,physical=nxt) if mode=='amr' else nxt
    state,full=model.finish(s,'advance',updated,receipt,prepared)
    return state,full,phys['context'],pids


def commit_proposal(ledger, expected, proposal, *, crash=None):
    if type(ledger.model) is not CarbonModel:
        raise ValueError('carbon runtime model')
    # Existing single transaction checks both external heads and fully replays
    # the trusted reference model, including carbon receipts, before insertion.
    return commit_checked(ledger,expected,proposal,crash=crash)


def remap(ledger,expected,request):
    if type(ledger.model) is not CarbonModel:
        raise ValueError('carbon runtime model')
    return ledger.commit(expected,'remap',request)

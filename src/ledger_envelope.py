"""Bounded trusted-host abstract ledger transaction (not a physical ledger)."""
from copy import deepcopy
from src import coupling as c
from src.m0 import Rejected, canonical


def stage(s):
    return {k:deepcopy(s[k]) for k in ('stock','boundary','pending','permissions','tick')}


def settle_kernel(s,due,base):
    """Historical scheduled-transfer algorithm; operates on coordinator-private state."""
    effects=[]
    for eid,e in due:
        m=e['move']; result=dict(event_id=eid,tick=e['due'],kind=m['kind'])
        try:
            base.authorize(s,e['actor'],m); stock=s['stock'][m['kind']]; n=m['amount']
            if c.available(s,m['kind'],m['source'],exclude=eid)<n: base.fail('insufficient unreserved stock')
            if stock[m['destination']]>base.MAX-n: base.fail('destination overflow')
        except Rejected as exc: result.update(status='FAILED',reason=str(exc))
        else:
            stock[m['source']]-=n; stock[m['destination']]+=n
            result.update(status='APPLIED',delta={m['source']:-n,m['destination']:n})
        del s['pending'][eid]; effects.append(result)
    return effects


def reference_flux(s,proposals,end,base):
    # Called only after legacy kernel validates shape, ownership and conflict DAG.
    # Reconstruct the canonical layer order, exact amount, reads and receipt from inputs.
    left={p['id']:p for p in proposals}; done=set(); effects=[]
    while left:
        ready=sorted(k for k,p in left.items() if set(p['after'])<=done)
        c.require(bool(ready),'ledger reference dependency')
        for k in ready:
            p=left.pop(k); f=p['flow']; kind=f['kind']; a,b=f['source'],f['destination']; mode=f['mode']
            c.require(all(s['stock'][r['kind']][r['account']]==r['value'] for r in p['reads']),'ledger reference read')
            n,rem=divmod(f['rate']*(end-s['tick']),c.NS)
            c.require(rem==0 and 0<n<=base.MAX,'ledger reference amount')
            delta={}; boundary={}; stock=s['stock'][kind]
            if a:
                c.require(c.available(s,kind,a)>=n,'ledger reference availability'); delta[a]=-n
            if b:delta[b]=n
            for account,change in delta.items():stock[account]=c.integer(stock[account]+change,0,base.MAX)
            if mode!='transfer':
                direction='in' if mode=='input' else 'out'; boundary[direction]=n
                s['boundary'][kind][direction]=c.integer(s['boundary'][kind][direction]+n,0,base.MAX)
            effects.append(dict(proposal_id=k,owner=p['owner'],kind=kind,unit=f['unit'],frame=base.FRAME,start=s['tick'],end=end,mode=mode,rate_g_s=f['rate'],boundary_id=f['boundary'],status='APPLIED',delta=delta,boundary=boundary))
        done.update(ready)
    return effects


def reference_due(s,due,base):
    effects=[]
    for eid,_ in due:
        e=s['pending'][eid]; m=e['move']; k=m['kind']; a,b=m['source'],m['destination']; n=m['amount']
        result=dict(event_id=eid,tick=e['due'],kind=k)
        try:
            base.authorize(s,e['actor'],m)
            if c.available(s,k,a,exclude=eid)<n:raise Rejected('insufficient unreserved stock')
            if s['stock'][k][b]+n>base.MAX:raise Rejected('destination overflow')
        except Rejected as exc:result.update(status='FAILED',reason=str(exc))
        else:
            delta={a:-n,b:n}
            for account,change in delta.items():s['stock'][k][account]+=change
            result.update(status='APPLIED',delta=delta)
        del s['pending'][eid]; effects.append(result)
    return effects


def publish(s,proposals,due,end,base,*,has_proposals,fast=True):
    # Absence is distinct from an explicitly malformed/empty proposal list.
    if fast and not has_proposals and not due:return []
    staged=stage(s); expected=stage(s)
    effects=[]; reference=[]
    if has_proposals:
        effects.extend(c.apply_flux(staged,deepcopy(proposals),end,base.REGISTRY,base.ACCOUNTS,base.FRAME,base.MAX))
        reference.extend(reference_flux(expected,proposals,end,base))
        # Compare before the next stage can erase evidence of a transient mutation.
        c.require(canonical(effects)==canonical(reference) and canonical(staged)==canonical(expected),'ledger proposal stage mismatch')
    # Never pass mutable live pending rows to the staged kernel.
    effects.extend(settle_kernel(staged,[(eid,staged['pending'][eid]) for eid,_ in due],base))
    reference.extend(reference_due(expected,due,base))
    c.require(canonical(effects)==canonical(reference) and canonical(staged)==canonical(expected),'ledger publication mismatch')
    c.verify_boundaries(staged,base.REGISTRY,base.MAX);c.verify_reservations(staged,base.REGISTRY,base.ACCOUNTS,base.MAX)
    for k,r in base.REGISTRY.items():
        row=staged['stock'][k];c.shape(row,base.ACCOUNTS)
        for v in row.values():c.integer(v,0,base.MAX)
        c.require(sum(row.values())==r['total']+staged['boundary'][k]['in']-staged['boundary'][k]['out'],'ledger conservation')
    s.update({k:staged[k] for k in ('stock','boundary','pending')})
    return effects

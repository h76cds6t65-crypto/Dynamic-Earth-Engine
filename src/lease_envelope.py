"""Bounded trusted-host lifecycle publication; not authenticated capability isolation."""
from copy import deepcopy
from src import delegation as d, m0_v18 as base
from src.m0 import canonical


def kernel(s,actor,p):
    op=p['op']; a=p['args']; v=s['version']
    if op=='delegate':
        effects=[d.create(s,actor,a)]; s['version']=v+1
    elif op=='revoke_delegate':
        base.exact(a,('plan_id',)); effects=[d.revoke(s,actor,a['plan_id'])]; s['version']=v+1
    elif op=='rotate':
        owner={k:x for k,x in s.items() if k!='delegations'}
        after,r=base.apply(actor,dict(p,**base.identity(s['profile'])),owner)
        effects=r['effects']; after['delegations']=s['delegations']; s=after
        for key in sorted(s['delegations']):
            if any(row['status']=='PENDING' for row in s['delegations'][key]['actions']):
                effects.append(d.revoke(s,'admin',key))
    else: base.fail('lifecycle op')
    return s,effects


def reference(s,p,*,copy_all=False):
    # Read-only untouched branches; allocate only affected records. No mutation of input.
    q=deepcopy(s) if copy_all else dict(s)
    plans=dict(q['delegations']); q['delegations']=plans
    q['version']=s['version']+1
    op=p['op']; a=p['args']; effects=[]
    if op=='delegate':
        key=a['plan_id']; principal=a['principal']
        plans[key]=dict(principal=principal,village=d.access.OFFICES[principal],created=s['tick'],expires=a['expires'],generation=s['generation'],budget=dict(a['budget']),spent=d.zero(),actions=[dict(due=row['due'],op=row['op'],args=deepcopy(row['args']),status='PENDING',charge=d.zero(),result=None) for row in a['actions']])
        effects=[dict(plan_id=key,status='SCHEDULED')]
    elif op in ('revoke_delegate','rotate'):
        if op=='rotate':
            q['generation']=s['generation']+1
            keys=[key for key in sorted(plans) if any(row['status']=='PENDING' for row in plans[key]['actions'])]
        else: keys=[a['plan_id']]
        for key in keys:
            r=plans[key]; rows=r['actions']; n=sum(row['status']=='PENDING' for row in rows)
            plans[key]=dict(r,actions=[dict(row,status='REVOKED') if row['status']=='PENDING' else row for row in rows])
            effects.append(dict(plan_id=key,status='REVOKED',cancelled=n))
    else: base.fail('lifecycle op')
    return q,effects


def publish(s,actor,p,*,copy_all=False):
    staged,effects=kernel(deepcopy(s),actor,deepcopy(p))
    expected,receipts=reference(s,p,copy_all=copy_all)
    if canonical(staged)!=canonical(expected) or canonical(effects)!=canonical(receipts):
        base.fail('lifecycle publication mismatch')
    d.verify(staged)
    # Only allowed fields are returned; untouched branches are the prior private state.
    return dict(s,**{k:staged[k] for k in ('generation','version','delegations')}),effects

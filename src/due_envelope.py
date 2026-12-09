"""Bounded due delegation publication, trusted local host only.
Reference independently reconstructs orchestration, sharing authority/charge and
owner operation; does not certify the underlying physical/owner algorithm.
"""
from copy import deepcopy
from src import delegation as d, m0_v18 as base
from src.m0 import canonical, Rejected


def reference(s,key,i,*,copy_all=False):
    q=deepcopy(s) if copy_all else dict(s)
    plans=dict(q['delegations']); q['delegations']=plans
    r=deepcopy(plans[key]); plans[key]=r
    a=r['actions'][i]; p,k,op,args=r['principal'],r['village'],a['op'],a['args']
    effect=dict(plan_id=key,index=i,principal=p,op=op,tick=s['tick'])
    def failed(reason):
        a['status']='FAILED'; a['result']=reason
        return q,dict(effect,status='FAILED',reason=reason)
    try:
        d.require(r['generation']==s['generation'] and s['tick']<r['expires'])
        d.authority(s,p,k,op,args); charge=d.charge(s,op,args)
        if any(r['spent'][u]+charge[u]>r['budget'][u] for u in d.UNITS):
            return failed('BUDGET')
        aa=dict(args)
        if op=='build': aa['village']=k
        if op=='offer': aa['seller']=k
        owner={x:v for x,v in q.items() if x!='delegations'}
        after,receipt=base.apply(p,base.command('delegated',q['version'],op,**aa),owner,_owned_grain=True,_owned_trade=True,_owned_land_action=True)
    except Rejected:
        return failed('OWNER_UNAVAILABLE')
    after['version']=s['version']; after['delegations']=plans
    a.update(status='APPLIED',charge=charge,result=receipt['effects'][0]['status'])
    r['spent']={u:r['spent'][u]+charge[u] for u in d.UNITS}
    return after,dict(effect,status='APPLIED',charge=charge,owner_effect=receipt['effects'][0])


def publish(s,rows,*,copy_all=False):
    # Validate post-step due order even when the supplied list is empty.
    expected=d.due_rows(s['delegations'],s['tick'],reference=True)
    if rows!=expected or any(t!=s['tick'] for t,_,_ in expected):
        base.fail('due envelope order mismatch')
    if not rows: return s,[]
    staged=deepcopy(s); effects=[]; receipts=[]
    # Reconstruct before each kernel call, isolate all reference branches from
    # mutable candidate. The prior reference remains untouched by the kernel.
    ref=s
    for _,key,i in rows:
        ref,receipt=reference(ref,key,i,copy_all=copy_all)
        staged,e=d.execute(staged,key,i,owned_grain=True,owned_trade=True,owned_land_action=True)
        if canonical(staged)!=canonical(ref) or canonical(e)!=canonical(receipt):
            base.fail('due envelope publication mismatch')
        effects.append(e); receipts.append(receipt)
    if canonical(effects)!=canonical(receipts):
        base.fail('due envelope batch receipt mismatch')
    d.verify(staged)
    return staged,effects

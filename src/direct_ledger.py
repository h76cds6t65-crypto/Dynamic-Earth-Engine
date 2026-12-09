"""Trusted-host direct ledger command envelope; not authenticated capability isolation."""
from copy import deepcopy
from src import coupling as c, ledger_envelope as ledger
from src.m0 import canonical


def kernel(s,actor,op,a,base):
    v=s['version']; effects=[]
    if op=='schedule':
        if 'reserve' in a: base.exact(a,('event_id','due','priority','move','reserve'))
        else: base.exact(a,('event_id','due','priority','move'))
        reserve=a.get('reserve',False)
        if type(reserve) is not bool: base.fail('reservation type')
        e=base.label(a['event_id']);
        if len(e)>100: base.fail('event label length')
        due=base.tick(a['due']); priority=base.integer(a['priority'],0,100)
        base.authorize(s,actor,a['move'])
        if due<=s['tick']: base.fail('past or same tick')
        # Event identity includes monotonically increasing schedule version, not reused display label.
        eid=f'{v+1}:{e}'
        if len(s['pending'])>=base.MAX_PENDING: base.fail('pending budget')
        m=a['move']
        if reserve and base.available(s,m['kind'],m['source'])<m['amount']: base.fail('insufficient unreserved stock')
        s['pending'][eid]=dict(actor=actor,due=due,priority=priority,seq=v+1,move=m,reserved=reserve)
        effects.append(dict(event_id=eid,status='SCHEDULED'))
    elif op=='cancel':
        base.exact(a,('event_id',)); eid=base.label(a['event_id']); e=s['pending'].get(eid)
        if not e or (actor!=e['actor'] and actor!='admin'): base.fail('cancel authorization or missing')
        del s['pending'][eid]; effects.append(dict(event_id=eid,status='CANCELLED'))
    elif op=='permission':
        base.exact(a,('subject','kind','allow'))
        if actor!='admin': base.fail('admin required')
        base.label(a['subject']); base.label(a['kind'])
        if a['subject'] not in s['permissions'] or a['kind'] not in base.REGISTRY or type(a['allow']) is not bool: base.fail('permission arguments')
        kinds=set(s['permissions'][a['subject']]); (kinds.add if a['allow'] else kinds.discard)(a['kind']); s['permissions'][a['subject']]=sorted(kinds)
    else:base.fail('unknown direct ledger op')
    return effects


def stage(s):
    return dict(ledger.stage(s),version=s['version'])


def reference(s,actor,op,a,*,copy_all=False):
    # Existing rows are read-only in this reference. The kernel receives a deep copy.
    # Only the two allowed maps are replaced; changed nested rows are freshly allocated.
    q=stage(s) if copy_all else dict((k,s[k]) for k in ('stock','boundary','pending','permissions','tick','version'))
    q['pending']=dict(q['pending']);q['permissions']=dict(q['permissions'])
    if op=='schedule':
        seq=s['version']+1; eid=f"{seq}:{a['event_id']}"
        q['pending'][eid]={'actor':actor,'due':a['due'],'priority':a['priority'],'seq':seq,'move':deepcopy(a['move']),'reserved':a.get('reserve',False)}
        effects=[{'event_id':eid,'status':'SCHEDULED'}]
    elif op=='cancel':
        eid=a['event_id'];del q['pending'][eid];effects=[{'event_id':eid,'status':'CANCELLED'}]
    elif op=='permission':
        who=a['subject']; kind=a['kind']; old=q['permissions'][who]
        q['permissions'][who]=sorted(set(old+[kind])) if a['allow'] else [x for x in old if x!=kind]
        effects=[]
    else:raise AssertionError('unknown direct ledger op')
    return q,effects


def publish(s,actor,op,a,base,*,copy_all=False):
    staged=stage(s)
    effects=kernel(staged,actor,op,deepcopy(a),base)
    expected,receipts=reference(s,actor,op,a,copy_all=copy_all)
    c.require(canonical(staged)==canonical(expected) and canonical(effects)==canonical(receipts),'direct ledger publication mismatch')
    c.require(len(staged['pending'])<=base.MAX_PENDING,'pending budget')
    c.verify_reservations(staged,base.REGISTRY,base.ACCOUNTS,base.MAX)
    # No stock, boundary, version or clock publication here.
    s.update({k:staged[k] for k in ('pending','permissions')})
    return effects

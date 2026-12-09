"""Finite confirmed in-world delegation. Trusted host only; not external actions."""
from src import m0_v18 as base, player_access as access, player_intents as pi, player_roles as roles, road_land as land
from src.m0 import Rejected
CYCLE=250_000_000
LIMIT=32
OPS=('build','offer','accept','dispatch')
UNITS=('material_g','grain_offer_g','tokens','cargo_g','work_slots')

def fail(): raise Rejected('delegation unavailable')
def require(ok):
    if not ok: fail()
def zero(): return dict.fromkeys(UNITS,0)
def member(s,principal):
    if type(principal) is not str or principal not in access.OFFICES:return None
    return access._member(s,roles.Session(principal,'person'))
def budget(b):
    require(type(b) is dict and set(b)==set(UNITS))
    require(all(type(n) is int and 0<=n<=100 for n in b.values()))
def terms(op,a):
    require(type(op) is str and op in OPS and type(a) is dict and set(a)==set(pi.FIELDS[op]))
    for f,v in a.items():
        require(type(v) is int and 1<=v<=10**12 if f in ('grain_g','price','expiry') else access._id(v))
def authority(s,p,k,op,a):
    require(member(s,p)==k==access.OFFICES.get(p))
    if op=='build':require(s['land']['parcels'].get(a['plot'],[])[:2]==[k,'vacant'])
    elif op=='offer':require(a['buyer'] in access.OFFICES.values() and a['buyer']!=k)
    else:
        r=s['trade']['contracts'].get(a['contract_id']);require(r is not None and r['buyer' if op=='accept' else 'seller']==k)
def charge(s,op,a):
    q=zero()
    if op=='build':
        require(a['kind'] in land.RECIPES);q['material_g'],q['work_slots'],_=land.RECIPES[a['kind']]
    elif op=='offer':q['grain_offer_g']=a['grain_g']
    elif op=='accept':q['tokens']=s['trade']['contracts'][a['contract_id']]['price']
    elif op=='dispatch':q['cargo_g']=s['trade']['contracts'][a['contract_id']]['grain_g'];q['work_slots']=1
    return q

def create(s,actor,a):
    require(actor=='admin' and s['profile']=='civil')
    base.exact(a,('plan_id','principal','expires','budget','actions'))
    key,p,e,b,actions=(a[x] for x in ('plan_id','principal','expires','budget','actions'))
    require(access._id(key) and key not in s['delegations'] and len(s['delegations'])<LIMIT)
    k=member(s,p);require(k is not None and k==access.OFFICES.get(p));budget(b)
    now=s['tick'];require(type(e) is int and now<e<=now+5*CYCLE)
    require(type(actions) is list and 1<=len(actions)<=4)
    rows=[]
    for row in actions:
        base.exact(row,('due','op','args'));d,op,args=(row[x] for x in ('due','op','args'))
        require(type(d) is int and now<d<e and d<=now+4*CYCLE and d%CYCLE==0)
        terms(op,args);authority(s,p,k,op,args)
        rows.append(dict(due=d,op=op,args=dict(args),status='PENDING',charge=zero(),result=None))
    s['delegations'][key]=dict(principal=p,village=k,created=now,expires=e,generation=s['generation'],budget=dict(b),spent=zero(),actions=rows)
    return dict(plan_id=key,status='SCHEDULED')

def revoke(s,actor,key):
    require(access._id(key));r=s['delegations'].get(key)
    require(r is not None and (actor=='admin' or (actor==r['principal'] and member(s,actor)==r['village'])))
    n=0
    for a in r['actions']:
        if a['status']=='PENDING':a['status']='REVOKED';n+=1
    return dict(plan_id=key,status='REVOKED',cancelled=n)

def due_rows(plans,end,reference=False):
    rows=((a['due'],k,i) for k,r in plans.items() for i,a in enumerate(r['actions']) if a['status']=='PENDING')
    if reference:return [x for x in sorted(rows) if x[0]<=end]
    return sorted(x for x in rows if x[0]<=end)

def execute(s,key,i,*,owned_grain=False,owned_trade=False,owned_land_action=False):
    r=s['delegations'][key];a=r['actions'][i];p,k,op,args=r['principal'],r['village'],a['op'],a['args']
    effect=dict(plan_id=key,index=i,principal=p,op=op,tick=s['tick'])
    try:
        require(r['generation']==s['generation'] and s['tick']<r['expires']);authority(s,p,k,op,args)
        q=charge(s,op,args)
        if any(r['spent'][u]+q[u]>r['budget'][u] for u in UNITS):
            a['status']='FAILED';a['result']='BUDGET';return s,dict(effect,status='FAILED',reason='BUDGET')
        # Reuse authoritative operation; candidate is a copy, no partial mutation on rejection.
        owner={x:v for x,v in s.items() if x!='delegations'}; aa=dict(args)
        if op=='build':aa['village']=k
        if op=='offer':aa['seller']=k
        after,receipt=base.apply(p,base.command('delegated',owner['version'],op,**aa),owner,_owned_grain=owned_grain,_owned_trade=owned_trade,_owned_land_action=owned_land_action)
    except Rejected:
        a['status']='FAILED';a['result']='OWNER_UNAVAILABLE';return s,dict(effect,status='FAILED',reason='OWNER_UNAVAILABLE')
    # Internal application is part of the current outer step, not a second journal event.
    after['version']=s['version'];after['delegations']=s['delegations']
    a['status']='APPLIED';a['charge']=q;a['result']=receipt['effects'][0]['status']
    for u in UNITS:r['spent'][u]+=q[u]
    return after,dict(effect,status='APPLIED',charge=q,owner_effect=receipt['effects'][0])

def verify(s):
    plans=s['delegations'];require(type(plans) is dict and len(plans)<=LIMIT)
    require(s['profile']=='civil' or not plans)
    for k,r in plans.items():
        require(access._id(k));base.exact(r,('principal','village','created','expires','generation','budget','spent','actions'))
        require(r['principal'] in access.OFFICES and access.OFFICES[r['principal']]==r['village'])
        require(type(r['created']) is int and 0<=r['created']<=s['tick'] and type(r['expires']) is int and r['created']<r['expires']<=r['created']+5*CYCLE)
        require(type(r['generation']) is int and 1<=r['generation']<=s['generation']);budget(r['budget']);budget(r['spent'])
        require(type(r['actions']) is list and 1<=len(r['actions'])<=4);tot=zero()
        for a in r['actions']:
            base.exact(a,('due','op','args','status','charge','result'));terms(a['op'],a['args']);budget(a['charge'])
            require(type(a['due']) is int and r['created']<a['due']<r['expires'] and a['due']<=r['created']+4*CYCLE and a['due']%CYCLE==0)
            st=a['status'];require(st in ('PENDING','REVOKED','FAILED','APPLIED'))
            if st=='PENDING':require(a['due']>s['tick'] and r['generation']==s['generation'] and a['result'] is None)
            if st=='REVOKED':require(a['result'] is None)
            if st=='FAILED':require(a['due']<=s['tick'] and a['result'] in ('BUDGET','OWNER_UNAVAILABLE'))
            if st=='APPLIED':require(a['due']<=s['tick'] and a['result']==dict(build='ACTIVE',offer='OFFERED',accept='ACCEPTED',dispatch='IN_TRANSIT')[a['op']])
            else:require(a['charge']==zero())
            for u in UNITS:tot[u]+=a['charge'][u]
        require(tot==r['spent'] and all(tot[u]<=r['budget'][u] for u in UNITS))

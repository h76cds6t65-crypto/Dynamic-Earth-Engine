"""M3a-03 trusted local intent gateway. No network or persistent office."""
from collections import OrderedDict
from dataclasses import dataclass
import json, os, threading
from src import m0_v18 as rt, player_access as access
from src.m0 import Rejected, canonical, digest
from src.m0_v2 import tx

PREFIX='player:'
LIMIT=16
FIELDS={'build':('project_id','plot','kind'), 'cancel_build':('project_id',),
        'offer':('contract_id','buyer','grain_g','price','expiry'),
        'accept':('contract_id',),'withdraw':('contract_id',),'dispatch':('contract_id',)}

def deny(): return access.public_denial()
def unavailable(): raise Rejected('action unavailable')

class World(rt.World):
    """One owner transaction writer, same schema, apply and replay as v18."""
    def _persist(self,actor,p,prior,prev,crash=None):
        s,r=rt.apply(actor,p,prior);h=digest([prev,actor,p,r]);v=s['version'];rr=canonical(r)
        self.db.execute('INSERT INTO journal18 VALUES(?,?,?,?,?,?)',(v,actor,p['key'],canonical(p),rr,h))
        self.db.execute('UPDATE state18 SET state=?,chain=? WHERE id=1',(canonical(s),h))
        self.db.execute('INSERT INTO outbox18(version,receipt) VALUES(?,?)',(v,rr))
        if crash=='before':os._exit(81)
        return s,r
    def _old(self,actor,key):
        row=self.db.execute('SELECT payload,receipt FROM journal18 WHERE actor=? AND key=?',(actor,key)).fetchone()
        return tuple(map(json.loads,row)) if row else None
    def execute(self,actor,p,generation,*,_crash=None):
        rt.validate(actor,p,self.profile)
        if p['key'].startswith(PREFIX):unavailable()
        with tx(self.db):
            raw,prev,_=self._row();prior=json.loads(raw)
            if type(generation) is not int or generation!=prior['generation']:rt.fail('stale lease')
            old=self._old(actor,p['key'])
            if old:
                if canonical(old[0])!=canonical(p):rt.fail('idempotency conflict')
                return old[1]
            _,r=self._persist(actor,p,prior,prev,_crash)
        if _crash=='after':os._exit(82)
        return r

def target_allowed(s,session,g,authority,op,target):
    if type(op) is not str or op not in FIELDS or not access._id(target) or not authority._valid(s,session,g):return False
    k=g.village
    if op=='build':return s['land']['parcels'].get(target,[])[:2]==[k,'vacant']
    if op=='offer':return target in access.OFFICES.values() and target!=k
    if op=='cancel_build':
        r=s['land']['projects'].get(target);return r is not None and r['village']==k
    r=s['trade']['contracts'].get(target)
    if r is None:return False
    if op=='accept':return r['buyer']==k
    if op=='dispatch':return r['seller']==k
    return k in (r['seller'],r['buyer'])

def translate(s,session,g,authority,key,op,args):
    if not access._id(key) or type(op) is not str or op not in FIELDS or type(args) is not dict or set(args)!=set(FIELDS[op]):unavailable()
    for f,v in args.items():
        if f in ('grain_g','price','expiry'):
            if type(v) is not int or not 1<=v<=10**12:unavailable()
        elif not access._id(v):unavailable()
    target=args['plot'] if op=='build' else args['buyer'] if op=='offer' else args.get('project_id',args.get('contract_id'))
    if not target_allowed(s,session,g,authority,op,target):unavailable()
    a=dict(args)
    if op=='build':a['village']=g.village
    if op=='offer':a['seller']=g.village
    return rt.command(PREFIX+key,s['version'],op,**a)

def _public(s,session,p,r):
    kind='project' if p['op'] in ('build','cancel_build') else 'contract';field=kind+'_id';obj=p['args'][field]
    effects=r['effects']
    if access.detail(s,session,kind,obj) is None or len(effects)!=1 or effects[0].get(field)!=obj:unavailable()
    return {'key':p['key'][len(PREFIX):],'op':p['op'],'object_id':obj,'tick_ns':r['tick'],'status':effects[0]['status']}

@dataclass(frozen=True,slots=True,repr=False,eq=False)
class _Ticket:
    principal:str
    grant:object
    payload:str

class Gateway:
    """Trusted single local host. Tickets are never serialized to clients."""
    def __init__(self,world):
        if type(world) is not World:unavailable()
        self.world=world;self._authority=access.Authority(world);self._lock=threading.RLock()
        self._tickets={p:OrderedDict() for p in access.OFFICES}
    def issue(self,session,office='local-operator'):
        with self._lock:
            g=self._authority.issue(session,office);self._tickets[g.principal].clear();return g
    def revoke(self,principal):
        with self._lock:
            self._authority.revoke(principal);self._tickets[principal].clear()
    def _resolve(self,s,session,g,key,op,args):
        p=translate(s,session,g,self._authority,key,op,args)
        old=self.world._old(session.principal,p['key'])
        if old:
            p['expected_version']=old[0]['expected_version']
            if canonical(p)!=canonical(old[0]):unavailable()
        return p,old
    def preview(self,session,g,key,op,args):
        try:
            with self._lock:
                with tx(self.world.db):
                    s=json.loads(self.world._row()[0]);p,old=self._resolve(s,session,g,key,op,args)
                    if old:_public(s,session,p,old[1])
                    else:
                        after,r=rt.apply(session.principal,p,s);_public(after,session,p,r)
                t=_Ticket(session.principal,g,canonical(p));q=self._tickets[session.principal]
                q.pop(p['key'],None);q[p['key']]=t
                if len(q)>LIMIT:q.popitem(last=False)
                return {'status':'READY'},t
        except Rejected:return deny(),None
    def submit(self,session,g,t,*,_crash=None):
        try:
            with self._lock:
                if type(t) is not _Ticket or type(session) is not access.roles.Session or t.principal!=session.principal or t.grant is not g:unavailable()
                p=json.loads(t.payload);q=self._tickets.get(session.principal,{})
                if q.get(p['key']) is not t:unavailable()
                with tx(self.world.db):
                    raw,prev,_=self.world._row();s=json.loads(raw)
                    # Re-derive owner args from the grant; never trust client actor/village.
                    a={f:p['args'][f] for f in FIELDS[p['op']]}
                    now,old=self._resolve(s,session,g,p['key'][len(PREFIX):],p['op'],a)
                    if old:
                        if canonical(now)!=canonical(p):unavailable()
                        out=_public(s,session,p,old[1])
                    else:
                        if canonical(now)!=canonical(p):unavailable()
                        after,r=self.world._persist(session.principal,p,s,prev,_crash)
                        out=_public(after,session,p,r)
                if _crash=='after':os._exit(82)
                return out
        except Rejected:return deny()

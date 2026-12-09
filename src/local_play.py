"""M3a-05 local text adapter. Trusted host, single thread, no network.
The only durable writer is schema19 World.execute. Host and player API roles
are conceptual boundaries, not authentication of callers in the same process.
"""
from dataclasses import dataclass
from copy import deepcopy
from collections import OrderedDict
from src import m0_v19 as rt, player_roles as roles, player_access as access, player_intents as pi, delegation as d, road_logistics as trade, road_natural as natural, road_land as land
from src.m0 import Rejected, canonical

MAX_STEPS=32
PREFIX='ui05:'
def deny(): return access.public_denial()
def require(ok):
    if not ok: raise Rejected('action unavailable')

@dataclass(frozen=True,eq=False,slots=True,repr=False)
class Ticket:
    payload:str
    actor:str
    principal:str
    grant:object

# One text map, unknown != zero. No raw grid access in renderer.
def map_text(view,*,reference=False):
    rows=view['cells']; lookup={r['id']:r for r in rows} if not reference else None
    lines=['    '+' '.join(str(i) for i in range(10))]
    for y in range(10):
        line=[]
        for x in range(10):
            k=f'r{y}c{x}'
            r=next((r for r in rows if r['id']==k),None) if reference else lookup.get(k)
            line.append('?' if r is None else '~' if r['ocean'] else {'farm':'F','house':'H','vacant':'.','road':'R','unregistered':'-' }[r['use']])
        lines.append(f'{y:2}  '+' '.join(line))
    return '\n'.join(lines+['? unknown; ~ sea; F farm; H house; R road; . vacant; - unregistered'])

def visible_plan(s,session,key):
    k=access._member(s,session);p=s['delegations'].get(key)
    if k is None or p is None or p['principal']!=session.principal or p['village']!=k:return None
    return {f:deepcopy(p[f]) for f in ('created','expires','budget','spent','actions')}

def next_boundary(s,end):
    now=s['tick']; require(type(end) is int and end>now)
    cfg=s['natural']['config']; cap=natural.cached_geometry(cfg['rows'],cfg['cols'],cfg['side_mm'])[-1]
    limits=[end,now+min(d.CYCLE,cap)]
    if s['profile']=='civil':
        limits.append(s['civil']['next_tick']);limits.extend(e['due'] for e in s['pending'].values())
        limits.extend(r['expiry'] if r['status'] in trade.LIVE else r['due'] for r in s['trade']['contracts'].values() if r['status'] in trade.LIVE or r['status'] in trade.TRANSIT)
        limits.extend(a['due'] for r in s['delegations'].values() for a in r['actions'] if a['status']=='PENDING')
    result=min(limits);require(result>now);return result

class LocalHost:
    def __init__(self,world):
        require(type(world) is rt.World);self.world=world;self.session=roles.Session('observer');self._authority=access.Authority(world);self._grant=None;self._tickets=OrderedDict()
    def select(self,principal):
        # Explicit trusted host selection, not a player-facing impersonation API.
        candidate=roles.Session(principal,'observer' if principal=='observer' else 'person','village')
        roles.view(self.world.snapshot(),candidate)
        if self.session.principal in access.OFFICES:self._authority.revoke(self.session.principal)
        self.session=candidate;self._grant=None;self._tickets.clear();return self.look()
    def scope(self,scope):
        self.session=self.session.select(scope=scope);return self.look()
    def mode(self,mode):
        candidate=self.session.select(mode=mode);roles.view(self.world.snapshot(),candidate)
        if mode!=self.session.mode:
            if self.session.principal in access.OFFICES:self._authority.revoke(self.session.principal)
            self._grant=None;self._tickets.clear()
        self.session=candidate;return self.look()
    def grant(self):
        self._grant=self._authority.issue(self.session,'local-operator');self._tickets.clear();return {'status':'AUTHORIZED','expires_ns':self._grant.expires}
    def revoke_grant(self):
        self._authority.revoke(self.session.principal);self._grant=None;self._tickets.clear()
    def look(self):
        s=self.world.snapshot();session=self.session;v=roles.view(s,session);k=access._member(s,session)
        v.update(can_submit_intents=self._authority._valid(s,session,self._grant),projects={},contracts={},plans={},authority_targets={},village_resources=None)
        if v['can_submit_intents']:
            v['authority_targets']=self._authority._targets(s,session,self._grant)
            v['village_resources']=dict(land.summary(s['land'],s['natural']['sea'])[k],grain_g=s['civil']['villages'][k]['grain_g'],tokens=s['trade']['tokens'][k])
        if k is not None:
            for id,r in s['land']['projects'].items():
                if (item:=access._project(r,k)) is not None:v['projects'][id]=item
            for id,r in s['trade']['contracts'].items():
                if (item:=access._contract(r,k)) is not None:v['contracts'][id]=item
            v['plans']={id:p for id in s['delegations'] if (p:=visible_plan(s,session,id)) is not None}
        v['map']=map_text(v);return v
    def _old(self,actor,key):
        row=self.world.db.execute('SELECT payload,receipt FROM journal19 WHERE actor=? AND key=?',(actor,key)).fetchone()
        if row:
            import json
            return tuple(map(json.loads,row))
        return None
    def _resolve(self,s,key,op,args):
        require(access._id(key) and type(op) is str and type(args) is dict)
        session=self.session;g=self._grant;require(self._authority._valid(s,session,g))
        principal=session.principal;actor=principal
        if op in pi.FIELDS:
            owner=pi.translate(s,session,g,self._authority,key,op,args);args=owner['args']
        elif op=='delegate':
            require(set(args)=={'plan_id','expires','budget','actions'});args=dict(args,principal=principal);actor='admin'
        elif op=='revoke_delegate':
            require(set(args)=={'plan_id'} and access._id(args['plan_id']) and visible_plan(s,session,args['plan_id']) is not None)
        else:require(False)
        p=rt.command(PREFIX+principal+':'+key,s['version'],op,**args)
        old=self._old(actor,p['key'])
        require(self._old('admin' if actor==principal else principal,p['key']) is None)
        if old:
            p['expected_version']=old[0]['expected_version'];require(canonical(p)==canonical(old[0]))
        return actor,p,old
    def _public(self,s,actor,p,r):
        op=p['op'];key=p['key'].split(':',2)[2]
        if op in ('delegate','revoke_delegate'):
            obj=p['args']['plan_id'];require(visible_plan(s,self.session,obj) is not None)
            require(len(r['effects'])==1 and r['effects'][0].get('plan_id')==obj)
            return {'key':key,'op':op,'object_id':obj,'tick_ns':r['tick'],'status':r['effects'][0]['status']}
        # Existing sanitized projection; change only envelope for its legacy prefix parser.
        return pi._public(s,self.session,dict(p,key=pi.PREFIX+key),r)
    def preview(self,key,op,args):
        try:
            s=self.world.snapshot();actor,p,old=self._resolve(s,key,op,args)
            if old:self._public(s,actor,p,old[1])
            else:
                after,r=rt.apply(actor,p,s);self._public(after,actor,p,r)
            t=Ticket(canonical(p),actor,self.session.principal,self._grant);self._tickets[key]=t;self._tickets.move_to_end(key)
            if len(self._tickets)>pi.LIMIT:self._tickets.popitem(last=False)
            return {'status':'READY'},t
        except Rejected:return deny(),None
    def confirm(self,t):
        import json
        try:
            require(type(t) is Ticket and t.principal==self.session.principal and t.grant is self._grant)
            p=json.loads(t.payload);key=p['key'].split(':',2)[2];require(self._tickets.get(key) is t)
            a=dict(p['args']);op=p['op']
            if op=='build':a.pop('village')
            if op=='offer':a.pop('seller')
            if op=='delegate':a.pop('principal')
            s=self.world.snapshot();actor,now,old=self._resolve(s,key,op,a)
            require(actor==t.actor and canonical(now)==t.payload)
            # Preflight projection before commit; owner validates again and CAS protects new writes.
            if old:self._public(s,actor,p,old[1])
            else:
                after,r=rt.apply(actor,p,s);self._public(after,actor,p,r)
            r=self.world.execute(actor,p,s['generation']);return self._public(self.world.snapshot(),actor,p,r)
        except Rejected:return deny()
    def receipt(self,key):
        try:
            s=self.world.snapshot();require(access._id(key) and access._member(s,self.session) is not None)
            journalkey=PREFIX+self.session.principal+':'+key
            for actor in (self.session.principal,'admin'):
                old=self._old(actor,journalkey)
                if old:return self._public(s,actor,*old)
            return None
        except Rejected:return None
    def advance(self,end):
        """Explicit host clock command; no player grants required or inferred."""
        s=self.world.snapshot();require(type(end) is int and s['tick']<end<=10**12)
        count=0
        while s['tick']<end and count<MAX_STEPS:
            to=next_boundary(s,end)
            try:self.world.execute('coordinator',rt.command(PREFIX+'clock:'+str(s['version']),s['version'],'step',profile=s['profile'],to=to),s['generation'])
            except Rejected:return {'status':'BLOCKED','tick_ns':self.world.snapshot()['tick']}
            s=self.world.snapshot();count+=1
        return {'status':'REACHED' if s['tick']==end else 'PARTIAL','tick_ns':s['tick']}

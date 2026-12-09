"""M3a-02 trusted local authority/knowledge adapter. No mutation or authentication."""
from dataclasses import dataclass
import json
from src import player_roles as roles, road_land as land, road_logistics as trade
from src.m0 import Rejected
from src.m0_v2 import tx

WINDOW=250_000_000
OFFICES={'alice':'A','bob':'B'}
PROJECT_FIELDS=('village','plot','kind','status','work','created','finished','expiry')
CONTRACT_FIELDS=('seller','buyer','grain_g','price','expiry','status','depart','due')
OPS=('build','cancel_build','offer','accept','withdraw','dispatch')

def _id(x): return type(x) is str and 0<len(x)<=80

def _member(s,session):
    try: identity=roles._identity(s,session)
    except Rejected: return None
    return identity[0] if identity is not None else None

def _project(r,k):
    return {f:r[f] for f in PROJECT_FIELDS} if r is not None and r['village']==k else None

def _contract(r,k):
    return {f:r[f] for f in CONTRACT_FIELDS} if r is not None and k in (r['seller'],r['buyer']) else None

def detail(s,session,kind,key,*,reference=False):
    k=_member(s,session)
    if k is None or not _id(key) or type(kind) is not str or kind not in ('project','contract'):return None
    if kind=='project': rows=s['land']['projects']; project=_project
    else: rows=s['trade']['contracts']; project=_contract
    if reference:
        return {i:v for i,r in rows.items() if (v:=project(r,k)) is not None}.get(key)
    return project(rows.get(key),k)

@dataclass(frozen=True,slots=True)
class Grant:
    principal:str
    village:str
    epoch:int
    generation:int
    start:int
    expires:int
    binding:object

class Authority:
    """Trusted host object bound to one open World instance. No client supplied grants."""
    def __init__(self,world):
        self.world=world;self._binding=object();self._epochs=dict.fromkeys(OFFICES,0);self._issued={}
    def issue(self,session,office):
        s=self.world.snapshot();k=_member(s,session)
        if k is None or type(office) is not str or office!='local-operator' or OFFICES.get(session.principal)!=k:
            raise Rejected('action unavailable')
        self._epochs[session.principal]+=1
        g=Grant(session.principal,k,self._epochs[session.principal],s['generation'],s['tick'],s['tick']+WINDOW,self._binding)
        self._issued[session.principal]=g;return g
    def revoke(self,principal):
        if type(principal) is not str or principal not in OFFICES:raise Rejected('action unavailable')
        self._epochs[principal]+=1;self._issued.pop(principal,None)
    def _valid(self,s,session,g):
        k=_member(s,session)
        return (k is not None and type(g) is Grant and self._issued.get(session.principal) is g
                and g.binding is self._binding and g.principal==session.principal and g.village==k==OFFICES.get(session.principal)
                and g.epoch==self._epochs[session.principal] and g.generation==s['generation'] and g.start<=s['tick']<g.expires)
    def _targets(self,s,session,g):
        if not self._valid(s,session,g):return {}
        k=g.village
        ps=s['land']['projects'];cs=s['trade']['contracts']
        return {'build':sorted(p for p,r in s['land']['parcels'].items() if r[:2]==[k,'vacant']),
                'cancel_build':sorted(p for p,r in ps.items() if r['village']==k),
                'offer':sorted(v for v in OFFICES.values() if v!=k),
                'accept':sorted(c for c,r in cs.items() if r['buyer']==k),
                'withdraw':sorted(c for c,r in cs.items() if k in (r['seller'],r['buyer'])),
                'dispatch':sorted(c for c,r in cs.items() if r['seller']==k)}
    def capabilities(self,session,g=None):
        s=self.world.snapshot();targets=self._targets(s,session,g)
        return {'office':'local-operator' if targets else None,'authority_targets':targets,'can_submit_intents':False}
    def permits(self,session,g,op,target):
        if type(op) is not str or op not in OPS or not _id(target):return False
        return target in self._targets(self.world.snapshot(),session,g).get(op,())
    def object(self,session,kind,key):return detail(self.world.snapshot(),session,kind,key)
    def receipt(self,session,key):
        if type(key) is not str or not 0<len(key)<=128:return None
        with tx(self.world.db):
            s=json.loads(self.world._row()[0]);k=_member(s,session)
            if k is None:return None
            row=self.world.db.execute('SELECT payload,receipt FROM journal18 WHERE actor=? AND key=?',(session.principal,key)).fetchone()
            if row is None:return None
            p,r=map(json.loads,row);op=p['op']
            if op not in OPS:return None
            kind='project' if op in ('build','cancel_build') else 'contract';field=kind+'_id';obj=p['args'].get(field)
            if detail(s,session,kind,obj) is None:return None
            effects=r['effects']
            if len(effects)!=1 or effects[0].get(field)!=obj:return None
            return {'key':key,'op':op,'object_id':obj,'tick_ns':r['tick'],'status':effects[0]['status']}

def public_denial():return {'status':'UNAVAILABLE'}

"""G01/G03 bounded local read-only role projection, not authentication or authority."""
from dataclasses import dataclass
from src.m0 import Rejected
from src import health, world_projection

SCOPES=('personal','village','overview')
PRINCIPALS=('alice','bob','observer')
MODES=('person','observer')

@dataclass(frozen=True, slots=True)
class Session:
    # Trusted host binds principal; never accept this as a network credential.
    principal: str
    mode: str='observer'
    scope: str='personal'
    def __post_init__(self):
        if (type(self.principal) is not str or self.principal not in PRINCIPALS
            or type(self.mode) is not str or self.mode not in MODES
            or type(self.scope) is not str or self.scope not in SCOPES
            or (self.principal=='observer' and self.mode!='observer')):
            raise Rejected('unsupported role or scope')
    def select(self, *, mode=None, scope=None):
        return Session(self.principal,self.mode if mode is None else mode,
                       self.scope if scope is None else scope)

def _identity(snapshot, session):
    if type(session) is not Session: raise Rejected('trusted session required')
    if snapshot['profile'] not in ('civil','natural'): raise Rejected('unsupported profile')
    if session.mode=='observer': return None
    if snapshot['profile']!='civil': raise Rejected('person unavailable')
    found=[(k,v) for k,v in snapshot['civil']['villages'].items() if session.principal in v['named']]
    if len(found)!=1: raise Rejected('named identity unavailable')
    return found[0]

def _own_rows(s,k):
    n=s['natural']; land=s['land']; parcels=land['parcels']; sea=set(n['sea'])
    complete={r['plot']:r['kind'] for r in land['projects'].values() if r['status']=='COMPLETE' and r['village']==k}
    return [world_projection._row(n,parcels,c,complete.get(c),sea)
            for c in sorted(parcels) if parcels[c][0]==k]

def _reference_rows(s,k):
    return [r for r in world_projection.reference(s)['cells'] if r['owner']==k]

def view(snapshot, session, *, reference=False):
    """Project committed snapshot only; no hidden global revision, no physical call.

    All return values newly allocated; inputs are trusted internal state, not user JSON.
    No game intent path exists yet. Scope never changes the knowledge grant.
    """
    identity=_identity(snapshot,session)
    out={'profile':snapshot['profile'],'tick_ns':snapshot['tick'],
         'mode':session.mode,'scope':session.scope,'person':None,'cells':[],
         'knowledge':'public-clock-only','can_submit_intents':False}
    if identity is None:return out
    k,v=identity
    out['person']={'id':session.principal,'membership':k,
                   'nutrition_level':v['health']['named_level'],
                   'labor_slots':health.named_capacity(v['health'])}
    out['knowledge']='own-person-and-registered-parcels'
    if session.scope!='personal':
        out['cells']=(_reference_rows if reference else _own_rows)(snapshot,k)
    return out

def observe(world, session):
    """Trusted in-process host only; read one committed snapshot."""
    return view(world.snapshot(),session)

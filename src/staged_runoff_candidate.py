"""M162: five explicit synthetic stages, prescribed runoff, not a flow law."""
from copy import deepcopy
from dataclasses import dataclass
from src.m0 import digest
from src.natural import need, bounded
from src.local_domain_candidate import Contract, packet
from src.staged_water_candidate import step as land_step
from src.catchment_exchange import exchange
from src.river_network_candidate import RiverPlan
from src.estuary_interface_candidate import PreparedOutlet, BASIS, FIELDS, stock_row

@dataclass(frozen=True)
class Binding:
    land: Contract
    tau_ns: int
    boundary: str
    def __post_init__(self):
        need(type(self.land) is Contract,'land contract')
        need(type(self.tau_ns) is int and bounded(self.tau_ns)>0,'tau')
        need(self.boundary in ('SEA_OUTLET','CLOSED_LAKE') and type(self.boundary) is str,'boundary')
    @property
    def rows(self):return (('inlet','mouth',self.tau_ns),('mouth',None,None))
    @property
    def identity(self):return {'land':self.land.domain.identity,'river':self.land.domain.biomass_support+':river','ocean':self.land.domain.biomass_support+':ocean','boundary':self.boundary,'tau_ns':self.tau_ns}

def step(b,s,f,*,prepared=False):
    need(type(b) is Binding and type(s) is dict and set(s)=={'binding','land','river','river_known','ocean'},'state schema')
    need(type(s['binding']) is dict and digest(s['binding'])==digest(b.identity),'binding mismatch')
    need(type(f) is dict and set(f)=={'pin','binding','land','runoff_end','route_end','end','runoff_ng','export_ng'},'forcing schema')
    need(digest(f['binding'])==digest(b.identity) and f['pin']==digest(s),'forcing binding/pin')
    p=packet(b.land,s['land']);v,t=p['version'],p['tick'];bounded(v+5)
    need(type(s['river']) is dict and set(s['river'])=={'inlet','mouth'},'river IDs')
    for q in s['river'].values():bounded(q)
    known=stock_row(s['river_known'],FIELDS[1:]);need(not any(known.values()),'nonzero river composition unsupported')
    need(type(s['ocean']) is dict and set(s['ocean'])=={'upper','lower'},'ocean IDs')
    ocean={a:stock_row(s['ocean'][a],FIELDS) for a in ('upper','lower')}
    for row in ocean.values():need(bounded(row['water_ng']+row['salt_ng'])>0,'wet ocean')
    q,x=bounded(f['runoff_ng']),bounded(f['export_ng']);a,m,e=(bounded(f[k]) for k in ('runoff_end','route_end','end'))
    need(type(f['land']) is dict and 'end' in f['land'],'land forcing');l=f['land']['end']
    need(type(l) is int and t<l<a<m<e and m-a<=b.tau_ns,'stage intervals')
    need(b.boundary=='SEA_OUTLET' or x==0,'closed outlet')
    lr=land_step(b.land,s['land'],f['land']);land=deepcopy(lr['state'])
    need(q==0 or land['land']['heat']==0,'unsupported heat in runoff')
    rr=exchange({'surface':land['water']['surface'],**s['river']},[('runoff','surface','inlet',q)],l,a)
    land['water']['surface']=rr['after_ng']['surface'];land.update(version=v+3,tick=a)
    prior={k:rr['after_ng'][k] for k in ('inlet','mouth')}
    plan=_FIXED_PLAN if prepared and b.tau_ns==_FIXED_TAU else RiverPlan(b.rows)
    route=plan.step(prior,a,m)
    network=route['after_ng'];land.update(version=v+4,tick=m)
    terminal=None
    if b.boundary=='SEA_OUTLET':
        d=b.land.domain;i=b.identity
        context=dict(world=d.world,frame=d.frame,grid=d.cell,version=str(v+4),boundary=b.boundary,clock=d.epoch+':ns',river_support=i['river'],ocean_support=i['ocean'])
        po=PreparedOutlet(b.rows,prior,route,'mouth',b.boundary,context)
        es=dict(context=context,route_pin=po.route_pin,tick=m,basis=dict(BASIS),river_known=known,ocean=ocean)
        terminal=po.export(es,digest(es),x,m,e);network=terminal['network_water_ng'];ocean=terminal['ocean'];known=terminal['river_known']
    land.update(version=v+5,tick=e)
    out=dict(binding=deepcopy(b.identity),land=land,river=deepcopy(network),river_known=deepcopy(known),ocean=deepcopy(ocean))
    def total(state):return sum(state['land']['water'].values())+sum(state['river'].values())+sum(row['water_ng'] for row in state['ocean'].values())
    residual={'water_ng':total(out)-total(s),**{k:sum(row[k] for row in out['ocean'].values())+out['river_known'][k]-sum(row[k] for row in s['ocean'].values())-s['river_known'][k] for k in FIELDS[1:]}}
    need(not any(residual.values()),'combined closure')
    return dict(state=out,start_pin=digest(s),end_pin=digest(out),land_receipt=lr,runoff_receipt=rr,route_receipt=route,terminal_receipt=terminal,stages=[(t,f['land']['air_end'],v,v+1),(f['land']['air_end'],l,v+1,v+2),(l,a,v+2,v+3),(a,m,v+3,v+4),(m,e,v+4,v+5)],residual=residual,scope='DECLARED_PRESCRIBED_FRESHWATER_NOT_ACTIVATED')

_FIXED_TAU=2*10**9
_FIXED_PLAN=RiverPlan((('inlet','mouth',_FIXED_TAU),('mouth',None,None)))

"""M163: prescribed synthetic A/B–inlet contact, never an inferred hydraulic law."""
from copy import deepcopy
from dataclasses import dataclass
from src.m0 import digest
from src.natural import need, bounded
from src.staged_runoff_candidate import Binding, step as runoff_step
from src.catchment_exchange import exchange

BASIS = 'DECLARED_ZERO_EXCESS_HEAT_ZERO_SOLUTE_NG'
@dataclass(frozen=True)
class Contact:
    runoff: Binding
    enabled: tuple = (True, True)
    def __post_init__(self):
        need(type(self.runoff) is Binding, 'runoff binding')
        need(type(self.enabled) is tuple and len(self.enabled)==2 and all(type(x) is bool for x in self.enabled), 'contact mask')
    @property
    def identity(self):
        return dict(runoff=self.runoff.identity, contacts=[['A','inlet',self.enabled[0]],['B','inlet',self.enabled[1]]], basis=BASIS)

def step(c,s,f,*,indexed=True):
    need(type(c) is Contact and type(s) is dict and set(s)=={'contact','state'}, 'state schema')
    need(digest(s['contact'])==digest(c.identity),'contact identity')
    need(type(f) is dict and set(f)=={'contact','pin','runoff','end','requests'},'forcing schema')
    need(digest(f['contact'])==digest(c.identity) and f['pin']==digest(s),'contact/pin')
    requests=f['requests'];need(type(requests) is dict and set(requests)=={'A','B'},'contact requests')
    edges=[]
    for k,enabled in zip(('A','B'),c.enabled):
        q=requests[k];need(type(q) is int,'signed request');bounded(abs(q));need(enabled or q==0,'closed contact')
        edges.append((k+'-inlet',k if q>=0 else 'inlet','inlet' if q>=0 else k,abs(q)))
    need(type(f['runoff']) is dict and 'end' in f['runoff'],'runoff forcing')
    t=bounded(f['runoff']['end']);e=bounded(f['end']);need(0<e-t<=10**12,'contact interval')
    prior=runoff_step(c.runoff,s['state'],f['runoff']);mid=prior['state'];land=mid['land'];v=bounded(land['version']);bounded(v+1)
    need(land['tick']==t,'stage time')
    need(not any(requests.values()) or land['land']['heat']==0,'unsupported heat exchange')
    caps=land['column']['config'][8];a,b=map(bounded,caps)
    stocks={k:land['water'][k] for k in ('A','B')};stocks['inlet']=mid['river']['inlet']
    need(stocks['A']<=a and stocks['B']<=b,'start capacity')
    receipt=exchange(stocks,edges,t,e,indexed=indexed);after=receipt['after_ng']
    need(after['A']<=a and after['B']<=b,'end capacity')
    out=deepcopy(mid);out['land']['water'].update(A=after['A'],B=after['B']);out['river']['inlet']=after['inlet'];out['land'].update(version=v+1,tick=e)
    def total(x):return sum(x['land']['water'].values())+sum(x['river'].values())+sum(r['water_ng'] for r in x['ocean'].values())
    residual=dict(prior['residual']);residual['water_ng']=total(out)-total(s['state']);need(not any(residual.values()),'combined closure')
    final=dict(contact=deepcopy(c.identity),state=out)
    return dict(state=final,start_pin=digest(s),mid_pin=digest(mid),end_pin=digest(final),runoff_receipt=prior,contact_receipt=receipt,stages=prior['stages']+[(t,e,v,v+1)],residual=residual,scope='DECLARED_PRESCRIBED_AQUIFER_CONTACT_NOT_ACTIVATED')

"""Declared new local domain; native views are not independent writable stocks."""
from dataclasses import dataclass
from types import MappingProxyType
from copy import deepcopy
from src.m0 import digest
from src.natural import need, bounded
from src.semantic_registry_candidate import Field, compile_plan
from src.solute_candidate import LAND, partition

WATER=('vapor','cloud','surface','soil','A','B','pumped')
ALIASES=(('M151/parcel/0','vapor'),('M151/parcel/1','cloud'),('M151/surface/0','surface'),('M153/stocks/surface','surface'),('M153/stocks/soil','soil'),('M153/stocks/A','A'),('M153/stocks/B','B'),('M153/stocks/pumped','pumped'),('M156/water/vapor','vapor'),('M156/water/cloud','cloud'),('M156/water/surface','surface'),('M156/water/soil','soil'))
@dataclass(frozen=True)
class Domain:
    world:str; frame:str; cell:str; epoch:str; area_mm2:int
    def __post_init__(self):
        need(all(type(x) is str and 0<len(x)<=20 and x.isascii() and x.replace('-','').isalnum() for x in (self.world,self.frame,self.cell,self.epoch)),'domain labels')
        need(type(self.area_mm2) is int and 1<=self.area_mm2<=10**6,'area mm2')
    @property
    def support(self):return [self.world,self.frame,self.cell,'ns']
    @property
    def identity(self):return [*self.support,self.epoch,self.area_mm2]
    @property
    def biomass_support(self):return ':'.join(map(str,self.identity))

class Contract:
    def __init__(self,domain):
        need(type(domain) is Domain,'domain');object.__setattr__(self,'domain',domain)
        def sig(k):return ('water','ng','mass',domain.world,domain.frame,domain.biomass_support+':'+k,domain.epoch+':ns')
        rows=tuple(Field('water/'+k,'stock','CORE',k,sig(k)) for k in WATER)+tuple(Field(p,'view','CORE',k,sig(k)) for p,k in ALIASES)
        object.__setattr__(self,'rows',rows);object.__setattr__(self,'index',MappingProxyType({r.path:r for r in rows}))
        # Reuse actual M149 semantic compiler; its views cannot be writers.
        compile_plan(rows,(),0,0,1)
    def __setattr__(self,k,v):raise AttributeError('immutable contract')
    def field(self,path,*,indexed=False):
        x=self.index.get(path) if indexed else next((r for r in self.rows if r.path==path),None)
        need(x is not None,'unknown or unsupported field');return x


def project(c,s):
    need(type(c) is Contract and type(s) is dict and set(s)=={'domain','version','tick','water','air','land','column','biomass'},'canonical schema')
    d=c.domain;need(type(s['domain']) is list and s['domain']==d.identity and type(s['domain'][-1]) is int,'domain identity')
    v=bounded(s['version']);t=bounded(s['tick']);w=s['water'];need(type(w) is dict and set(w)==set(WATER),'unique water schema')
    for n in w.values():bounded(n)
    a,l,col,b=(s[k] for k in ('air','land','column','biomass'))
    need(type(a) is list and len(a)==5,'air native metadata')
    need(type(l) is dict and set(l)=={'heat','tracer','cap'},'land metadata')
    need(type(col) is dict and set(col)=={'config','event','cumulative'},'column metadata')
    cfg=col['config'];need(type(cfg) is list and len(cfg)==9 and type(cfg[0]) is int and cfg[0]==d.area_mm2,'column area')
    need(type(b) is dict and set(b)=={'nutrient','carbon_pmol','other_ng','cohorts'},'biomass metadata or duplicate stock')
    # Actual native schemas. Zero lake/groundwater are restricted inactive placeholders;
    # no physical aliases to A/B, no permission to execute native writes.
    views={'M151':dict(support=[*d.support,d.area_mm2],version=v,tick=t,parcel=[w['vapor'],w['cloud'],*a],surface=[w['surface'],l['heat']],tracer=l['tracer'],cap=l['cap']),
           'M153':dict(support=d.support,version=v,tick=t,stocks={k:w[k] for k in ('surface','soil','A','B','pumped')},**col),
           'M156':dict(world=d.world,support=d.biomass_support,version=v,tick=t,water={k:w[k] if k in w else 0 for k in ('cloud','surface','soil','lake','groundwater','vapor')},**b)}
    return deepcopy(views)


def packet(c,s):
    views=project(c,s)
    return {'domain':c.domain.identity,'version':s['version'],'tick':s['tick'],'state_pin':digest(s),'views':views,'pins':{k:digest(v) for k,v in views.items()}}


def validate(c,s,p):
    expected=packet(c,s)
    need(type(p) is dict and digest(p)==digest(expected),'stale/foreign/native projection mismatch')
    return expected['state_pin']


def query(c,s,p,paths,*,indexed=False):
    pin=validate(c,s,p);need(type(paths) is tuple,'paths')
    out=[]
    for path in paths:
        f=c.field(path,indexed=indexed);out.append((path,f.identity,f.kind,s['water'][f.identity]))
    return {'pin':pin,'rows':out,'water_total_ng':sum(s['water'].values()),'scope':'DECLARED_NEW_SYNTHETIC_READ_ONLY_NOT_ACTIVATED'}

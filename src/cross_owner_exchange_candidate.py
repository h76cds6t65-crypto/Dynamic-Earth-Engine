"""Offline compatibility screen; no authority, authentication or persistence."""
from dataclasses import dataclass
from types import MappingProxyType
from src.natural import need, bounded
from src.catchment_exchange import exchange

UNITS={'water':{'ng':1,'g':10**9,'kg':10**12},'energy':{'nJ':1,'J':10**9},'tracer':{'pmol':1,'mol':10**12}}
CANON={'water':'ng','energy':'nJ','tracer':'pmol'}
OWNERS=('AST','CLM','HYD','GEO','MAP','ECO')

def label(v):
    return type(v) is str and 0<len(v)<=128

@dataclass(frozen=True, slots=True)
class Field:
    path:str
    owner:str
    quantity:str
    unit:str
    basis:str
    support:str

class Registry:
    def __init__(self,rows):
        need(type(rows) is tuple and bool(rows),'registry rows')
        need(all(type(r) is Field and all(label(x) for x in (r.path,r.owner,r.quantity,r.unit,r.basis,r.support)) and r.owner in OWNERS and CANON.get(r.quantity)==r.unit for r in rows),'field contract')
        need(len({r.path for r in rows})==len(rows),'duplicate writer')
        object.__setattr__(self,'rows',rows)
        object.__setattr__(self,'index',MappingProxyType({r.path:r for r in rows}))
    def __setattr__(self,k,v):
        raise AttributeError('immutable registry')
    def __delattr__(self,k):
        raise AttributeError('immutable registry')
    def lookup(self,path,indexed):
        need(label(path),'field path')
        r=self.index.get(path) if indexed else next((r for r in self.rows if r.path==path),None)
        need(r is not None,'unregistered field');return r

def compile_batch(registry,stocks,packets,world,version,start,end,*,indexed=True):
    need(type(registry) is Registry,'registry')
    need(label(world) and type(version) is int and version>=0,'world/version')
    need(type(start) is int and type(end) is int and 0<=start<end,'interval')
    need(type(stocks) is dict and set(stocks)==set(registry.index),'stock schema')
    need(type(packets) in (list,tuple),'packet list')
    for v in stocks.values():bounded(v)
    edges={q:[] for q in CANON}; seen=set()
    for p in packets:
        need(type(p) is dict and set(p)=={'id','world','version','start','end','source','target','source_owner','target_owner','unit','amount','support'},'packet schema')
        k=p['id']; need(label(k) and k not in seen,'duplicate transfer');seen.add(k)
        need(p['world']==world and type(p['version']) is int and p['version']==version and type(p['start']) is int and type(p['end']) is int and (p['start'],p['end'])==(start,end),'packet provenance')
        a=registry.lookup(p['source'],indexed); b=registry.lookup(p['target'],indexed)
        need(a.path!=b.path and a.owner==p['source_owner'] and b.owner==p['target_owner'],'endpoint owner')
        need(a.quantity==b.quantity and a.basis==b.basis and a.support==b.support==p['support'],'quantity/basis/support')
        need(label(p['unit']) and p['unit'] in UNITS[a.quantity],'unit')
        m=bounded(bounded(p['amount'])*UNITS[a.quantity][p['unit']]);edges[a.quantity].append((k,a.path,b.path,m))
    result={}
    for q in CANON:
        stock={r.path:stocks[r.path] for r in registry.rows if r.quantity==q}
        if stock:
            # Existing M107 generic finite ledger uses ng labels; rename in receipt,
            # never expose energy or tracer as water mass.
            raw=exchange(stock,edges[q],start,end)
            result[q]={'unit':CANON[q],**{k.removesuffix('_ng'):v for k,v in raw.items() if k!='unit'}}
    return dict(world=world,source_version=version,target_version=version+1,start_ns=start,end_ns=end,ledgers=result)

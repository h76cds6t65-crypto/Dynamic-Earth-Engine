"""Trusted in-memory scheduler candidate; no durable or concurrent authority."""
from dataclasses import dataclass, asdict
from types import MappingProxyType
from src.m0 import canonical, digest
from src.natural import need, bounded
from src.cross_owner_exchange_candidate import Registry, compile_batch, label

@dataclass(frozen=True)
class State:
    world: str
    registry_pin: str
    version: int
    tick: int
    deadlines: tuple
    stocks: tuple
    seen: frozenset
    history: tuple

    @property
    def pin(self):
        return digest([self.world,self.registry_pin,self.version,self.tick,self.deadlines,self.stocks,sorted(self.seen),self.history])


def registry_pin(reg):
    need(type(reg) is Registry,'registry')
    return digest([asdict(r) for r in sorted(reg.rows,key=lambda r:r.path)])


def initial(reg,world,version,tick,stocks,deadlines):
    need(label(world),'world');bounded(version);bounded(tick)
    need(type(deadlines) is tuple and all(type(t) is int and tick<t<=2**63-1 for t in deadlines) and tuple(sorted(set(deadlines)))==deadlines,'deadlines')
    pin=registry_pin(reg)
    need(type(stocks) is dict and set(stocks)==set(reg.index),'stock schema')
    for v in stocks.values():bounded(v)
    return State(world,pin,version,tick,deadlines,tuple(sorted(stocks.items())),frozenset(),())


def step(reg,s,cmd):
    need(type(s) is State and type(cmd) is dict and set(cmd)=={'id','world','registry_pin','version','start','end','state_pin','packets'},'command schema')
    need(s.registry_pin==registry_pin(reg) and label(cmd['id']),'registry/id')
    raw=canonical(cmd)
    for k,p,r in s.history:
        if k==cmd['id']:
            need(raw==p,'transaction conflict');return s,r
    need(cmd['world']==s.world and cmd['registry_pin']==s.registry_pin and cmd['state_pin']==s.pin,'identity/state pin')
    need(type(cmd['version']) is int and cmd['version']==s.version and type(cmd['start']) is int and cmd['start']==s.tick,'version/clock')
    end=bounded(cmd['end']);bounded(s.version+1)
    need(end>s.tick and not any(s.tick<t<end for t in s.deadlines),'skipped deadline')
    p=cmd['packets'];need(type(p) is list,'packet list')
    receipt=compile_batch(reg,dict(s.stocks),p,s.world,s.version,s.tick,end)
    ids={x['id'] for x in p};need(not ids & s.seen,'reused exchange id')
    stocks=tuple(sorted((k,v) for l in receipt['ledgers'].values() for k,v in l['after'].items()))
    r=canonical(dict(transaction=cmd['id'],command_pin=digest(cmd),registry_pin=s.registry_pin,receipt=receipt))
    return State(s.world,s.registry_pin,s.version+1,end,s.deadlines,stocks,s.seen|ids,s.history+((cmd['id'],raw,r),)),r


def replay_queries(s,keys,*,indexed=False):
    idx=MappingProxyType({k:r for k,_,r in s.history}) if indexed else None
    return tuple(idx.get(k) if indexed else next((r for i,_,r in s.history if i==k),None) for k in keys)

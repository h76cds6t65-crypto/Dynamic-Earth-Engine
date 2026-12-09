"""HYD-owned fixed-intake irrigation boundary for schema19; trusted local caller."""
from dataclasses import dataclass
from src.natural import need, bounded

INTAKE='r2c2'

@dataclass(frozen=True)
class Quote:
    tick:int
    stock:int
    suspended:int
    flooded:bool
    sink:int
    config_hash:str

    @property
    def available(self):
        return 0 if self.flooded else max(0,self.stock-int(bool(self.suspended)))


def _quote(n,tick,stock,suspended):
    need(type(tick) is int and tick==n['solver_tick'],'irrigation clock')
    for field in ('water_ng/'+INTAKE,'irrigation_out_ng'):
        r=n['config']['registry'].get(field,{})
        need(r.get('owner')=='HYD' and r.get('unit')=='ng' and r.get('mutable') is True and r.get('frame')=='local-static','irrigation owner')
    return Quote(tick,bounded(stock),bounded(suspended),INTAKE in n['sea'],bounded(n['irrigation_out_ng']),n['config_hash'])


def quote(n,tick):
    return _quote(n,tick,n['water_ng'][INTAKE],n['suspended_ng'][INTAKE])


def quote_reference(n,tick):
    return _quote(n,tick,next(v for k,v in n['water_ng'].items() if k==INTAKE),next(v for k,v in n['suspended_ng'].items() if k==INTAKE))


def withdraw(n,q,amount):
    """Called only within staged owner transaction, after full natural verification."""
    need(type(q) is Quote,'irrigation quote type')
    current=quote(n,q.tick)
    need(q==current and all(type(v) is type(vars(current)[k]) for k,v in vars(q).items()),'stale irrigation quote')
    q=current
    bounded(amount)
    need(amount<=q.available,'irrigation capacity')
    stock=bounded(q.stock-amount);sink=bounded(q.sink+amount)
    # All checks precede the only two writes. Coordinator owns atomic persistence.
    n['water_ng'][INTAKE]=stock
    n['irrigation_out_ng']=sink
    return amount

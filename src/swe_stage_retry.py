"""Bounded offline whole-SSP-RK2 retry; only accepted stages are committed."""
from math import isfinite
from src.swe_wetdry_limits import diagnostics


def retry_pair(old, dt, stage, log):
    for attempt in range(13):
        local=[]; cs=[]
        try:
            a,ia=stage(old,dt,local,cs)
            b,ib=stage(a,dt,local,cs)
        except ArithmeticError as e:
            if str(e)!='stage Courant bound' or not cs or not isfinite(cs[-1]) or cs[-1]<=.5: raise
            log.append(('reject',dt,tuple(cs)))
            if attempt==12: raise ArithmeticError('retry budget') from e
            dt*=min(.5,.4/cs[-1])
            if dt<=0: raise ArithmeticError('retry underflow')
            continue
        u=tuple(tuple(.5*(x+y) for x,y in zip(v,w)) for v,w in zip(old,b))
        diagnostics(u)
        if len(local)!=2 or len(cs)!=2 or max(cs)>.5: raise ArithmeticError('stage audit')
        impulse=tuple(.5*(x+y) for x,y in zip(ia,ib))
        log.append(('accept',dt,tuple(cs)))
        return u,impulse,dt,local,min(v[0] for seq in (a,b,u) for v in seq)
    raise AssertionError('unreachable')

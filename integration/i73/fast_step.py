"""Opt-in I72 one-event path. Keep full v1 bodies and unmodified I65 physics."""
from contextlib import contextmanager
from fractions import Fraction as F
from hashlib import sha256
import json
from threading import active_count

from adaptive_coast import choose
from cases import baseline
from resume import need


@contextmanager
def event_cache(m, state, opening):
    """Retain pure geometry results only while immutable inputs are alive.

    Opening validation may be reused by value only for identical canonical
    bytes. Closing state always receives the full original validation.
    """
    import bounded, layered
    from src.r02_epoch_ledger import canonical
    ns = type(m).__call__.__globals__
    validate, geometry = m.validate, layered.geometry
    modules = vars(layered),vars(bounded),ns
    need(active_count()==1 and 'validate' not in vars(m)
         and all(d['geometry'] is geometry for d in modules), 'cache owner')
    cache = {}
    def compute(a,b,datum,area):
        if not (type(a) is tuple and type(b) is tuple and type(datum) is F and type(area) is F):
            return geometry(a,b,datum,area)
        key = (id(a),id(b),datum,area)
        if key not in cache:
            cache[key] = (a,b,geometry(a,b,datum,area))
        return cache[key][2]
    def checked(s):
        if s['tick']==state['tick'] and (s is state or canonical(s)==opening):
            return ready
        return validate(s)
    installed = False
    try:
        for d in modules:
            d['geometry'] = compute
        ready = validate(state)
        m.validate = checked
        installed = True
        yield
    finally:
        if installed:
            del m.validate
        for d in modules:
            d['geometry'] = geometry
        cache.clear()


def cached(ledger,old,h):
    from src.r02_epoch_ledger import canonical
    with event_cache(ledger.model,old['state'],canonical(old['state'])):
        return baseline(ledger,old,h)


def encode(old, prior, m, dt, trials, opening):
    """Consume a previously verified prior and return detached canonical bytes."""
    from src.r02_epoch_ledger import canonical
    q = dict(opening=sha256(opening.encode()).hexdigest(),dt_ns=dt)
    n,r = m(old['state'],'advance',q.copy())
    need(canonical(old['state'])==opening,'model mutated opening')
    tick = old['tick']+dt
    need(type(dt) is int and 0<dt<=10**6 and tick==n['tick']<=10**9
         and r['cfl']==trials[-1][1]<=.4, 'schedule')
    seq = old['seq']+1
    raw = canonical(dict(seq=seq,epoch=old['epoch'],tick=tick,prior=prior,kind='advance',
                         request=q,state=n,receipt=r))
    return seq,sha256(raw.encode()).hexdigest(),raw


def fast(ledger,old,h):
    from src.r02_epoch_ledger import canonical
    opening = canonical(old['state'])
    with event_cache(ledger.model,old['state'],opening):
        dt,trials = choose(ledger.model,old['state'],10**9)
        return encode(old,h,ledger.model,dt,trials,opening)


def transition(ledger, stored):
    """External API for a trusted database row. Always check the previous body pin."""
    from src.r02_epoch_ledger import canonical
    seq,h,raw = stored
    need(sha256(raw.encode()).hexdigest()==h, 'unbound previous row')
    old = json.loads(raw)
    need(canonical(old)==raw and old['seq']==seq and old['epoch']==0
         and old['tick']==old['state']['tick'], 'row identity')
    return fast(ledger,old,h)

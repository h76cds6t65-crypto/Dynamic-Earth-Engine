"""M225 isolated read-only link: trusted metadata, not physical support discovery."""
import json
from src.m0 import digest, Rejected
from src.common_time_publication_candidate import Coordinator
from src.versioned_spherical_support_candidate import expected, report, _decode
from src.natural import need


def publication(coordinator):
    """Audit full native replay; expose only last *published* barrier, not heads."""
    need(type(coordinator) is Coordinator, 'coordinator')
    a = coordinator.audit()
    n = a['published']
    need(n > 0, 'no published barrier')
    row = a['ledger'][-1]
    receipts = {k: json.loads(v) for k,v in row.items()}
    times = {r['end_tick'] for r in receipts.values()}
    need(len(times) == 1 and set(receipts) == set(coordinator.names), 'publication roster/clock')
    return dict(coordinator=coordinator.pin, sequence=n, tick_ns=times.pop(),
                receipt_pins={k:digest(r) for k,r in receipts.items()},
                ledger_pin=digest(a['ledger']))


def view(coordinator, trusted, declarations, viewports, *, batched=False):
    """Trusted independently supplied publication and declaration pins; no cache across calls.

    Single coordinator, no concurrent mutation during audit/query. Views never advance time.
    """
    p = publication(coordinator)
    need(type(trusted) is dict and set(trusted)=={'publication','declaration_pins'}, 'trusted manifest')
    # Canonical digest comparison rejects bool/int aliases as well as stale pins.
    need(digest(trusted['publication'])==digest(p), 'stale/wrong publication')
    pins=trusted['declaration_pins'];names=set(p['receipt_pins'])
    need(type(pins) is dict and type(declarations) is dict and set(pins)==set(declarations)==names, 'complete declared roster')
    need(type(batched) is bool and type(viewports) is tuple and 1<=len(viewports)<=64, 'viewport batch')
    need(all(type(q) is tuple for q in viewports) and sum(map(len,viewports))*len(names)<=16384, 'viewport budget')
    checked={}
    for k in sorted(names):
        d=declarations[k];b,args,_=_decode(d)
        key=(p['coordinator']+':'+k,p['sequence'],p['tick_ns'],pins[k])
        need(expected(d)==key, 'declaration not bound to publication/domain')
        if args is not None:
            need(args[6]==0 and args[7].ns==p['tick_ns'] and args[8].ns==p['tick_ns']+1, 'static projection interval')
        checked[k]=(d,key)
    out={}
    for k,(d,key) in checked.items():
        rows=tuple((d,key,q) for q in viewports)
        out[k]=report(rows,batched=batched)['frames']
    return dict(scope='READ_ONLY_SYNTHETIC_DECLARED_SUPPORT',publication=p,domains=out,
                elevation_status='NOT_ADMITTED',physical_authority=False)

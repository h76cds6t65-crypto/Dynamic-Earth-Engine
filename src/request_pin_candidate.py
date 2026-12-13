"""M242 externally pinned read-only request ownership, quiescent trusted local stores."""
from src.m0 import canonical, digest
from src.natural import need
from src.advance_request_candidate import AdvanceRequests


def _checked(q, trusted):
    need(type(q) is AdvanceRequests, 'request adapter')
    need(type(trusted) is dict and set(trusted)=={'pin','ids','published','ledger_pin'}, 'trusted manifest')
    ids=trusted['ids']; n=trusted['published']
    need(type(ids) is tuple and all(type(i) is str and 0<len(i)<=128 for i in ids), 'external ids')
    need(len(set(ids))==len(ids), 'external duplicate')
    need(type(n) is int and 0<=n<=len(ids)<=len(q.c.plan) and len(ids)<=n+1, 'external version')
    need(type(trusted['pin']) is str and trusted['pin']==q.pin, 'external plan pin')
    need(type(trusted['ledger_pin']) is str, 'external ledger pin')
    a, rows=q.audit()
    need(rows==list(enumerate(ids,1)), 'external request ownership mismatch')
    need(a['published']==n and digest(a['ledger'])==trusted['ledger_pin'], 'external publication mismatch')
    return a


def _row(q, a, ids, seq):
    if seq>a['published']:
        return dict(status='PENDING',seq=seq,id=ids[seq-1],receipt=None)
    return dict(status='PUBLISHED',seq=seq,id=ids[seq-1],receipt=canonical(dict(pin=q.pin,id=ids[seq-1],seq=seq,receipt=a['ledger'][seq-1])))


def read(q, trusted, queries, *, batched=False):
    """No write/resume; exact external version, no cross-call cache. Trusted caller pins."""
    need(type(batched) is bool and type(queries) is tuple and 1<=len(queries)<=64, 'query batch')
    # Validate manifest before using its roster. Even one query audits all native rows.
    a=_checked(q,trusted); ids=trusted['ids']
    need(all(type(i) is int and 1<=i<=len(ids) for i in queries), 'query sequence')
    result=[]
    for k,seq in enumerate(queries):
        if k and not batched:a=_checked(q,trusted)
        result.append(_row(q,a,ids,seq))
    return result

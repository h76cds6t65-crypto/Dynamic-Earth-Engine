"""Declarative, bounded constant-rate coupling; no executable plugins or PDE solver."""
from src.m0 import Rejected

NS = 10**9
MAX_INTERVAL = 10**12
MAX_PROPOSALS = 32
BOUNDARY = 'fixture-exterior'


def require(ok, message):
    if not ok:
        raise Rejected(message)


def shape(x, keys):
    require(type(x) is dict and set(x) == set(keys), 'coupling fields')


def integer(x, lo, hi):
    require(type(x) is int and lo <= x <= hi, 'coupling integer')
    return x


def label(x):
    require(type(x) is str and 0 < len(x) <= 128, 'coupling id')
    return x


def empty_boundaries(registry):
    return {kind: {'in': 0, 'out': 0} for kind in registry}


def verify_boundaries(s, registry, maximum):
    shape(s['boundary'], registry)
    for row in s['boundary'].values():
        shape(row, ('in', 'out'))
        for value in row.values():
            integer(value, 0, maximum)


def available(s, kind, account, exclude=None):
    locked = sum(e['move']['amount'] for eid, e in s['pending'].items()
                 if eid != exclude and e['reserved'] and e['move']['kind'] == kind
                 and e['move']['source'] == account)
    return s['stock'][kind][account] - locked


def verify_reservations(s, registry, accounts, maximum):
    for e in s['pending'].values():
        require(type(e['reserved']) is bool, 'reservation flag')
    for kind in registry:
        for account in accounts:
            integer(available(s, kind, account), 0, maximum)


def path(row, registry, accounts):
    kind, account = label(row['kind']), label(row['account'])
    require(kind in registry and account in accounts, 'unknown field path')
    return kind, account


def proposal(pid, owner, reads, writes, flow, after=()):
    return dict(id=pid, owner=owner, after=list(after), reads=reads, writes=writes, flow=flow)


def flow(kind, owner, unit, frame, source, destination, rate, mode='transfer'):
    # Owner is represented on the proposal, not duplicated on the flux.
    return dict(kind=kind, unit=unit, frame=frame, source=source, destination=destination,
                rate=rate, mode=mode, boundary='' if mode=='transfer' else BOUNDARY)


def read(kind, account, value):
    return dict(kind=kind, account=account, value=value)


def write(kind, account):
    return dict(kind=kind, account=account)


def apply_flux(s, proposals, end, registry, accounts, frame, maximum):
    dt = end - s['tick']
    integer(dt, 1, MAX_INTERVAL)
    require(type(proposals) is list and 0 < len(proposals) <= MAX_PROPOSALS, 'proposal budget')
    nodes = {}
    for p in proposals:
        shape(p, ('id', 'owner', 'after', 'reads', 'writes', 'flow'))
        pid, owner = label(p['id']), label(p['owner'])
        require(pid not in nodes, 'duplicate proposal')
        require(type(p['after']) is list and len(p['after']) <= MAX_PROPOSALS, 'dependency budget')
        deps = set(map(label, p['after']))
        require(len(deps) == len(p['after']) and pid not in deps, 'duplicate/self dependency')
        reads, writes = {}, set()
        require(type(p['reads']) is list and len(p['reads']) <= len(registry)*len(accounts), 'read budget')
        require(type(p['writes']) is list and len(p['writes']) <= 2, 'write budget')
        for r in p['reads']:
            shape(r, ('kind', 'account', 'value')); k = path(r, registry, accounts)
            require(k not in reads, 'duplicate read'); reads[k] = integer(r['value'], 0, maximum)
        for w in p['writes']:
            shape(w, ('kind', 'account')); k = path(w, registry, accounts)
            require(k not in writes, 'duplicate write'); writes.add(k)
        f = p['flow']; shape(f, ('kind','unit','frame','source','destination','rate','mode','boundary'))
        for k in ('kind','unit','frame','mode'): label(f[k])
        kind = f['kind']; require(kind in registry, 'unknown field')
        require(owner == registry[kind]['owner'] and f['unit'] == registry[kind]['unit'] and f['frame'] == frame, 'field ownership/unit/frame')
        mode = f['mode']; a, b = f['source'], f['destination']
        require(type(a) is str and type(b) is str, 'flow accounts')
        if mode == 'transfer':
            require(a in accounts and b in accounts and a != b and f['boundary'] == '', 'transfer endpoints')
            actual = {(kind,a),(kind,b)}
        elif mode == 'input':
            require(a == '' and b in accounts and f['boundary'] == BOUNDARY, 'input boundary')
            actual = {(kind,b)}
        elif mode == 'output':
            require(a in accounts and b == '' and f['boundary'] == BOUNDARY, 'output boundary')
            actual = {(kind,a)}
        else: raise Rejected('flow mode')
        require(writes == actual and writes <= reads.keys(), 'read/write declaration mismatch')
        n, rem = divmod(integer(f['rate'],1,maximum)*dt, NS)
        require(rem == 0, 'fractional gram; refine representation or choose valid interval')
        integer(n,1,maximum)
        nodes[pid] = (deps, reads, writes, f, n, owner)
    # Boundary counters are authoritative writes too. Same kind/direction must be ordered.
    def touches(node):
        writes = set(node[2]); f = node[3]
        if f['mode'] != 'transfer': writes.add((f['kind'], '@'+f['mode']))
        return writes
    ancestors, order, remaining = {}, [], set(nodes)
    for deps, *_ in nodes.values(): require(deps <= nodes.keys(), 'unknown dependency')
    while remaining:
        ready = sorted(i for i in remaining if nodes[i][0] <= ancestors.keys())
        require(bool(ready), 'dependency cycle')
        for i in ready:
            deps = nodes[i][0]
            ancestors[i] = deps.union(*(ancestors[d] for d in deps))
            order.append(i); remaining.remove(i)
    for idx,i in enumerate(order):
        for j in order[idx+1:]:
            wi,wj = touches(nodes[i]),touches(nodes[j]); ri,rj = set(nodes[i][1]),set(nodes[j][1])
            if wi & (wj|rj) or wj & ri:
                require(i in ancestors[j] or j in ancestors[i], 'unordered field conflict')
    effects=[]
    for i in order:
        _,reads,_,f,n,owner = nodes[i]; kind=f['kind']; mode=f['mode']; a,b=f['source'],f['destination']
        require(all(s['stock'][k][ac]==v for (k,ac),v in reads.items()), 'staged read precondition')
        stock=s['stock'][kind]; delta={}
        if a:
            require(available(s,kind,a)>=n, 'flux exceeds unreserved inventory')
            stock[a]-=n; delta[a]=-n
        if b:
            stock[b]=integer(stock[b]+n,0,maximum); delta[b]=n
        boundary_delta={}
        if mode!='transfer':
            direction='in' if mode=='input' else 'out'
            s['boundary'][kind][direction]=integer(s['boundary'][kind][direction]+n,0,maximum)
            boundary_delta={direction:n}
        effects.append(dict(proposal_id=i,owner=owner,kind=kind,unit=f['unit'],frame=frame,
                            start=s['tick'],end=end,mode=mode,rate_g_s=f['rate'],boundary_id=f['boundary'],
                            status='APPLIED',delta=delta,boundary=boundary_delta))
    return effects

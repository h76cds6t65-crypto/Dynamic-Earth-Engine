"""Read-only R01 bridge: reuse T01/T03/E018 and T05/E017 exact stock types."""
from fractions import Fraction as F
from hashlib import sha256
from src.mixed_mesh_candidate import cells, edge_index, _area2
from src.mixed_exchange_candidate import geometry
from src.mixed_remap_candidate import Stock, State
from src.e017_batch_remap import remap

NG = 10**12


def stock(exact_ng):
    if type(exact_ng) is not F or exact_ng < 0:
        raise ValueError('stock units or sign')
    n = int(exact_ng)
    return Stock(n, exact_ng-n)


def bridge(rows, cols, side, mask, epoch, dt, ratio, log):
    """Audit existing transfers, never apply them again; dt is seconds."""
    if type(epoch) is not int or epoch < 0 or type(dt) is not F or dt <= 0 or type(ratio) is not int or ratio < 1 or not log or len(log)%ratio:
        raise ValueError('clock/epoch')
    ns = dt*10**9
    if ns.denominator != 1:
        raise ValueError('nonintegral ns')
    p = cells(rows, cols, side, mask)
    m = geometry(rows, cols, side, mask)
    edges = tuple(edge_index(p).items())
    topology = sha256(repr((tuple(p.items()), edges)).encode()).hexdigest()
    mixed = {}
    for k, ((endpoints, owners), (i,j,_,_)) in enumerate(zip(edges,m.faces,strict=True)):
        if tuple(m.keys[x] for x in (i,j) if x is not None) != tuple(o[0] for o in owners):
            raise ValueError('face ownership')
        if j is not None and ('/t' in m.keys[i]) != ('/t' in m.keys[j]):
            if owners[0][1:] != owners[1][1:][::-1]:
                raise ValueError('orientation')
            # canonical direction is coarse -> fine, not edge enumeration order
            sign = -1 if '/t' in m.keys[i] else 1
            mixed[k] = (endpoints, m.keys[i if sign==1 else j], m.keys[j if sign==1 else i], sign)
    if not mixed:
        raise ValueError('mixed mesh required')
    windows = []
    pending = {}
    prior = log[0][0]
    for step,(before,after,receipts,_,_) in enumerate(log):
        if before != prior or len(before)!=len(m.keys) or len(after)!=len(m.keys) or len(receipts)!=len(m.faces):
            raise ValueError('history continuity/shape')
        delta = [F(0)]*len(m.keys)
        for k,((i,j,v), face) in enumerate(zip(receipts,m.faces,strict=True)):
            if (i,j)!=face[:2] or len(v)!=4 or any(type(x) is not F for x in v):
                raise ValueError('receipt identity/units')
            mass = v[3]*NG
            if j is None and mass:
                raise ValueError('wall sediment')
            delta[i] -= mass
            if j is not None:
                delta[j] += mass
            if k in mixed:
                endpoints,coarse,fine,sign = mixed[k]
                signed = mass*sign
                pos,neg = pending.get(k,(F(0),F(0)))
                pending[k] = (pos+max(signed,0),neg+max(-signed,0))
        for i,(a,b) in enumerate(zip(before,after,strict=True)):
            if a[3]<0 or b[3]<0 or (b[3]-a[3])*NG!=delta[i]:
                raise ValueError('sediment closure')
        if (step+1)%ratio==0:
            for k,(pos,neg) in sorted(pending.items()):
                endpoints,coarse,fine,_ = mixed[k]
                net = pos-neg
                windows.append((topology,epoch,endpoints,coarse,fine,int(ns)*(step+1-ratio),int(ns)*(step+1),pos,neg,int(net),net-int(net)))
            pending.clear()
        prior = after
    if pending:
        raise ValueError('incomplete window')
    # Convert inventory, not flux; exact conservation includes debt. Water uses
    # the E017 nominal density 1000 kg/m3, momentum integrates the same density.
    states = tuple(State(k,F(_area2(p[k][1]),8000000),int(ns)*len(log),topology,
                         stock(a[0]*1000*NG),stock(a[3]*NG),Stock(0),a[1]*1000,a[2]*1000)
                   for k,a in zip(m.keys,prior,strict=True))
    if sum(s.suspended.exact for s in states)!=sum(a[3]*NG for a in log[0][0]):
        raise ValueError('global sediment closure')
    return states,tuple(windows)


def refine_after_window(rows,cols,side,states,target):
    """Use original E017 remap at a completed window; never coarsen implicitly."""
    old = {(r,c) for r in range(rows) for c in range(cols) if any(s.key==f'r{r}c{c}/t0' for s in states)}
    if not old <= target:
        raise ValueError('bridge only supports additional refinement')
    return remap(rows,cols,side,states,target)

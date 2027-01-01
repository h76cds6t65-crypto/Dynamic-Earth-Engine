# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Resolve the coastal mask from the opening of each synchronized window."""
from coastal_amr import CoastalAMR, decode
from coarsen import request
from run_common import need

POLICY = 'i73-coast-front-v1'
NS = 1_000_000


def rows(pairs):
    return [list(pair) for pair in sorted(pairs)]


def contacts(grid, x, *, oriented=None):
    """Count physical subfaces once. A marked subface protects both parents."""
    m = grid.model
    marked = set()
    signals = dict(still=0, inland=0, loaded=0, clear_out=0)
    for fi,(i,j,_,f) in enumerate(grid.mesh.faces):
        if j is None or m.sea[i] == m.sea[j]:
            continue
        if oriented is None:
            # Historical masks classify every child of a parent alike.
            need((f.nx,f.ny) in ((0,1),(0,-1),(1,0),(-1,0)), 'shore normal')
            nx,ny = int(f.nx),int(f.ny)
        else:
            nx,ny = oriented(grid,fi)
        land,sign = (j,-1) if m.sea[i] else (i,1)
        outward = sign*(x[land][1]*nx + x[land][2]*ny)
        if x[i][3] or x[j][3]:
            signals['loaded'] += 1
        elif outward < 0:
            signals['inland'] += 1
        elif not outward:
            signals['still'] += 1
        else:
            signals['clear_out'] += 1
            continue
        marked.update(grid.parents[m.keys[k]][0] for k in (i,j))
    return marked,signals


def select(model, state, *, oriented=None):
    """Advisory selection. Actual remap still checks every support and stock."""
    from transfer import MOM, NG, mass
    n = 5*model.factor
    active = decode(state['mask'],n)
    g = model.grid(active)
    physical = state['physical']
    x,beds = g.model.validate(physical)
    ids,signals = contacts(g,x,oriented=oriented)
    marked = {divmod(p,n) for p in ids}
    report = dict(accepted=[], retained=[])
    if active-marked:
        _,report = request(model,state,rows(active-marked))
    keep = set(active)-set(map(tuple,report['accepted']))
    deferred = []
    for rc in sorted(marked-active):
        # Eight congruent triangles. Capacity and lattice are necessary
        # conditions only. transfer.remap is the authoritative inverse test.
        k, = g.groups[rc[0]*n+rc[1]]
        i = g.index[k]
        a,b,_ = beds[i]
        capacities = mass(a+b),x[i][3]
        if state['tick'] and any((q*MOM/8).denominator!=1 for q in x[i][1:3]):
            deferred.append([list(rc),'momentum'])
        elif any(tag>8*int(cap*NG/8) for tag,cap in
                 zip(physical['carbon'][k],capacities,strict=True)):
            deferred.append([list(rc),'carbon'])
        else:
            keep.add(rc)
    return rows(keep),dict(signals=signals,marked=rows(marked),deferred=deferred,**report)


class Front:
    """R02 callback with deterministic selection on replay, including no-ops.

    'pending' binds a remap to its following advance. The writer commits
    whole windows. A second remap at the same clock is never legal.
    """
    controller = POLICY
    coast_type = CoastalAMR

    def __init__(self,root,factor):
        self.coast = self.coast_type(root,factor)
        self.initial = dict(self.coast.initial,controller=self.controller,pending=False)

    def plan(self,s):
        from src.r02_epoch_ledger import pin
        need(set(s)==set(self.initial) and s['controller']==self.controller and
             type(s['pending']) is bool and s['tick']<1000*NS,'controller or horizon')
        opening = pin(s)
        inner = {k:s[k] for k in self.coast.initial}
        decision = None
        if not s['pending']:
            target,decision = select(self.coast,inner)
            if target!=s['mask']:
                return 'remap',dict(opening=opening,mask=target),inner,decision
        return 'advance',dict(opening=opening,dt_ns=NS),inner,decision

    def __call__(self,s,kind,q):
        from src.r02_epoch_ledger import canonical,pin
        action,expected,inner,decision = self.plan(s)
        need(kind==action and canonical(q)==canonical(expected),'unexpected front action')
        new,r = self.coast(inner,kind,dict(q,opening=pin(inner)))
        return (dict(new,controller=self.controller,pending=kind=='remap'),
                dict(r,selection=decision))

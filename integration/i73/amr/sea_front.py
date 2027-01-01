# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Couple resolved free-surface columns to the registered Front and Fan8 methods."""
from fractions import Fraction as F
from functools import lru_cache
from types import FunctionType,SimpleNamespace

from coastal_amr import CoastalAMR,decode
from free_basin import LocalBasin,LOCAL,transport
from front import Front,NS,select
from run_common import need

POLICY = 'i73-local-free-front-v1'


def outward_normal(grid,fi):
    """Exact unnormalized vector, including oblique radial Fan8 shores."""
    i,j,_,frame = grid.mesh.faces[fi]
    a,b = grid.edges[fi]
    if type(frame).from_edge(a,b)!=frame:
        a,b = b,a
    need(j is not None and type(frame).from_edge(a,b)==frame,'face orientation')
    return b[1]-a[1],a[0]-b[0]


class Patch(LocalBasin):
    """Local FV basin on this exact native or mixed support. No stored wet mask."""
    def __init__(self,grid,step,audit,cached):
        from forced_level import graph_for
        from src.r02_epoch_ledger import pin
        self.grid,self.compact = grid,grid.model
        self.step,self.audit,self.cached = step,audit,cached
        core = self.compact.core
        self.keys = core.keys
        self.area = dict(zip(core.keys,core.area,strict=True))
        g = graph_for(core)
        seeds = frozenset(k for k,sea in zip(self.keys,core.sea,strict=True) if sea and k in g[1])
        self.graph = g[0],seeds,*g[2:]
        self.context = pin([POLICY,LOCAL,grid.identity,sorted(seeds)])
        self.allowed = lru_cache(maxsize=6)(self._allowed)
        self.support = lru_cache(maxsize=6)(self._support)
        self.initial = self.pack(self.compact.initial,[],None)

    def pack(self,physical,wet,head):
        return dict(model=LOCAL,context=self.context,tick=physical['tick'],
                    wet=wet,head_m=head,core=physical)

    def _support(self,wet):
        """Use the original transfer code with directed channels of this mask."""
        from transfer import Support
        from src.r02_epoch_ledger import pin
        model = object.__new__(type(self.compact))
        vars(model).update(vars(self.compact))
        model.core = self.view(wet)
        # Support objects survive multiple events. Never hold event-local data.
        if self.cached:
            model.core.validate = self.unbuffered(wet)
        g = Support(model,self.grid.factor,self.grid.mask)
        g.identity = pin([self.context,sorted(wet),g.identity])
        return g

    def unbuffered(self,wet):
        from copy import copy
        other = copy(self)
        other.cached = False
        return other.view(wet).validate

    def verify_projection(self,state):
        from bounded import fraction
        wet = frozenset(state['wet'])
        grid = self.support(wet)
        x,ls = grid.model.validate(state['physical'])
        self.check_surface(fraction(state['head_m']),wet,x,ls,state['tick'])
        return grid


def inherit(before,after,wet):
    result = []
    for p,src in before.groups.items():
        dest = after.groups[p]
        if src==dest:
            result.extend(k for k in src if k in wet)
        else:
            flags = {k in wet for k in src}
            need(len(flags)==1,'nonuniform coastline cannot collapse')
            if True in flags:
                result.extend(dest)
    return sorted(result)


def window(patch,state,dt,*,observe=None):
    """Hydraulic predictor frozen for the pair, live local sources per micro."""
    from window import HydroWindow,registers
    from src.r02_epoch_ledger import pin
    grid = patch.support(frozenset(state['wet']))
    need(grid.interface and dt%2==0,'subcycle support')
    half = dt//2
    hydro = HydroWindow(grid,F(half,10**9))
    fn = patch.step
    solve = FunctionType(fn.__code__,dict(fn.__globals__,subcycle_bed=hydro))
    records,changes = [],[]
    old = state
    for _ in range(2):
        wet = frozenset(old['wet'])
        m = patch.view(wet)
        u = patch.compact.inner(old['core'])
        x,ls = m.validate(u)
        from bounded import fraction
        patch.check_surface(fraction(old['head_m']),wet,x,ls,u['tick'])
        mid,r = solve(m,u,'advance',dict(opening=pin(u),dt_ns=half))
        need(not r['reset'] and mid['tick']==u['tick']+half,'unpaid reset or clock')
        patch.audit(m,u,mid,r)
        if observe is not None:
            observe(grid,u,r,hydro.start)
        old,change = patch.project(m,wet,mid)
        records.append(r)
        changes.append(change)
    reg = registers(grid,state['tick'],half,records,hydro.correction)
    return old,dict(micro=records,basin=changes,register=reg)


def interval(patch,state):
    """Keep both halves atomic on failure, as in ClockFront."""
    from src.r02_epoch_ledger import pin
    windows,rejected = [],[]
    def pay(old,dt):
        before = pin(old)
        try:
            new,r = window(patch,old,dt)
        except ValueError as exc:
            if str(exc) not in ('CFL','macro CFL') or dt%4:
                raise
            reason = str(exc)
        else:
            need(pin(old)==before and new['tick']==old['tick']+dt,'mutated input or time')
            windows.append(r)
            return new
        need(pin(old)==before,'rejected input')
        rejected.append([old['tick'],dt,reason])
        return pay(pay(old,dt//2),dt//2)
    new = pay(state,NS)
    need(len(windows)==len(rejected)+1 and new['tick']==state['tick']+NS,'clock closure')
    return new,dict(windows=windows,rejected=rejected)


class SeaCoast(CoastalAMR):
    def __init__(self,root,factor,*,cached=False):
        super().__init__(root,factor)
        # Authenticate the inherited finite-inventory and connectivity dependency.
        import sys
        from coast_screen import I71
        from run_common import sha
        need(sha(root/'I71/finite_reservoir.py')==I71,'I71 source')
        sys.path.insert(0,str(root/'I71'))
        from src.r02_joint_checkpoint import wire
        self.step = transport(root,self.base.core)
        self.patch = lru_cache(maxsize=6)(
            lambda mask:Patch(self.grid(mask),self.step,self.audit,cached))
        self.initial.update(wet=sorted(k for k,v in zip(self.base.keys,self.base.sea,strict=True) if v),
                            head_m=wire(F(0)))
        self.patch(frozenset()).verify_projection(self.initial)

    def current(self,s):
        need(s['driver']==self.initial['driver'] and type(s['tick']) is int and
             s['tick']==s['physical']['tick'] and type(s['epoch']) is int and
             s['epoch']>=0 and s['wet']==sorted(set(s['wet'])),'coast state')
        return self.patch(decode(s['mask'],5*self.factor))

    def __call__(self,s,kind,q):
        from src.r02_epoch_ledger import pin
        from transfer import remap
        need(q['opening']==pin(s),'stale coast input')
        patch = self.current(s)
        if kind=='remap':
            before = patch.verify_projection(s)
            dest = self.patch(decode(q['mask'],5*self.factor))
            wet = inherit(before,dest.grid,set(s['wet']))
            after = dest.support(frozenset(wet))
            u,r = remap(before,after,s['physical'])
            new = dict(s,physical=u,mask=q['mask'],epoch=s['epoch']+1,wet=wet)
            dest.verify_projection(new)
            return new,r
        need(kind=='advance' and q['dt_ns']==NS,'macro clock')
        old = patch.pack(s['physical'],s['wet'],s['head_m'])
        if s['mask']:
            new,r = interval(patch,old)
        else:
            patch.verify_projection(s)
            m = patch.view(frozenset(s['wet']))
            u = patch.compact.inner(old['core'])
            mid,row = patch.step(m,u,kind,dict(opening=pin(u),dt_ns=NS))
            patch.audit(m,u,mid,row)
            new,change = patch.project(m,frozenset(s['wet']),mid)
            r = dict(uniform=row,basin=change)
        return dict(s,physical=new['core'],wet=new['wet'],head_m=new['head_m'],
                    tick=new['tick']),r


class SeaFront(Front):
    controller = POLICY

    def __init__(self,root,factor,*,cached=False):
        self.coast = SeaCoast(root,factor,cached=cached)
        self.initial = dict(self.coast.initial,controller=POLICY,pending=False)

    def plan(self,s):
        from src.r02_epoch_ledger import pin
        need(set(s)==set(self.initial) and s['controller']==POLICY and
             type(s['pending']) is bool and s['tick']<1000*NS,'free front state')
        inner = {k:s[k] for k in self.coast.initial}
        decision = None
        if not s['pending']:
            patch = self.coast.current(inner)
            def grid(mask):
                need(mask==patch.grid.mask,'selection support')
                return patch.support(frozenset(s['wet']))
            target,decision = select(SimpleNamespace(factor=self.coast.factor,grid=grid),inner,oriented=outward_normal)
            if target!=s['mask']:
                return 'remap',dict(opening=pin(s),mask=target),inner,decision
        return 'advance',dict(opening=pin(s),dt_ns=NS),inner,decision

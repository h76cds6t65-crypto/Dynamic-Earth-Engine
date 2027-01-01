# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Finite connected reservoir on the native I73 grid. See SEA.md."""
from copy import copy
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent

from compact import reduce_rows
from finite_window import load
from run_common import need, load_audit

MODEL = 'i73-native-free-basin-v1'
UNIFORM = '5947fead200b121438d23db6c31b0f7c191b1f937573c7c45f5b8e494f1d9586'


def transport(root, core):
    """Specialize the pinned step locally. Remove only the prescribed reset."""
    from prepare_uniform import build
    with TemporaryDirectory() as d:
        p = Path(d)/'uniform.py'
        need(build(root/'I62/overlay/bounded.py',p)==UNIFORM,'transport template')
        text = p.read_text()
    start = text.index('    def __call__(self,s,kind,q):')
    a = text.index('            if not self.sea[i]:continue',start)
    b = text.index('        require(all(sum(r[j] for r in z)',a)
    need(text[a:b].count('reset.append')==1 and text.count('def __call__')==1,
         'unexpected reset section')
    namespace = dict(type(core).__call__.__globals__)
    exec(compile(dedent(text[start:a]+text[b:]),'<I73 closed transport>','exec'),namespace)
    return namespace['__call__']


def partition(total, weights):
    """Stable integer apportionment with signed aggregate and subunit error."""
    need(type(total) is int and weights and all(w>0 for w in weights.values()),'mix weights')
    sign = -1 if total<0 else 1
    scale = F(abs(total),sum(weights.values()))
    ideal = {k:scale*w for k,w in weights.items()}
    out = {k:int(v) for k,v in ideal.items()}
    rest = abs(total)-sum(out.values())
    for k in sorted(out,key=lambda k:(out[k]-ideal[k],k))[:rest]:
        out[k] += 1
    need(sum(out.values())==abs(total) and all(abs(out[k]-v)<1 for k,v in ideal.items()),
         'mix rounding')
    return {k:sign*v for k,v in out.items()}


def connected(graph, bed, head):
    """I72 face flood with exact positive depth and fixed, physical seeds."""
    from src.spatial import ocean_mask
    wet = set(ocean_mask({k:int(z>=head) for k,z in bed.items()},0,graph))
    need(wet,'no wet ocean seed')
    return frozenset(wet)


def balance(graph, bed, area, available, wet):
    """Solve the active-set storage equation without paying intermediate trials."""
    seen = set()
    while wet not in seen:
        need(wet and len(seen)<=2*len(bed),'ocean support limit')
        seen.add(wet)
        head = sum((available[k]+bed[k]*area[k] for k in wet),F(0))/sum(area[k] for k in wet)
        nxt = connected(graph,bed,head)
        if nxt==wet:
            seed = min(wet.intersection(graph[1]))
            component = (graph[0],{seed},*graph[2:])
            need(connected(component,bed,head)==wet,'separate marine components')
            volumes = {k:(head-bed[k])*area[k] for k in sorted(wet)}
            need(min(volumes.values())>0 and sum(volumes.values())==sum(available[k] for k in wet),
                 'basin capacity')
            return head,volumes,len(seen)
        wet = nxt
    raise ValueError('unresolved spill or pore deficit')


def mix(rows, tags, volumes):
    """Rows carry water, two extensive momenta, suspension and pore water."""
    from bounded import MOM, NG
    from friction import kinetic
    from src.r02_integer_solid_remap import integer_partition
    from src.r02_joint_checkpoint import wire
    need(rows.keys()==volumes.keys()==tags.keys(),'mix domain')
    out = []
    for j,unit in ((1,MOM),(2,MOM),(3,NG)):
        n = sum(row[j]*unit for row in rows.values())
        need(n.denominator==1,'mix lattice')
        out.append(partition(int(n),volumes))
    sx,sy,solid = out
    amount = sum(tags.values())
    carrier = {k:F(v) for k,v in solid.items()}
    need(all(0<=tags[k]<=rows[k][3]*NG for k in rows),'opening tag')
    tag = integer_partition(amount,carrier)
    total = sum(carrier.values())
    need(all(0<=tag[k]<=v and (not total or abs(tag[k]-v*amount/total)<1)
             for k,v in carrier.items()),'closing tag')
    result = {k:(v,F(sx[k],MOM),F(sy[k],MOM),F(solid[k],NG)) for k,v in volumes.items()}
    before,after = (sum(kinetic(r[0],r[1:3]) for r in x.values()) for x in (rows,result))
    v = sum(volumes.values())
    q = [sum(r[j] for r in rows.values()) for j in (1,2)]
    ideal = kinetic(v,q)
    bound = sum(F(1000,MOM**2)/w for w in volumes.values())
    need(ideal<=after<=ideal+bound,'mix energy budget')
    return result,tag,wire([before,after,ideal,bound])


class FreeBasin:
    model = MODEL

    def __init__(self,root,factor,*,cached=False):
        self.compact,_ = load(root,factor)
        from forced_level import graph_for
        from src.r02_epoch_ledger import pin
        from src.r02_joint_checkpoint import wire
        from finite_reservoir import FiniteReservoir
        c = self.compact.core
        self.keys = c.keys
        self.cached = cached
        self.area = dict(zip(c.keys,c.area,strict=True))
        g = graph_for(c)
        wet = [k for k,flag in zip(c.keys,c.sea,strict=True) if flag]
        self.graph = g[0],frozenset(g[1].intersection(wet)),*g[2:]
        zero = FiniteReservoir(c,F(0))
        self.step = transport(root,c)
        self.audit,_ = load_audit(root/'I62/overlay/test_bounded.py')
        self.context = pin([self.model,self.compact.context,zero.context,sorted(self.graph[1])])
        self.initial = dict(model=self.model,context=self.context,tick=0,wet=sorted(wet),
                            head_m=wire(c.level),core=self.compact.initial)
        self.allowed = lru_cache(maxsize=8)(self._allowed)
        self.validate(self.initial)

    def _allowed(self,flags):
        from forced_level import support
        m = copy(self.compact.core)
        m.sea = flags
        return frozenset(support(m))

    def view(self,wet):
        """Separate transport mask from the obsolete fixed-level reset invariant.

        The original validator still checks all stocks, layers, feedback, tag
        capacities, impulse lattice and totals. Geometry and topology are checked
        on both equilibrated endpoints in validate(), never on an FV predictor.
        """
        core = self.compact.core
        m = copy(core)
        m.surface = copy(core.surface)
        m.sea = m.surface.sea = tuple(k in wet for k in self.keys)
        m.allowed_debts = self.allowed(m.sea)
        finite = copy(m)
        finite.sea = (False,)*len(self.keys)
        finite.check_sea = lambda ls: need(len(ls)==len(self.keys),'transport support')
        if not self.cached:
            m.validate = finite.validate
        else:
            from src.r02_epoch_ledger import canonical
            cache = {}
            def checked(state):
                raw = canonical(state)
                if raw not in cache:
                    cache[raw] = finite.validate(state)
                return cache[raw]
            m.validate = checked
        return m

    def shapes(self,ls):
        from layered import geometry
        return {k:geometry(a,b,d,self.area[k]) for k,(a,b,_),d in
                zip(self.keys,ls,self.compact.datum,strict=True)}

    def validate(self,s):
        from finite_reservoir import exact
        need(type(s) is dict and set(s)==set(self.initial) and s['model']==self.model and
             s['context']==self.context and type(s['tick']) is int and
             s['tick']==s['core']['tick'],'free surface identity')
        wet = frozenset(s['wet'])
        need(s['wet']==sorted(wet) and wet.issubset(self.area),'marine support')
        head = exact(s['head_m'])
        m = self.view(wet)
        u = self.compact.inner(s['core'])
        x,ls = m.validate(u)
        need(all(exact(u[k])==0 for k in ('sea_in','sea_out','solid_out')) and
             u['carbon_out']==0,'external transfer')
        self.check_surface(head,wet,x,ls,s['tick'])
        if not s['tick']:
            need(s==self.initial,'origin')
        return m,u,x,ls

    def check_surface(self,head,wet,x,ls,tick):
        shape = self.shapes(ls)
        bed = {k:z for k,(z,_) in shape.items()}
        need(connected(self.graph,bed,head)==wet,'ocean reachability')
        for k,row,(_,_,p) in zip(self.keys,x,ls,strict=True):
            if k in wet:
                need(row[0]==(head-bed[k])*self.area[k] and
                     (not tick or p==shape[k][1]),'ocean storage')

    def project(self,m,wet,u):
        from src.r02_joint_checkpoint import wire
        x,ls = m.validate(u)
        shape = self.shapes(ls)
        bed = {k:z for k,(z,_) in shape.items()}
        available = {k:r[0]+p-shape[k][1] for k,r,(_,_,p) in zip(self.keys,x,ls,strict=True)}
        head,volumes,trials = balance(self.graph,bed,self.area,available,wet)
        rows = {k:(*r,p) for k,r,(_,_,p) in zip(self.keys,x,ls,strict=True) if k in volumes}
        tags = {k:u['carbon'][k][1] for k in rows}
        adjusted,tag,energy = mix(rows,tags,volumes)
        stocks,layers,carbon = list(u['stocks']),list(u['layers']),dict(u['carbon'])
        shifts = []
        for i,k in enumerate(self.keys):
            if k not in adjusted:
                continue
            cap = shape[k][1]
            delta = tuple(a-b for a,b in zip((*adjusted[k],cap),rows[k],strict=True))
            shifts.append([k,wire(delta),tag[k]-tags[k]])
            stocks[i] = wire(adjusted[k])
            layers[i] = [*layers[i][:2],wire(cap)]
            carbon[k] = [carbon[k][0],tag[k]]
        flags = tuple(k in volumes for k in self.keys)
        allowed = self.allowed(flags)
        debts = {k:v for k,v in u['debts'].items() if k in allowed}
        inactive = {k:v for k,v in u['debts'].items() if k not in allowed}
        final = dict(u,stocks=stocks,layers=layers,carbon=carbon,debts=debts)
        state = dict(model=self.model,context=self.context,tick=u['tick'],wet=sorted(volumes),
                     head_m=wire(head),core=self.compact.wrap(final))
        self.validate(state)
        return state,dict(shifts=shifts,kinetic_J=energy,trials=trials,retired=inactive)

    def __call__(self,s,kind,q):
        from src.r02_epoch_ledger import pin
        need(kind=='advance' and type(q) is dict and set(q)=={'opening','dt_ns'}
             and q['opening']==pin(s) and type(q['dt_ns']) is int and
             0<q['dt_ns']<=10**6 and s['tick']+q['dt_ns']<=10**9,'operation or clock')
        m,old,_,_ = self.validate(s)
        mid,r = self.step(m,old,kind,dict(opening=pin(old),dt_ns=q['dt_ns']))
        need(not r['reset'] and 0<=r['cfl']<=0.4,'closed hydraulic step')
        self.audit(m,old,mid,r)
        state,mixing = self.project(m,frozenset(s['wet']),mid)
        return state,dict(transport=r,basin=mixing)


LOCAL = 'i73-local-free-basin-v1'


def reachable(graph,columns):
    """Flood all non-dominated open intervals. Never join disjoint levels.

    If path A's interval contains path B's at cell i, no continuation
    through B can reach a cell that A cannot reach through i.
    """
    from collections import deque
    keys,seeds,_,adjacent,_,_ = graph
    need(columns.keys()==set(keys) and set(seeds)<=columns.keys(),'column support')
    paths = {}
    queue = deque()

    def visit(k,lo,hi):
        if hi<=lo:
            return
        old = paths.get(k,())
        if any(a<=lo and b>=hi for a,b in old):
            return
        paths[k] = [(a,b) for a,b in old if not (lo<=a and hi>=b)]
        paths[k].append((lo,hi))
        queue.append((k,lo,hi))

    for k in sorted(seeds):
        visit(k,*columns[k])
    while queue:
        k,lo,hi = queue.popleft()
        if (lo,hi) not in paths[k]:
            continue
        for j in adjacent[k]:
            a,b = columns[j]
            visit(j,max(a,lo),min(b,hi))
    return frozenset(paths)


class LocalBasin(FreeBasin):
    """Resolve free surfaces and carrier return with existing sided face payments."""
    model = LOCAL

    def ocean(self,x,ls):
        shape = self.shapes(ls)
        columns = {k:(shape[k][0],shape[k][0]+row[0]/self.area[k])
                   for k,row in zip(self.keys,x,strict=True)}
        wet = reachable(self.graph,columns)
        need(wet,'no wet ocean seed')
        mean = sum(columns[k][1]*self.area[k] for k in wet)/sum(self.area[k] for k in wet)
        return mean,wet,columns

    def check_surface(self,head,wet,x,ls,tick):
        mean,live,_ = self.ocean(x,ls)
        need((head,wet)==(mean,live),'local ocean reachability or stage')

    def project(self,m,wet,u):
        from src.r02_joint_checkpoint import wire
        x,ls = m.validate(u)
        mean,live,columns = self.ocean(x,ls)
        levels = [columns[k][1] for k in live]
        allowed = self.allowed(tuple(k in live for k in self.keys))
        debts = {k:v for k,v in u['debts'].items() if k in allowed}
        retired = {k:v for k,v in u['debts'].items() if k not in allowed}
        state = dict(model=self.model,context=self.context,tick=u['tick'],wet=sorted(live),
                     head_m=wire(mean),core=self.compact.wrap(dict(u,debts=debts)))
        self.validate(state)
        return state,dict(joined=sorted(live-wet),detached=sorted(wet-live),
                          range_m=wire([min(levels),max(levels)]),retired=retired)

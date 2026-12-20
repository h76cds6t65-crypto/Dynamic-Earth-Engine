"""E017 + R02 transfer on actual coastal support. Load after I73 preflight."""
from collections import defaultdict
from fractions import Fraction as F
from functools import lru_cache

from bounded import MOM, NG, SUB, debt_key, mass
from run_common import need
from src.e017_batch_remap import remap as remap4
from src.mixed_mesh_candidate import cells, multistrip_cells, edge_index, _area2
from src.mixed_remap_candidate import State, Stock
from src.r02_epoch_ledger import pin
from src.r02_integer_solid_remap import integer_partition
from src.r02_joint_checkpoint import wire

RHO = 1000


def inside(tri, p):
    return all((b[0]-a[0])*(p[1]-a[1]) >= (b[1]-a[1])*(p[0]-a[0])
               for a,b in zip(tri,tri[1:]+tri[:1]))


@lru_cache(maxsize=3)
def quadrants(side):
    four = cells(1,1,side,{(0,0)})
    eight = multistrip_cells(1,1,side,{(0,0)})
    pairs = []
    for _,tri in four.values():
        subset = tuple(k.split('/')[1] for k,(_,poly) in eight.items()
                       if all(inside(tri,p) for p in poly))
        need(len(subset)==2 and sum(_area2(eight['r0c0/'+k][1]) for k in subset)
             ==_area2(tri)>0, 'four/fan area')
        pairs.append(subset)
    need(len({k for pair in pairs for k in pair})==8, 'four/fan coverage')
    return tuple(pairs)


def split_row(row, parts):
    """Areal projection of each ordered packet. Never mix strata."""
    x,(a,b,pore),tag = row
    need(sum(parts.values())==1 and min(parts.values())>0, 'fractional support')
    budgets = [integer_partition(value,{k:w*capacity*NG for k,w in parts.items()})
               for value,capacity in zip(tag,(mass(a+b),x[3]),strict=True)]
    def tile(k,w):
        layers = tuple(tuple((mat,v*w) for mat,v in group) for group in (a,b))
        return tuple(v*w for v in x), (*layers,pore*w), [z[k] for z in budgets]
    return {k:tile(k,w) for k,w in parts.items()}


def restrict(rows, parts):
    """Only accept a parent whose re-expansion recovers all child data."""
    first = next(iter(rows))
    x,(a,b,pore),_ = rows[first]
    w = parts[first]
    groups = tuple(tuple((mat,v/w) for mat,v in layer) for layer in (a,b))
    tags = [sum(t[j] for _,_,t in rows.values()) for j in (0,1)]
    parent = tuple(v/w for v in x), (*groups,pore/w), tags
    need(split_row(parent,parts)==rows, 'lossy coarsening: retain fine cells')
    return parent


def four_check(side,tick,history,parent,fine,coarsening):
    """Original T05 exact stock and energy check per physical T01 triangle."""
    def stock(v):
        return Stock(int(v),v-int(v))
    def values(row):
        x,(a,b,_),_ = row
        return x[0]*RHO*NG, x[3]*NG, mass(a+b)*NG, x[1]*RHO, x[2]*RHO
    water,susp,bed,east,north = values(parent)
    state = State('r0c0',F(side,1000)**2,tick,history,
                  stock(water),stock(susp),stock(bed),east,north)
    ch,rc = remap4(1,1,side,(state,),{(0,0)},indexed=True)
    leaves = {k.split('/')[1]:values(v) for k,v in fine.items()}
    for q,subset in zip(ch,quadrants(side),strict=True):
        aggregate = tuple(map(sum,zip(*(leaves[k] for k in subset),strict=True)))
        need(aggregate==(q.water.exact,q.suspended.exact,q.solid.exact,q.px,q.py),
             'E017 local mismatch')
    if coarsening:
        merged,rc = remap4(1,1,side,ch,set(),indexed=True)
        need(merged==(state,), 'E017 reverse')
    need(len(rc)==1 and all(rc[0][1][k]==0 for k in
         ('kinetic_delta_J','potential_delta_J')), 'E017 energy')


class Support:
    """Connect numbered faces to physical edges and directed operations."""
    def __init__(self,model,factor,mask):
        self.model,self.mask,self.factor = model,mask,factor
        self.side = 1000//factor
        self.mesh = model.surface.mesh
        self.index = {k:i for i,k in enumerate(model.keys)}
        self.parents = model.surface.mapping['parents']
        self.groups = model.surface.mapping['groups']
        n = 5*factor
        global_cells = multistrip_cells(n,n,self.side,mask)
        polygons = {}
        for k,i in self.index.items():
            owner,area = self.parents[k]
            r,c = divmod(owner,n)
            name = f'r{r}c{c}'+k[len(k.split('/')[0]):]
            polygons[k] = global_cells[name]
            need(F(_area2(polygons[k][1]),8_000_000)==area==model.area[i],
                 'external area')
        edges = edge_index(polygons)
        self.edges = tuple(edges)
        self.interface = {}
        self.debtmap = defaultdict(list)
        self.fine = tuple('/t' in k for k in model.keys)
        self._channels(edges)
        self.identity = pin([model.context,sorted(mask),list(model.keys),self.edges])

    def _channels(self,edges):
        m = self.model
        for i,k in enumerate(m.keys):
            pid,area = self.parents[k]
            if not m.sea[i]:
                for kind,c in [('E',0),('D',1)]:
                    key = debt_key((kind+':'+k,i,i,c,1-c))
                    self.debtmap[kind,pid].append((k,area,key))
        strips = defaultdict(list)
        for fi,((u,owners),face) in enumerate(zip(edges.items(),self.mesh.faces,strict=True)):
            i,j = face[:2]
            need(tuple(m.keys[o] for o in (i,j) if o is not None)==
                 tuple(row[0] for row in owners),'face ownership')
            if j is None:
                continue
            need(owners[0][1:]==owners[1][1:][::-1], 'opposite orientation')
            if self.fine[i]!=self.fine[j]:
                co,child = (j,i) if self.fine[i] else (i,j)
                self.interface[fi] = co,child
                strips[co,self.parents[m.keys[child]][0]].append(u)
            for a,b in ((i,j),(j,i)):
                ka,kb = m.keys[a],m.keys[b]
                pa,pb = self.parents[ka][0],self.parents[kb][0]
                # A radial edge has no counterpart in a coarsened parent.
                dest = (pa,pb) if pa!=pb else (pa,pb,ka,kb)
                span = sum(abs(y-x) for x,y in zip(*u))
                for kind,c in [('T',1),('B',0)]:
                    if kind=='B' and (m.sea[a] or m.sea[b]):
                        continue
                    key = debt_key((f'{kind}:{fi}',a,b,c,c))
                    self.debtmap[kind,*dest].append((u,span,key))
        for segments in strips.values():
            need(len(segments)==2 and segments[0][1]==segments[1][0] and
                 all(sum(abs(y-x) for x,y in zip(*u))==self.side for u in segments),
                 'subface partition')
        for rows in self.debtmap.values():
            rows.sort()
        names = [k for rows in self.debtmap.values() for _,_,k in rows]
        need(len(names)==len(set(names)) and set(names)==m.allowed_debts,
             'debt channel coverage')


def redistribute(total,items):
    need(items and 0<=total<SUB and len({a for _,a,_ in items})==1,
         'unrepresentable debt or unequal support')
    q,r = divmod(total,len(items))
    return [q+(i<r) for i in range(len(items))]


def debts(old,new,opening):
    """Preserve SUB quanta separately for each directed payment channel."""
    out,changes = {},[]
    for identity,src in old.debtmap.items():
        amounts = [opening.get(k,0) for _,_,k in src]
        if not any(amounts):
            continue
        dst = new.debtmap.get(identity,())
        total = sum(amounts)
        need(dst and sum(v for _,v,_ in src)==sum(v for _,v,_ in dst),
             'unmapped payment remainder')
        if len(src)==len(dst):
            need([i[:2] for i in src]==[i[:2] for i in dst],'debt orientation')
            values = amounts
        else:
            need(min(len(src),len(dst))==1 and amounts==redistribute(total,src),
                 'irreversible payment remainder')
            values = redistribute(total,dst)
        for (_,_,k),v in zip(dst,values,strict=True):
            if v:
                need(k not in out,'duplicate debt')
                out[k] = v
        if src!=dst:
            changes.append([list(identity),[[k,v] for (_,_,k),v in zip(src,amounts)],
                            [[k,v] for (_,_,k),v in zip(dst,values)]])
    need(sum(opening.values())==sum(out.values()),'debt total')
    return out,changes


def remap(old,new,state):
    a,b = old.model,new.model
    need(old.factor==new.factor and old.mask!=new.mask and
         a.surface.source==b.surface.source and a.level==b.level,'remap source')
    x,beds = a.validate(state)
    history = pin(state)
    src = {k:(r,bed,state['carbon'][k]) for k,r,bed in zip(a.keys,x,beds,strict=True)}
    out,changed = {},[]
    for pid,keys in old.groups.items():
        dest = new.groups[pid]
        if keys==dest:
            out.update({k:src[k] for k in keys})
            continue
        need({len(keys),len(dest)}=={1,8},'unsupported remap')
        coarsen = len(keys)==8
        coarse,fine = (new,old) if coarsen else (old,new)
        parent,children = coarse.groups[pid][0],fine.groups[pid]
        ci = coarse.index[parent]
        cm,fm = coarse.model,fine.model
        fractions = {k:fine.parents[k][1]/coarse.parents[parent][1] for k in children}
        for key,w in fractions.items():
            j = fine.index[key]
            need(fm.sea[j]==cm.sea[ci] and fm.datum[j]==cm.datum[ci]
                 and fm.target[j]==cm.target[ci]*w, 'datum, sea or layer mismatch')
        if coarsen:
            leaves = {k:src[k] for k in children}
            row = restrict(leaves,fractions)
            out[parent] = row
        else:
            row = src[parent]
            leaves = split_row(row,fractions)
            need(restrict(leaves,fractions)==row, 'refine inverse')
            if state['tick']:
                need(all((q*MOM).denominator==1 for r,_,_ in leaves.values()
                         for q in r[1:3]), 'momentum lattice: retain original grid')
            out.update(leaves)
        four_check(old.side,state['tick'],history,row,leaves,coarsen)
        changed.append([pid,keys,dest])
    feedback,moves = debts(old,new,state['debts'])
    need(set(out)==set(b.keys),'incomplete transfer')
    stocks,layers,tags = zip(*(out[k] for k in b.keys),strict=True)
    close = dict(state,model=b.initial['model'],context=b.context,stocks=wire(stocks),layers=wire(layers),
                 carbon={k:t[:] for k,t in zip(b.keys,tags,strict=True)},debts=feedback)
    b.validate(close)
    need(history==pin(state),'opening mutated')
    return close,dict(before=old.identity,after=new.identity,parents=changed,
                      feedback=moves,history=history,closing=pin(close),
                      tick=state['tick'],quadrants_verified=4*len(changed))

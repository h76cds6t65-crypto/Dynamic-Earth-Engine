"""R02-21: compatible-support dynamic-bed remap and persisted local morphodynamics.
No heterogeneous-bed coarsening, groundwater transport or authoritative migration.
"""
from dataclasses import asdict, is_dataclass
from fractions import Fraction as F
from src.r02_epoch_ledger import canonical, pin
from src.r02_epoch_physics import patch_wire, patches, fraction
from src.r02_independent_support import stitch
from src.mixed_mesh_candidate import _area2
from src.mixed_exchange_candidate import geometry_from_cells
from src.r02_joint_checkpoint import context, genesis, unstock, wire
from src.r02_epoch_remap import groups, energy
from src.r02_nonflat_feedback import bed_geometry
from src.r02_stitched_morph import advance

MODEL = 'r02-21-compatible-morph-v1'
G = F(981,100)


def encode(v):
    if is_dataclass(v):return encode(asdict(v))
    if type(v) is dict:return {k:encode(x) for k,x in v.items()}
    if type(v) in (tuple,list):return [encode(x) for x in v]
    return wire(v)


def support(pair):
    p,_,_=stitch(*pair)
    m=geometry_from_cells(p)
    if not any('/t' in k for k in m.keys) or all('/t' in k for k in m.keys):
        raise ValueError('mixed mesh required')
    return p,m


def validate(m,x,b,p,d):
    if any(type(v) is not tuple or len(v)!=len(m.keys) for v in (x,b,p,d)):
        raise ValueError('stock shape')
    if any(type(r) is not tuple or len(r)!=4 or any(type(v) is not F for v in r) or min(r[0],r[3])<0 or (not r[0] and any(r[1:])) for r in x):
        raise ValueError('surface stock')
    if any(type(v) is not F for v in b+p+d) or any(v<0 for v in b+p):
        raise ValueError('bed/pore units')
    geo=bed_geometry(m,b,d)
    if any(v>g[1] for v,g in zip(p,geo,strict=True)):raise ValueError('pore capacity')
    return geo


def remap(old,new,x,b,p,d,budget,*,indexed=True):
    if type(budget) is not F or budget<0 or type(indexed) is not bool:raise ValueError('budget/flag')
    spec=lambda a:(a.name,a.rows,a.cols,a.side,a.origin)
    if tuple(map(spec,old))!=tuple(map(spec,new)) or old==new:raise ValueError('mask-only change')
    a,m=support(old);q,n=support(new);geo=validate(m,x,b,p,d)
    source=dict(zip(m.keys,zip(x,b,p,d,geo,strict=True),strict=True))
    g0,g1=groups(a,indexed),groups(q,indexed)
    if g0.keys()!=g1.keys():raise ValueError('parent support')
    area0=dict(zip(m.keys,map(F,m.areas),strict=True));area1=dict(zip(n.keys,map(F,n.areas),strict=True))
    exact=lambda polys,k:F(_area2(polys[k][1]),8000000)
    out={};receipts=[];loss=F(0)
    for owner,keys in g0.items():
        dest=g1[owner];total=sum(area0[k] for k in keys)
        if total!=sum(area1[k] for k in dest) or sum(exact(a,k) for k in keys)!=sum(exact(q,k) for k in dest):raise ValueError('parent area')
        if keys==dest:
            for k in keys:
                if area0[k]!=area1[k] or exact(a,k)!=exact(q,k):raise ValueError('unchanged area')
                out[k]=source[k][:4]
            continue
        if {len(keys),len(dest)}!={1,8}:raise ValueError('fan8 support')
        # Do not average away bed relief or immutable datum. Different pore
        # saturation may mix only within equal-height/equal-datum support.
        if len({(source[k][3],source[k][4][0]) for k in keys})!=1:
            raise ValueError('heterogeneous bed/datum merge')
        datum,z=source[keys[0]][3],source[keys[0]][4][0]
        stock=tuple(map(sum,zip(*(source[k][0]+source[k][1:3] for k in keys))))
        for k in dest:
            w=area1[k]/total
            if w!=exact(q,k)/sum(exact(q,j) for j in dest):raise ValueError('area weight discrepancy')
            v=tuple(t*w for t in stock);out[k]=(v[:4],v[4],v[5],datum)
            if out[k][1]/(1600*area1[k])+datum!=z:raise ArithmeticError('bed height remap')
        if tuple(map(sum,zip(*(out[k][0]+out[k][1:3] for k in dest))))!=stock:raise ArithmeticError('local stock closure')
        def surface(k,row,area):
            ke,pe=energy(row,area);return ke,pe+G*z*row[0]
        e0=tuple(map(sum,zip(*(surface(k,source[k][0],area0[k]) for k in keys))))
        e1=tuple(map(sum,zip(*(surface(k,out[k][0],area1[k]) for k in dest))))
        delta=tuple(v-u for u,v in zip(e0,e1))
        if any(v>0 for v in delta):raise ArithmeticError('surface energy creation')
        loss-=sum(delta);receipts.append((owner,keys,dest,stock,delta,z,datum))
    if loss>budget:raise ValueError('surface energy budget')
    y,bn,pn,dn=map(tuple,zip(*(out[k] for k in n.keys)))
    validate(n,y,bn,pn,dn)
    if tuple(map(sum,zip(*(r+(s,t) for r,s,t in zip(x,b,p)))))!=tuple(map(sum,zip(*(r+(s,t) for r,s,t in zip(y,bn,pn))))):raise ArithmeticError('global stock closure')
    return n,y,bn,pn,dn,dict(loss=wire(loss),budget=wire(budget),parents=wire(receipts))


def state_for(pair,epoch,tick,x,b,p,d):
    return _state_for(pair,support(pair)[1],epoch,tick,x,b,p,d)


def _state_for(pair,m,epoch,tick,x,b,p,d):
    if type(epoch) is not int or epoch<0 or type(tick) is not int or not 0<=tick<2**63:raise ValueError('clock')
    geo=validate(m,x,b,p,d);z=tuple(g[0] for g in geo)
    c=context(*pair,z,epoch);genesis(c,x)
    return dict(model=MODEL,patches=[patch_wire(v) for v in pair],context=c.identity,epoch=epoch,tick=tick,stocks=wire(x),bed=wire(b),pore=wire(p),datum=wire(d),height=wire(z))


def unpack(s,*,reuse_support=False):
    pair=patches(s['patches']);x=unstock(s['stocks'])
    b,p,d=(tuple(fraction(v) for v in s[k]) for k in ('bed','pore','datum'))
    if reuse_support:
        m=support(pair)[1];want=_state_for(pair,m,s['epoch'],s['tick'],x,b,p,d)
    else:
        want=state_for(pair,s['epoch'],s['tick'],x,b,p,d);m=support(pair)[1]
    if canonical(want)!=canonical(s):raise ValueError('morph state identity')
    return pair,m,x,b,p,d


class MorphModel:
    def __init__(self,*,indexed=True,reuse_support=False,ratio=1):
        self.indexed=indexed;self.reuse_support=reuse_support;self.ratio=ratio

    def __call__(self,s,kind,req):
        pair,m,x,b,p,d=unpack(s,reuse_support=self.reuse_support)
        if req.get('opening')!=pin(s):raise ValueError('stale morph opening')
        if kind=='advance':
            dt=req.get('dt_ns')
            if set(req)!={'opening','dt_ns'} or type(dt) is not int or dt<=0 or dt%2 or s['tick']+dt>=2**63:raise ValueError('two-step window clock')
            r,a,_=advance(pair,m,x,b,p,d,F(dt,2*10**9),tick=s['tick'],ratio=self.ratio)
            return state_for(pair,s['epoch'],s['tick']+dt,*r[:3],d),dict(physical=encode(r),audit=a,start=s['tick'],end=s['tick']+dt,epoch=s['epoch'],context=s['context'])
        if kind!='remap' or set(req)!={'opening','patches','budget'}:raise ValueError('remap fields')
        dest=patches(req['patches']);_,y,bn,pn,dn,r=remap(pair,dest,x,b,p,d,fraction(req['budget']),indexed=self.indexed)
        return state_for(dest,s['epoch']+1,s['tick'],y,bn,pn,dn),dict(remap=r,world_tick=s['tick'],old_context=s['context'])

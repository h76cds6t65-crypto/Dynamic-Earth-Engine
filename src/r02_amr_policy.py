"""R02-24 bounded deterministic mask policy, not calibrated error estimation."""
from dataclasses import replace
from fractions import Fraction as F
from src.r02_epoch_ledger import pin, canonical
from src.r02_epoch_morph import MorphModel, unpack, support, remap, state_for
from src.r02_epoch_physics import fraction, patch_wire
from src.r02_joint_checkpoint import wire


def scores(m, polys, x, *, indexed=True):
    owners=tuple(polys[k][0] for k in m.keys)
    h=tuple(r[0]/F(a) for r,a in zip(x,m.areas,strict=True))
    out=dict.fromkeys(sorted(set(owners)),F(0))
    if indexed:
        for i,j,_,_ in m.faces:
            if j is not None:
                v=abs(h[i]-h[j]);a,b=owners[i],owners[j]
                out[a]=max(out[a],v);out[b]=max(out[b],v)
    else:
        for o in out:
            out[o]=max((abs(h[i]-h[j]) for i,j,_,_ in m.faces if j is not None and o in (owners[i],owners[j])),default=F(0))
    return out


def policy(pair, *, low, high, budget, max_cells, min_fine, cooldown_ns, protected=()):
    if any(type(v) is not F for v in (low,high,budget)) or not 0<=low<high or budget<0:
        raise ValueError('policy thresholds')
    if any(type(v) is not int for v in (max_cells,min_fine,cooldown_ns)) or min_fine<1 or cooldown_ns<1:
        raise ValueError('policy limits')
    fine={f'{p.name}:r{r}c{c}' for p in pair for r,c in p.mask}
    if type(protected) is not tuple or any(type(v) is not str for v in protected) or len(set(protected))!=len(protected) or not set(protected)<=fine:
        raise ValueError('protected parents')
    if not min_fine<=len(fine) or max_cells<len(support(pair)[1].keys):raise ValueError('initial resolution')
    return dict(low=wire(low),high=wire(high),budget=wire(budget),max_cells=max_cells,min_fine=min_fine,cooldown_ns=cooldown_ns,protected=sorted(protected))


def initial(s, config):
    pair,*_=unpack(s)
    if (s['epoch'],s['tick'])!=(0,0):raise ValueError('policy genesis clock')
    want=policy(pair,low=fraction(config['low']),high=fraction(config['high']),budget=fraction(config['budget']),max_cells=config['max_cells'],min_fine=config['min_fine'],cooldown_ns=config['cooldown_ns'],protected=tuple(config['protected']))
    if canonical(want)!=canonical(config):raise ValueError('policy config')
    return dict(physical=s,policy=want,spent=wire(F(0)),last=None)


def rank(pair,score,cfg,nc):
    """Shared deterministic regional policy ordering and resolution constraints."""
    fine=sum(len(v.mask) for v in pair);rows=[];blocked=[]
    low,high=fraction(cfg['low']),fraction(cfg['high'])
    for i,v in enumerate(pair):
        for r in range(v.rows):
            for c in range(v.cols):
                k=(r,c);o=f'{v.name}:r{r}c{c}';q=score[o];isfine=k in v.mask
                if isfine and q<=low:
                    if o in cfg['protected'] or fine<=cfg['min_fine']:
                        blocked.append((o,'resolution floor'));continue
                    rows.append((0,q,o,i,k))
                elif not isfine and q>=high:
                    if nc+7>cfg['max_cells'] or fine+1==len(score):
                        blocked.append((o,'resolution cap'));continue
                    rows.append((1,-q,o,i,k))
    return sorted(rows),blocked


def choose(s, *, indexed=True):
    phys=s['physical'];cfg=s['policy'];pair,m,x,b,p,d=unpack(phys)
    remaining=fraction(cfg['budget'])-fraction(s['spent'])
    if remaining<0:raise ValueError('policy overspend')
    if s['last'] is not None and phys['tick']-s['last']<cfg['cooldown_ns']:return None,('cooldown',)
    polys,_=support(pair);score=scores(m,polys,x,indexed=indexed)
    rows,blocked=rank(pair,score,cfg,len(m.keys))
    # Coarsen first to free capacity, then largest depth jump; canonical ties.
    for mode,_,o,i,k in sorted(rows):
        dest=tuple(replace(v,mask=v.mask-{k} if mode==0 else v.mask|{k}) if j==i else v for j,v in enumerate(pair))
        try:n,y,bn,pn,dn,receipt=remap(pair,dest,x,b,p,d,remaining)
        except ValueError as e:
            if str(e) not in ('heterogeneous bed/datum merge','surface energy budget','mixed mesh required'):raise
            blocked.append((o,str(e)));continue
        loss=fraction(receipt['loss'])
        new=state_for(dest,phys['epoch']+1,phys['tick'],y,bn,pn,dn)
        assert len(n.keys)<=cfg['max_cells'] and loss<=remaining
        return (new,receipt,o,'coarsen' if mode==0 else 'refine',wire(score[o])),tuple(blocked)
    return None,tuple(blocked)


class AMRModel:
    def __init__(self,*,indexed=True,ratio=1):self.indexed=indexed;self.physics=MorphModel(ratio=ratio)

    def __call__(self,s,kind,req):
        if req.get('opening')!=pin(s):raise ValueError('stale policy opening')
        phys=s['physical']
        if kind=='advance' and set(req)=={'opening','dt_ns'}:
            new,receipt=self.physics(phys,kind,dict(opening=pin(phys),dt_ns=req['dt_ns']))
            return dict(s,physical=new),receipt
        if kind!='remap' or set(req)!={'opening'}:raise ValueError('policy request')
        selected,blocked=choose(s,indexed=self.indexed)
        if selected is None:raise ValueError('no eligible policy transition')
        new,r,o,mode,score=selected
        spent=fraction(s['spent'])+fraction(r['loss'])
        return dict(s,physical=new,spent=wire(spent),last=phys['tick']),dict(remap=r,parent=o,mode=mode,score=score,blocked=blocked)

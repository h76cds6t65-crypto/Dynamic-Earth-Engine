"""I20 actual packet-aware AMR on the same I19 world authority.

Reuse R02-24 depth scores/rank, R02-17 energy/grouping and I19 exact packet
geometry. Native mask remains fixed; one regional fan8 parent per transition.
Strict homogeneous normalized packet profiles/datum/target before coarsening.
"""
from dataclasses import replace
from fractions import Fraction as F
from src.r02_epoch_physics import patches,patch_wire,fraction
from src.r02_epoch_ledger import pin
from src.r02_epoch_remap import groups,energy
from src.r02_amr_policy import scores,rank
from src.r02_epoch_morph import support,G
from src.r02_joint_checkpoint import wire
from src.m1_native_fixed_exchange import prepared,mesh_for,inventory_rows
from src.m1_native_packet_morph import packets,row_for,mass

def owner(k):return k.split('/t')[0]

def profile(r,a):
    return (r['datum'],r['height'],fraction(r['target'])/a,
        tuple((p,m/a) for p,m in packets(r['active']) if m),
        tuple((p,m/a) for p,m in packets(r['substrate']) if m))

def change(s,dest,budget,*,opening=None,indexed=True):
    if type(budget) is not F or budget<0 or type(indexed) is not bool:raise ValueError('packet remap budget')
    ctx,x,b,p,c=prepared(s) if opening is None else opening;m=ctx.mesh
    pair=patches(s['patches'])
    spec=lambda v:(v.name,v.rows,v.cols,v.side,v.origin)
    if tuple(map(spec,pair))!=tuple(map(spec,dest)) or sum(len(a.mask^b.mask) for a,b in zip(pair,dest,strict=True))!=1:raise ValueError('one mask-only parent')
    # Reuse original mixed-regional support restrictions before seam stitching.
    support(dest)
    n,seams,g=mesh_for(s['factor'],dest,s['interface'])
    old=groups({k:(owner(k),None) for k in m.keys},indexed)
    new=groups({k:(owner(k),None) for k in n.keys},indexed)
    if old.keys()!=new.keys():raise ValueError('packet parent support')
    area=dict(zip(m.keys,map(F,m.areas),strict=True));na=dict(zip(n.keys,map(F,n.areas),strict=True))
    source=dict(zip(m.keys,zip(x,s['static'],c,strict=True),strict=True))
    out={};rows=[];loss=F(0)
    for o,ks in old.items():
        ds=new[o];total=sum(area[k] for k in ks)
        if total!=sum(na[k] for k in ds):raise ArithmeticError('packet parent area')
        if ks==ds:
            for k in ks:
                if area[k]!=na[k]:raise ArithmeticError('unchanged area')
                out[k]=source[k]
            continue
        if o.startswith('native:') or {len(ks),len(ds)}!={1,8}:raise ValueError('packet fan8 support')
        k0=ks[0];r=source[k0][1];pr=profile(r,area[k0])
        if any(profile(source[k][1],area[k])!=pr for k in ks):raise ValueError('heterogeneous packet/datum merge')
        stock=tuple(map(sum,zip(*(source[k][0] for k in ks))))
        tags=tuple(map(sum,zip(*(source[k][2] for k in ks))))
        pw=sum(fraction(source[k][1]['pore']) for k in ks)
        for k in ds:
            a=na[k];v=a/total
            nr=row_for(dict(r,target=wire(pr[2]*a)),tuple((p,q*a) for p,q in pr[3]),tuple((p,q*a) for p,q in pr[4]),pw*v,a)
            if nr['height']!=r['height']:raise ArithmeticError('packet elevation remap')
            out[k]=(tuple(q*v for q in stock),nr,tuple(q*v for q in tags))
        # The normalized ordered profiles preserve each class/layer mass and
        # target; independently check local carrier sums and surface energy.
        def sums(table,keys):
            return tuple(map(sum,zip(*(table[k][0]+(fraction(table[k][1]['bed']),fraction(table[k][1]['pore']),fraction(table[k][1]['target']))+table[k][2] for k in keys))))
        if sums(source,ks)!=sums(out,ds):raise ArithmeticError('packet local stocks')
        def e(table,keys,areas):
            return tuple(map(sum,zip(*(energy(table[k][0],areas[k]) for k in keys))))
        delta=tuple(b-a for a,b in zip(e(source,ks,area),e(out,ds,na)))
        if any(v>0 for v in delta):raise ArithmeticError('surface energy creation')
        loss-=sum(delta);rows.append((o,ks,ds,stock,tags,pw,delta))
    if loss>budget:raise ValueError('surface energy budget')
    y,columns,tags=map(tuple,zip(*(out[k] for k in n.keys)))
    nxt=dict(s,patches=[patch_wire(v) for v in dest],support=g,static=list(columns),stocks=wire(y),carbon=wire(tags),epoch=s['epoch']+1)
    nxt['context']=pin([s['factor'],nxt['patches'],s['interface'],g,nxt['static'],s['provenance']])
    a=s['packet_amr'];nxt['packet_amr']=dict(a,spent=wire(fraction(a['spent'])+loss),last=s['tick'])
    retired=None
    if 'precision_c1' in s:
        from src.m1_local_feedback import retire
        nxt['precision_c1'],retired=retire(s['precision_c1'],n.keys)
    newctx,yn,bn,pn,cn=prepared(nxt)
    if inventory_rows(x,b,p,c,s.get('regional_open'))!=inventory_rows(yn,bn,pn,cn,nxt.get('regional_open')) or s.get('regional_open')!=nxt.get('regional_open'):raise ArithmeticError('packet remap global stocks')
    if s['tick']!=nxt['tick'] or len(rows)!=1:raise ArithmeticError('packet transition identity')
    receipt=dict(loss=wire(loss),budget=wire(budget),parents=wire(rows),old_context=s['context'],new_context=nxt['context'],old_support=s['support'],new_support=g,old_cells=len(m.keys),new_cells=len(n.keys),world_tick=s['tick'])
    if retired is not None:receipt['retired_local_credits']=retired
    return nxt,receipt

def choose(s,*,indexed=True,reuse_opening=True):
    if 'packet_amr' not in s:raise ValueError('packet AMR disabled')
    a=s['packet_amr'];cfg=a['policy']
    if a['last'] is not None and s['tick']-a['last']<cfg['cooldown_ns']:return None,('cooldown',)
    opening=prepared(s);ctx,x,*_=opening;m=ctx.mesh;pair=patches(s['patches'])
    allscores=scores(m,{k:(owner(k),None) for k in m.keys},x,indexed=indexed)
    score={k:v for k,v in allscores.items() if not k.startswith('native:')}
    rows,blocked=rank(pair,score,cfg,sum(not k.startswith('native:') for k in m.keys))
    remaining=fraction(cfg['budget'])-fraction(a['spent'])
    for mode,_,o,i,k in rows:
        dest=tuple(replace(v,mask=v.mask-{k} if mode==0 else v.mask|{k}) if j==i else v for j,v in enumerate(pair))
        try:nxt,r=change(s,dest,remaining,opening=opening if reuse_opening else None,indexed=indexed)
        except ValueError as e:
            if str(e) not in ('heterogeneous packet/datum merge','surface energy budget','mixed mesh required'):raise
            blocked.append((o,str(e)));continue
        return (nxt,dict(remap=r,parent=o,mode='coarsen' if mode==0 else 'refine',score=wire(score[o]),blocked=wire(blocked))),tuple(blocked)
    return None,tuple(blocked)

def remap(s,req):
    if set(req)!={'opening'} or req['opening']!=pin(s):raise ValueError('packet remap opening')
    selected,_=choose(s)
    if selected is None:raise ValueError('no eligible packet transition')
    return selected

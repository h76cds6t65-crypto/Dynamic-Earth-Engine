"""I14: one adjacent mixed-grid coastal candidate with prescribed exterior stage.
Native schema21 coast remains a separate reference. No fabricated injection,
finite ocean momentum, multirate open boundary or distributed worker claim.
"""
from fractions import Fraction as F
from src.r02_epoch_physics import fraction
from src.r02_epoch_morph import unpack,state_for,encode,support
from src.r02_independent_support import adjacency
from src.mixed_mesh_candidate import edge_index
from src.r02_nonflat_feedback import advance_open
from src.r02_joint_checkpoint import wire,context
from src.r02_carbon_carriers import CarbonModel,advect,exchange,decode
from src.r02_stitched_morph import audit_regions
from src.r02_regional_workers import advance as regional_advance
from src.r02_epoch_ledger import pin
from src import m1_finite_ocean as finite


def boundary(pair,m,config):
    if type(config) is dict and 'pool' in config:
        faces={};exterior={}
        for cfg in finite.prescribed(config):
            f,e=boundary(pair,m,cfg)
            if set(faces)&set(f):raise ValueError('duplicate finite exterior face')
            faces.update(f);exterior.update(e)
        return faces,exterior
    if type(config) is not dict or set(config)!={'patch','stage','sediment','dissolved','solid_fraction'}:
        raise ValueError('regional open config')
    if config['patch'] not in {p.name for p in pair}:raise ValueError('coastal patch')
    stage,sed,diss,solid=map(fraction,(config['stage'],config['sediment'],config['dissolved'],config['solid_fraction']))
    if min(sed,diss,solid)<0 or solid>1:raise ValueError('exterior concentrations')
    axis,line,lo,hi,left,right=adjacency(*pair)
    patch=left if left.name==config['patch'] else right
    bound=patch.bounds()
    outer=bound[2*axis] if patch is left else bound[2*axis+1]
    polys,mesh=support(pair)
    if mesh!=m:raise ValueError('regional open support')
    faces={}
    for i,(edge,owners) in enumerate(edge_index(polys).items()):
        if len(owners)==1 and all(v[axis]==outer for v in edge):
            cell,j=m.faces[i][:2]
            if j is not None or m.keys[cell].split(':')[0]!=patch.name:raise ValueError('exterior face owner')
            faces[i]=(stage,sed)
    if not faces:raise ValueError('empty exterior support')
    return faces,{i:(diss,solid) for i in faces}


def advance(s,dt_ns,config,*,workers=None,opening=None,worker_pids=None):
    model=CarbonModel();prepared=model.prepare(s,dict(opening=pin(s)))
    mode,base,old,pair,m,x,b,p,d,c=prepared
    if mode!='amr' or type(dt_ns) is not int or dt_ns<=0 or dt_ns%2 or old['tick']+dt_ns>=2**63:
        raise ValueError('open AMR window')
    faces,exterior=boundary(pair,m,config)
    hydraulic=None
    if workers is not None:
        if opening is None or worker_pids is None:raise ValueError('open worker context')
        def hydraulic(mesh,stocks,step,heights):
            ctx=context(*pair,heights,old['epoch'])
            if mesh!=ctx.mesh or step!=F(dt_ns,2*10**9) or set(workers)!=set(ctx.plan.owners):raise ValueError('open worker coverage')
            result,ids=regional_advance(ctx,stocks,dt_ns//2,2,start=old['tick'],workers=workers,opening=opening,boundary=faces)
            worker_pids.update(ids)
            return result
    r=advance_open(m,x,b,p,d,F(dt_ns,2*10**9),faces,hydraulic=hydraulic)
    raw=encode(r);ctx=context(*pair,r[6],old['epoch'])
    audit=audit_regions(ctx,(x,b,p),r[:13])
    a,flows=advect(c,raw[3],b,p,exterior=exterior)
    out,local=exchange(a,m.keys,b,p,raw)
    net=-sum((sum(row[2:]) for step in flows for row in step if row[1] is None),F(0))
    if sum(map(sum,out))-sum(map(sum,c))!=net:raise ArithmeticError('open carbon balance')
    nxt=state_for(pair,old['epoch'],old['tick']+dt_ns,*r[:3],d)
    receipt=dict(physical=raw,audit=audit,start=old['tick'],end=nxt['tick'],epoch=old['epoch'],context=old['context'])
    # Exact seam records: same canonical physical face, both owners and tags.
    seams=[]
    for k,(_,_,rs,_,_) in enumerate(r[3]):
        for i,e,u,v in ctx.seams:
            seams.append(wire((k,e,u,v,rs[i][2],rs[i][3],flows[k][i][2:])))
    result=dict(base=receipt,
        carbon=dict(faces=wire(flows),local=wire(local)),open_net=wire((*r[-2],net)),
        open_faces=sorted(faces),seams=seams)
    if 'pool' in config:
        closing,ledger=finite.settle_window(config,r[-2],r[-1],flows)
        result['finite_ocean']=ledger
    return dict(s,base=dict(base,physical=nxt),carbon=wire(out)),result

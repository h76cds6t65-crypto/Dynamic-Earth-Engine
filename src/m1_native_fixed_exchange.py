"""I18 fixed-bed migration candidate: original native support and AMR share one FV mesh.

No second live native stock, no original schema21 mutation. Frozen masks, bed,
pore, packets; no rain, ocean reset, morphodynamics or dynamic AMR in this mode.
"""
from fractions import Fraction as F
from src.m1_native_interface import geometry,cell_view
from src.r02_independent_support import Patch,stitch
from src.r02_epoch_morph import unpack
from src.r02_epoch_physics import fraction,patches,patch_wire
from src.mixed_mesh_candidate import edge_index,_area2
from src.mixed_exchange_candidate import geometry_from_cells
from src.r02_shared_face import prepare,audit_partitions
from src.r02_joint_checkpoint import Context,wire,unstock
from src.r02_epoch_ledger import pin
from src.e018_subcycle import subcycle_bed
from src.r02_regional_workers import advance as worker_advance
from src.r02_carbon_carriers import decode,check,advect
from src.m1_coast_carbon import validate as validate_coast_carbon
from src import m1_native_packet_morph as morph

MODEL='m1-native-fixed-exchange-v1'

def mesh_for(factor,pair,cfg):
    g=geometry(factor,pair,cfg)
    N=Patch('native',5*factor,5*factor,1000//factor,(0,0),frozenset())
    A=next(p for p in pair if p.name==cfg['patch'])
    np,ns,_=stitch(N,A);rp,rs,_=stitch(*pair)
    # Insert both sets of seam vertices without changing parent areas.
    p={k:v for k,v in np.items() if k.startswith('native:')}
    for k,(o,poly) in rp.items():
        vertices=set(np[k][1]) if k in np else set()
        out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            out.append(a);dx,dy=b[0]-a[0],b[1]-a[1]
            def dist(v):return (v[0]-a[0])*dx+(v[1]-a[1])*dy
            out.extend(sorted((v for v in vertices if (v[0]-a[0])*dy==(v[1]-a[1])*dx and 0<dist(v)<dx*dx+dy*dy),key=dist))
        p[k]=(o,tuple(out))
        if _area2(poly)!=_area2(p[k][1]):raise ArithmeticError('regional area')
    edges=edge_index(p);m=geometry_from_cells(p)
    expected={e:frozenset((k,l)) for e,k,l in (*ns,*rs)}
    actual={e:frozenset(v[0] for v in vs) for e,vs in edges.items() if len(vs)==2 and vs[0][0].split(':')[0]!=vs[1][0].split(':')[0]}
    if expected!=actual or any(len(vs) not in (1,2) or (len(vs)==2 and vs[0][1:]!=vs[1][1:][::-1]) for vs in edges.values()):raise ValueError('combined seam ownership')
    if sum(_area2(v[1]) for v in p.values())!=sum(_area2(v[1]) for v in N.polygons().values())+sum(_area2(v[1]) for v in rp.values()):raise ArithmeticError('combined area')
    seams=[]
    for i,(e,vs) in enumerate(edges.items()):
        if e in expected:
            u,v=m.faces[i][:2]
            if v is None:raise ValueError('reflecting seam')
            seams.append((i,e,m.keys[u],m.keys[v]))
    return m,tuple(seams),pin(g)

def initial(joint,*,packet_morph=False,packet_amr=False):
    c=joint['coast']['coast'];s=joint['closed'];pair,m,x,b,p,d=unpack(s['base']['physical'])
    cfg=joint['native_interface'];f=c['factor'];mesh,seams,g=mesh_for(f,pair,cfg)
    area=F(1,f*f);rows={};static={};tags={}
    ct=validate_coast_carbon(c,joint['coast_carbon'])[0] if 'coast_carbon' in joint else tuple((F(0),)*4 for _ in c['cells'])
    for cell,t in zip(c['cells'],ct,strict=True):
        v=cell_view(cell,area);k='native:'+cell['id'];rows[k]=(fraction(v['water']),*map(fraction,v['momentum']),fraction(v['suspended']))
        static[k]=dict(height=v['height'],pore=v['pore'],bed=wire(sum(fraction(q) for _,q in v['active']+v['substrate'])),datum=v['datum'],active=v['active'],substrate=v['substrate'],target=v['target'],capacity=v['capacity'])
        tags[k]=tuple(q/F(10**12) for q in t)
    for k,a,u,bed,pore,datum,t in zip(m.keys,m.areas,x,b,p,d,decode(s['carbon']),strict=True):
        rows[k]=u;static[k]=dict(height=wire(datum+bed/(1600*F(a))),pore=wire(pore),bed=wire(bed),datum=wire(datum));tags[k]=t
    if set(rows)!=set(mesh.keys):raise ValueError('migration coverage')
    out=dict(model=MODEL,factor=f,patches=[patch_wire(v) for v in pair],interface=cfg,support=g,
        static=[static[k] for k in mesh.keys],stocks=wire(tuple(rows[k] for k in mesh.keys)),carbon=wire(tuple(tags[k] for k in mesh.keys)),tick=0,epoch=0,
        provenance=pin(joint))
    out['context']=pin([out['factor'],out['patches'],cfg,g,out['static'],out['provenance']])
    if packet_morph:
        out['packet_morph']=True;out['static']=morph.enable(out['static'],mesh.areas)
        out['context']=pin([out['factor'],out['patches'],cfg,g,out['static'],out['provenance']])
    if packet_amr:
        from src.r02_amr_policy import initial as amr_initial
        base=s['base'];amr_initial(base['physical'],base['policy'])
        out['packet_amr']=dict(policy=base['policy'],spent=wire(F(0)),last=None)
    prepared(out)
    # Explicit audit of the imported native and regional inventories.
    assert sum(v[0]+fraction(static[k]['pore']) for k,v in rows.items() if k.startswith('native:'))==F(sum(v['water_ng']+v['pore_ng'] for v in c['cells']),10**15)
    assert sum(v[3]+fraction(static[k]['bed']) for k,v in rows.items() if k.startswith('native:'))==F(sum(v['susp_ng']+sum(q for _,q in v['active']+v['substrate']) for v in c['cells']),10**12)
    return out

def prepared(s):
    if s['model']!=MODEL or type(s['epoch']) is not int or s['epoch']<0 or ('packet_amr' not in s and s['epoch']!=0) or type(s['tick']) is not int or s['tick']<0:raise ValueError('fixed state')
    pair=patches(s['patches']);m,seams,g=mesh_for(s['factor'],pair,s['interface'])
    if g!=s['support'] or s['context']!=pin([s['factor'],s['patches'],s['interface'],g,s['static'],s['provenance']]):raise ValueError('fixed context')
    if len(s['static'])!=len(m.keys):raise ValueError('fixed bed coverage')
    z,b,p=(tuple(fraction(v[k]) for v in s['static']) for k in ('height','bed','pore'))
    if 'packet_morph' in s:
        if s['packet_morph'] is not True:raise ValueError('packet mode')
        morph.validate(s['static'],m.areas,opening=s['tick']==0)
    x=unstock(s['stocks']);c=decode(s['carbon'])
    if len(x)!=len(m.keys):raise ValueError('fixed stock coverage')
    check(c,x,b,p)
    if 'packet_amr' in s:
        a=s['packet_amr'];cfg=a['policy'];spent=fraction(a['spent'])
        if s.get('packet_morph') is not True or set(a)!={'policy','spent','last'} or not 0<=spent<=fraction(cfg['budget']) or (s['epoch']==0)!=(a['last'] is None) or (a['last'] is not None and not 0<=a['last']<=s['tick']):raise ValueError('packet AMR state')
    ctx=Context(m,prepare(m,tuple(k.split(':')[0] for k in m.keys)),z,s['epoch'],seams,s['context'])
    return ctx,x,b,p,c

def inventory_rows(x,b,p,c):
    return dict(water_m3=wire(sum(v[0] for v in x)+sum(p)),solid_kg=wire(sum(v[3] for v in x)+sum(b)),carbon_kg=wire(sum(map(sum,c))),
        momentum_per_density=wire(tuple(sum(v[i] for v in x) for i in (1,2))))

def inventory(s):
    _,x,b,p,c=prepared(s)
    return inventory_rows(x,b,p,c)

def advance(s,kind,req,*,workers=None,opening=None,reuse_prepared=True,reuse_geometry=True):
    if kind!='advance' or set(req)!={'opening','dt_ns'} or req['opening']!=pin(s):raise ValueError('fixed advance only')
    dt=req['dt_ns']
    if type(dt) is not int or not 0<dt<=1000000 or dt%2:raise ValueError('fixed sync window')
    ctx,x,b,p,c=prepared(s);m=ctx.mesh
    if workers is None:
        y,log=subcycle_bed(m,x,F(dt,2*10**9),2,ctx.bed,ratio=1);pids=set()
    else:
        if set(workers)!=set(ctx.plan.owners) or opening is None:raise ValueError('fixed worker coverage')
        (y,log),pids=worker_advance(ctx,x,dt//2,2,start=s['tick'],workers=workers,opening=opening)
    audit=audit_partitions(m,log,ctx.plan)
    tags,flows=advect(c,wire(log),b,p)
    out=dict(s,stocks=wire(y),carbon=wire(tags),tick=s['tick']+dt)
    bn,pn=b,p;local=None
    if s.get('packet_morph'):
        y,columns,bn,pn,tags,local=morph.apply(ctx,s['static'],y,tags,log,F(dt,10**9),reuse_geometry=reuse_geometry)
        out.update(static=columns,stocks=wire(y),carbon=wire(tags))
        out['context']=pin([out['factor'],out['patches'],out['interface'],out['support'],columns,out['provenance']])
    if type(reuse_prepared) is not bool:raise ValueError('preparation flag')
    # Both output arrays were already checked by the shared FV/advect stages;
    # static bed and topology are unchanged. Keep a full re-preparation control.
    before,after=(inventory_rows(x,b,p,c),inventory_rows(y,bn,pn,tags)) if reuse_prepared else (inventory(s),inventory(out))
    for k in ('water_m3','solid_kg','carbon_kg'):
        if before[k]!=after[k]:raise ArithmeticError('combined fixed inventory')
    rows=[]
    for step,(_,_,rs,_,_) in enumerate(log):
        for i,e,u,v in ctx.seams:
            if u.startswith('native:') or v.startswith('native:'):
                rows.append(wire((step,e,u,v,rs[i][2],rs[i][3],flows[step][i][2:])))
    receipt=dict(start=s['tick'],end=out['tick'],physical=wire(log),carbon=wire(flows),seams=rows,audit=audit,opening=before,closing=after,mode=MODEL)
    if local is not None:receipt['packet_morph']=local
    return out,receipt,pids

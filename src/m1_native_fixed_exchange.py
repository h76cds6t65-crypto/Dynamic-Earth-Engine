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
from src.e018_subcycle import subcycle_bed,subcycle_open,validate_boundary
from src.r02_nonflat_feedback import audit_sided
from src import m1_finite_ocean as finite
from src import m1_open_region as opened
from src.r02_epoch_morph import support
from src.r02_regional_workers import advance as worker_advance
from src.r02_carbon_carriers import decode,check,advect,advect_exact
from src.m1_coast_carbon import validate as validate_coast_carbon
from src import m1_native_packet_morph as morph
from src import m1_native_forcing as forcing
from time import perf_counter
from src import m1_bounded_precision as precision
from src import m1_local_feedback as feedback

MODEL='m1-native-fixed-exchange-v1'

def mesh_for(factor,pair,cfg,*,with_edges=False):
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
    result=m,tuple(seams),pin(g)
    return (*result,tuple(edges)) if with_edges else result


def exterior_for(pair,m,edges,cfg):
    # Reuse the regional exterior policy, then map exact physical edge keys
    # into the combined topology. Never reuse stale integer face IDs.
    finite.unpack(cfg)
    polys,regional=support(pair);old_edges=tuple(edge_index(polys))
    faces,tags=opened.boundary(pair,regional,cfg);index={e:i for i,e in enumerate(edges)}
    out={};carbon={}
    for i,v in faces.items():
        j=index.get(old_edges[i])
        if j is None or m.faces[j][1] is not None or regional.faces[i][1] is not None:
            raise ValueError('native seam also exterior boundary')
        if m.keys[m.faces[j][0]]!=regional.keys[regional.faces[i][0]] or m.faces[j][2:]!=regional.faces[i][2:] or j in out:
            raise ValueError('combined exterior face identity')
        out[j]=v;carbon[j]=tags[i]
    validate_boundary(m,out)
    return out,carbon

def initial(joint,*,packet_morph=False,packet_amr=False,packet_bedload=False,native_forcing=False,bounded_precision=False,precision_c1=False):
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
    if 'regional_open' in joint:
        if not packet_amr or not packet_morph:raise ValueError('combined finite ocean requires packet AMR')
        finite.unpack(joint['regional_open']);out['regional_open']=joint['regional_open']
    if packet_bedload:
        if not packet_morph:raise ValueError('packet bedload requires morph')
        out['packet_bedload']=True
    if native_forcing:
        if not packet_bedload or 'regional_open' not in out:raise ValueError('native forcing requires packet bedload and finite ocean')
        out['native_forcing']=dict(rain=wire(F(0)))
    if type(bounded_precision) is not bool or (bounded_precision and not packet_amr):raise ValueError('bounded precision flag')
    if bounded_precision:out['bounded_precision']=precision.initial()
    if type(precision_c1) is not bool or (precision_c1 and not (bounded_precision and packet_bedload)):raise ValueError('C1 flag')
    if precision_c1:out['precision_c1']=feedback.initial()
    prepared(out)
    # Explicit audit of the imported native and regional inventories.
    assert sum(v[0]+fraction(static[k]['pore']) for k,v in rows.items() if k.startswith('native:'))==F(sum(v['water_ng']+v['pore_ng'] for v in c['cells']),10**15)
    assert sum(v[3]+fraction(static[k]['bed']) for k,v in rows.items() if k.startswith('native:'))==F(sum(v['susp_ng']+sum(q for _,q in v['active']+v['substrate']) for v in c['cells']),10**12)
    return out

def prepared(s,*,with_exterior=False):
    if s['model']!=MODEL or type(s['epoch']) is not int or s['epoch']<0 or ('packet_amr' not in s and s['epoch']!=0) or type(s['tick']) is not int or s['tick']<0:raise ValueError('fixed state')
    pair=patches(s['patches']);m,seams,g,edges=mesh_for(s['factor'],pair,s['interface'],with_edges=True)
    if g!=s['support'] or s['context']!=pin([s['factor'],s['patches'],s['interface'],g,s['static'],s['provenance']]):raise ValueError('fixed context')
    if len(s['static'])!=len(m.keys):raise ValueError('fixed bed coverage')
    z,b,p=(tuple(fraction(v[k]) for v in s['static']) for k in ('height','bed','pore'))
    if 'native_forcing' in s and (s.get('packet_bedload') is not True or 'regional_open' not in s or set(s['native_forcing'])!={'rain'} or fraction(s['native_forcing']['rain'])<0):raise ValueError('native forcing state')
    if 'packet_bedload' in s and (s['packet_bedload'] is not True or s.get('packet_morph') is not True):raise ValueError('packet bedload state')
    if 'packet_morph' in s:
        if s['packet_morph'] is not True:raise ValueError('packet mode')
        morph.validate(s['static'],m.areas,opening=s['tick']==0)
    if 'bounded_precision' in s:
        if 'packet_amr' not in s:raise ValueError('precision requires packet AMR')
        reserve=precision.validate_state(s['bounded_precision'])
    if 'precision_c1' in s:
        if 'bounded_precision' not in s or s.get('packet_bedload') is not True:raise ValueError('C1 state')
        feedback.validate(s['precision_c1'],m.keys,reserve)
    x=unstock(s['stocks']);c=decode(s['carbon'])
    if len(x)!=len(m.keys):raise ValueError('fixed stock coverage')
    check(c,x,b,p)
    if 'packet_amr' in s:
        a=s['packet_amr'];cfg=a['policy'];spent=fraction(a['spent'])
        if s.get('packet_morph') is not True or set(a)!={'policy','spent','last'} or not 0<=spent<=fraction(cfg['budget']) or (s['epoch']==0)!=(a['last'] is None) or (a['last'] is not None and not 0<=a['last']<=s['tick']):raise ValueError('packet AMR state')
    ctx=Context(m,prepare(m,tuple(k.split(':')[0] for k in m.keys)),z,s['epoch'],seams,s['context'])
    faces=exterior=None
    if 'regional_open' in s:
        if 'packet_amr' not in s or s.get('packet_morph') is not True:raise ValueError('combined finite ocean mode')
        faces,exterior=exterior_for(pair,m,edges,s['regional_open'])
    return (ctx,x,b,p,c,faces,exterior) if with_exterior else (ctx,x,b,p,c)

def inventory_rows(x,b,p,c,ocean=None):
    w=sum(v[0] for v in x)+sum(p);solid=sum(v[3] for v in x)+sum(b);carbon=sum(map(sum,c))
    result=dict(water_m3=wire(w),solid_kg=wire(solid),carbon_kg=wire(carbon),
        momentum_per_density=wire(tuple(sum(v[i] for v in x) for i in (1,2))))
    if ocean is not None:
        pool,d,t=finite.unpack(ocean)
        result.update(water_m3=wire(w+pool.water),solid_kg=wire(solid+pool.sediment),carbon_kg=wire(carbon+d+t),
            land_water_m3=wire(w),land_solid_kg=wire(solid),land_carbon_kg=wire(carbon),
            ocean_water_m3=wire(pool.water),ocean_solid_kg=wire(pool.sediment),ocean_carbon_kg=wire(d+t))
    return result

def inventory(s):
    _,x,b,p,c=prepared(s)
    result=inventory_rows(x,b,p,c,s.get('regional_open'))
    if 'bounded_precision' in s:
        reserve=precision.validate_state(s['bounded_precision'])
        result['numerical_reserve']=wire(reserve)
        result['accounted']={k:wire(fraction(result[k])+v) for k,v in zip(precision.FIELDS,reserve)}
    return result

def advance(s,kind,req,*,workers=None,opening=None,reuse_prepared=True,reuse_geometry=True,profile=None,reuse_typed=True):
    if type(reuse_typed) is not bool:raise ValueError('typed reuse flag')
    if kind!='advance' or set(req)!={'opening','dt_ns'} or req['opening']!=pin(s):raise ValueError('fixed advance only')
    dt=req['dt_ns']
    if type(dt) is not int or not 0<dt<=1000000 or dt%2:raise ValueError('fixed sync window')
    stamp=perf_counter()
    def mark(name):
        nonlocal stamp
        now=perf_counter()
        if profile is not None:profile[name]=now-stamp
        stamp=now
    ctx,x,b,p,c,faces,exterior=prepared(s,with_exterior=True);m=ctx.mesh
    opening_x=x;rain=F(0);rainrows=[];sea=frozenset()
    if 'native_forcing' in s:
        pool,_,_=finite.unpack(s['regional_open']);stage=pool.datum+pool.water/pool.area
        sea=forcing.mask(m,s['static'],s['factor'],stage)
        x,rain,rainrows=forcing.rain(m,x,sea,dt)
    mark('prepare_and_rain')
    quantization=[] if 'precision_c1' in s else None
    if workers is None:
        y,log=(subcycle_bed(m,x,F(dt,2*10**9),2,ctx.bed,ratio=1,quantization=quantization) if faces is None else subcycle_open(m,x,F(dt,2*10**9),2,ctx.bed,faces,quantization=quantization));pids=set()
    else:
        if set(workers)!=set(ctx.plan.owners) or opening is None:raise ValueError('fixed worker coverage')
        (y,log),pids=worker_advance(ctx,x,dt//2,2,start=s['tick'],workers=workers,opening=opening,boundary=faces,quantization=quantization)
    mark('hydraulic')
    audit=audit_partitions(m,log,ctx.plan,boundary=faces)
    sided=audit_sided(m,log,boundary=faces) if reuse_typed and (s.get('packet_morph') or faces is not None) else None
    tags,flows=(advect_exact(c,log,b,p,exterior=exterior) if reuse_typed else advect(c,wire(log),b,p,exterior=exterior))
    mark('audit_and_carbon_advection')
    out=dict(s,stocks=wire(y),carbon=wire(tags),tick=s['tick']+dt)
    bn,pn=b,p;local=None
    if s.get('packet_morph'):
        y,columns,bn,pn,tags,local=morph.apply(ctx,s['static'],y,tags,log,F(dt,10**9),reuse_geometry=reuse_geometry,boundary=faces,packet_bedload=s.get('packet_bedload',False),sea=sea,_checked_sided=sided,reuse_typed=reuse_typed,quantized=quantization is not None)
        out.update(static=columns,stocks=wire(y),carbon=wire(tags))
        out['context']=pin([out['factor'],out['patches'],out['interface'],out['support'],columns,out['provenance']])
    mark('packet_source')
    if type(reuse_prepared) is not bool:raise ValueError('preparation flag')
    # Both output arrays were already checked by the shared FV/advect stages;
    # static bed and topology are unchanged. Keep a full re-preparation control.
    settlement=None
    if faces is not None:
        *_,net,gross=sided if sided is not None else audit_sided(m,log,boundary=faces)
        closing,settlement=finite.settle_window(s['regional_open'],net,gross,flows)
        out['regional_open']=closing
        carbon_net=-sum((sum(row[2:]) for step in flows for row in step if row[1] is None),F(0))
        land0,land1=inventory_rows(x,b,p,c),inventory_rows(y,bn,pn,tags)
        for k,v in zip(('water_m3','solid_kg','carbon_kg'),(net[0],net[3],carbon_net)):
            if fraction(land1[k])-fraction(land0[k])!=v:raise ArithmeticError('combined open land closure')
    reset=None
    if 'native_forcing' in s:
        y,columns,tags,pool,reset=forcing.reset(m,out['static'],y,tags,s['factor'],s['regional_open'],out['regional_open'],settlement)
        pn=tuple(fraction(r['pore']) for r in columns)
        out.update(static=columns,stocks=wire(y),carbon=wire(tags),regional_open=pool,native_forcing=dict(rain=wire(fraction(s['native_forcing']['rain'])+rain)))
        out['context']=pin([out['factor'],out['patches'],out['interface'],out['support'],columns,out['provenance']])
    before,after=(inventory_rows(opening_x,b,p,c,s.get('regional_open')),inventory_rows(y,bn,pn,tags,out.get('regional_open'))) if reuse_prepared else (inventory(s),inventory(out))
    for k in ('water_m3','solid_kg','carbon_kg'):
        if fraction(after[k])-fraction(before[k])!=(rain if k=='water_m3' else F(0)):raise ArithmeticError('combined fixed inventory')
    rows=[]
    for step,(_,_,rs,_,_) in enumerate(log):
        for i,e,u,v in ctx.seams:
            if u.startswith('native:') or v.startswith('native:'):
                rows.append(wire((step,e,u,v,rs[i][2],rs[i][3],flows[step][i][2:])))
    receipt=dict(start=s['tick'],end=out['tick'],physical=wire(log),carbon=wire(flows),seams=rows,audit=audit,opening=before,closing=after,mode=MODEL)
    if local is not None:receipt['packet_morph']=local
    if settlement is not None:receipt.update(finite_ocean=settlement,open_net=wire((*net,carbon_net)),open_faces=sorted(faces))
    if reset is not None:receipt['native_forcing']=dict(rain=wire(rain),rain_rows=rainrows,opening_sea=[m.keys[i] for i in sorted(sea)],reset=reset)
    mark('settlement_and_receipt')
    if 'bounded_precision' in s:
        out,closed,projection=precision.project(out,m,y,out['static'],tags,out.get('regional_open'),inventory_rows=inventory_rows)
        if quantization is not None:
            out,closed,local_feedback=feedback.apply(out,m,projection,set(reset['sea']) if reset is not None else set(),inventory_rows=inventory_rows)
            projection['reserve_before_feedback']=projection['reserve_close'];projection['reserve_close']=out['bounded_precision']['reserve']
            receipt['quantized_water_faces']=wire(quantization);receipt['local_feedback']=local_feedback
            prepared(out)
        receipt['closing']=closed;receipt['precision_projection']=projection
        for k,u,v in zip(precision.FIELDS,projection['reserve_open'],projection['reserve_close']):
            if fraction(closed[k])+fraction(v)-fraction(before[k])-fraction(u)!=(rain if k=='water_m3' else F(0)):raise ArithmeticError('precision accounted closure')
        mark('precision_projection')
    return out,receipt,pids

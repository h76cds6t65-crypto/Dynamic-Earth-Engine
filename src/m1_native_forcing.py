"""Native connected-sea reset and rain, bounded finite-pool specialization.

Reuse spatial.ocean_mask BFS and native step/coast ordering. Native cells
only, seed actual exposed native boundary (not the stitched seam). Exact SI
rain, exact elevation/stage rather than old integer-ng/mm projection.
The same opening pool funds hydraulic and reset imports; no same-window
credit. Reset uses opening stage, not implicit closing-stage equilibrium.
"""
from fractions import Fraction as F
from src import spatial
from src.m1_finite_ocean import unpack
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from src.r02_carbon_carriers import take,check

def mask(mesh,columns,factor,stage):
    n=5*factor;g=spatial.cached_geometry(n,n,1000//factor)
    ids={k[7:]:i for i,k in enumerate(mesh.keys) if k.startswith('native:')}
    if set(ids)!=set(g[0]):raise ValueError('native forcing support')
    boundary=tuple(sorted(mesh.keys[i][7:] for i,j,*_ in mesh.faces if j is None and mesh.keys[i].startswith('native:')))
    g=(g[0],tuple(sorted(set(boundary))),*g[2:])
    z={k:fraction(columns[i]['height']) for k,i in ids.items()}
    return frozenset(ids[k] for k in spatial.ocean_mask(z,stage,g))

def rain(mesh,x,sea,dt):
    # Original native 10*dt*side_mm**2/1e6 ng; 1 m3 = 1e15 ng.
    y=[];rows=[]
    for i,(k,v,a) in enumerate(zip(mesh.keys,x,mesh.areas,strict=True)):
        q=F(dt,10**14)*F(a) if k.startswith('native:') and i not in sea else F(0)
        y.append((v[0]+q,*v[1:]))
        if q:rows.append((k,q))
    return tuple(y),sum((v for _,v in rows),F(0)),wire(rows)

def reset(mesh,columns,x,c,factor,opening,settled,hydraulic):
    pool,dc,sc=unpack(opening);p1,d1,s1=unpack(settled)
    stage=pool.datum+pool.water/pool.area
    sea=mask(mesh,columns,factor,stage)
    y=list(x);tags=list(c);cols=list(columns);rows=[]
    wi=wo=ci=co=solid=solid_c=F(0)
    concentration=dc/pool.water if pool.water else F(0)
    for i in sorted(sea):
        r=columns[i];v=x[i];a,s,b,p=c[i];oldp=fraction(r['pore']);targetp=fraction(r['capacity'])
        target=max(F(0),(stage-fraction(r['height']))*F(mesh.areas[i]))
        dw=target-v[0];dp=targetp-oldp
        def transfer(q,tag,stock):
            return q*concentration if q>=0 else -take(tag,stock,-q)
        da=transfer(dw,a,v[0]);dpc=transfer(dp,p,oldp)
        wi+=max(F(0),dw)+max(F(0),dp);wo+=max(F(0),-dw)+max(F(0),-dp)
        ci+=max(F(0),da)+max(F(0),dpc);co+=max(F(0),-da)+max(F(0),-dpc)
        solid+=v[3];solid_c+=s
        y[i]=(target,F(0),F(0),F(0));tags[i]=(a+da,F(0),b,p+dpc)
        cols[i]=dict(r,pore=wire(targetp))
        rows.append((mesh.keys[i],dw,dp,v[3],da,dpc,s,-v[1],-v[2]))
    gross=tuple(map(fraction,hydraulic['gross']))
    hc=tuple(map(fraction,hydraulic['carbon_import']))
    if gross[0]+wi>pool.water or hc[0]+ci>dc:raise ValueError('shared reservoir opening reset budget')
    nxt=dict(patches=settled['patches'],pool=dict(settled['pool'],water=wire(p1.water-wi+wo),
        sediment=wire(p1.sediment+solid),dissolved=wire(d1-ci+co),suspended=wire(s1+solid_c)))
    unpack(nxt)
    y=tuple(y);tags=tuple(tags)
    check(tags,y,tuple(fraction(r['bed']) for r in cols),tuple(fraction(r['pore']) for r in cols))
    for d in (1,2):
        if sum(v[d]-u[d] for v,u in zip(y,x,strict=True))!=sum(r[6+d] for r in rows):raise ArithmeticError('reset momentum')
    return y,cols,tags,nxt,dict(stage=wire(stage),sea=[mesh.keys[i] for i in sorted(sea)],rows=wire(rows),
        water_import=wire(wi),water_export=wire(wo),carbon_import=wire(ci),carbon_export=wire(co),
        solid_export=wire(solid),solid_carbon_export=wire(solid_c),closing=nxt)

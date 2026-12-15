"""Research-only sequential nonflat bed and finite pore feedback on fan8."""
from fractions import Fraction as F
from src.e018_subcycle import subcycle_bed, subcycle_open, validate_boundary
from src.r02_bed_exchange import source
from src.r02_exner_volume import geometry
from src.pore_water_candidate import local_capacity_exchange
from src.mixed_shear_candidate import Material, stress
from src.mixed_bed_candidate import Column, exchange


def bed_geometry(mesh, bed, datum, *, cached=True):
    if len(bed)!=len(mesh.keys) or len(datum)!=len(bed) or any(type(z) is not F for z in datum):
        raise ValueError('bed geometry shape')
    cache={};out=[]
    for a,b,z in zip(mesh.areas,bed,datum,strict=True):
        a=F(a)
        if cached and a not in cache:cache[a]=geometry(F(1),a)
        solid,pore,bulk,height=geometry(b,a,coeff=cache.get(a))
        out.append((z+height,pore))
    return tuple(out)


def pore_transfer(v,p,c0,c1,*,wetdry=False):
    """All quantities exact; only opening surface water finances infiltration."""
    if len(v)!=4 or any(type(q) is not F for q in (*v,p,c0,c1)) or v[0]<0 or (not wetdry and not v[0]) or (not v[0] and any(v[1:])) or v[3]<0:
        raise ValueError('pore stock domain')
    release,fill,pnew=local_capacity_exchange(p,c0,c1,v[0])
    water=v[0]+release-fill
    if water<0 or (not wetdry and not water):raise ValueError('fully wet pore candidate')
    removed=tuple(q*fill/v[0] if v[0] else F(0) for q in v[1:3])
    y=(water,v[1]-removed[0],v[2]-removed[1],v[3])
    if water+pnew!=v[0]+p or not 0<=pnew<=c1 or fill>v[0]:
        raise ArithmeticError('local pore water closure')
    return y,pnew,(release,fill,*removed)


def audit_sided(mesh,log,*,boundary=None):
    """Independent cell reconstruction; sum wall and bed impulses separately."""
    wall=[F(0)]*2;bed=[F(0)]*2;checks=0
    if boundary is not None:validate_boundary(mesh,boundary)
    net=[F(0)]*4;gross=[F(0)]*4
    prior=log[0][0]
    for a,b,rs,_,cfl in log:
        if prior!=a or len(rs)!=len(mesh.faces) or not 0<=cfl<=.4:
            raise ValueError('history continuity')
        delta=[[F(0)]*4 for _ in a]
        outgoing=[F(0)]*len(a)
        for k,((i,j,l,r),face) in enumerate(zip(rs,mesh.faces,strict=True)):
            if (i,j)!=face[:2] or len(l)!=4 or len(r)!=4 or any(type(v) is not F for v in l+r) or l[0]!=r[0] or l[3]!=r[3]:
                raise ValueError('sided receipt identity')
            if j is None:
                if boundary and k in boundary:
                    if l!=r:raise ValueError('open sided flux')
                    if l[0]<0 and l[3]!=l[0]*boundary[k][1]:raise ValueError('incoming tracer')
                    if l[0]>0:
                        outgoing[i]+=l[0]
                        if not a[i][0] or l[3]*a[i][0]!=l[0]*a[i][3]:raise ValueError('outgoing tracer')
                    if not l[0] and l[3]:raise ValueError('zero water tracer')
                    for d in range(4):net[d]-=l[d]
                    for d,value in enumerate((l[0],l[3])):
                        gross[2*d]+=max(F(0),-value);gross[2*d+1]+=max(F(0),value)
                else:
                    if l[0] or l[3]:raise ValueError('wall flux')
                    for d in range(2):wall[d]-=l[d+1]
            else:
                if l[0]:
                    donor=i if l[0]>0 else j;outgoing[donor]+=abs(l[0])
                    if l[3]*a[donor][0]!=l[0]*a[donor][3]:raise ValueError('donor tracer')
                elif l[3]:raise ValueError('zero water tracer')
                for d in range(2):bed[d]+=r[d+1]-l[d+1]
            for d in range(4):
                delta[i][d]-=l[d]
                if j is not None:delta[j][d]+=r[d]
        if any(v>a[i][0] for i,v in enumerate(outgoing)):raise ValueError('donor budget')
        for u,v,d in zip(a,b,delta,strict=True):
            if tuple(y-x for x,y in zip(u,v))!=tuple(d):raise ValueError('local sided closure')
            checks+=4
        prior=b
    result=tuple(wall),tuple(bed),checks
    return result+(tuple(net),tuple(gross)) if boundary is not None else result


def advance(mesh,x,bed,pore,datum,dt,*,material=Material(),cached=True):
    return _advance(mesh,x,bed,pore,datum,dt,material,cached,False,False)


def advance_wetdry(mesh,x,bed,pore,datum,dt,*,material=Material(),cached=True,reuse_geometry=False):
    """Synchronous front candidate, not multirate wet/dry admission."""
    return _advance(mesh,x,bed,pore,datum,dt,material,cached,True,reuse_geometry)


def advance_open(mesh,x,bed,pore,datum,dt,boundary,*,material=Material(),cached=True,cached_boundary=False,hydraulic=None):
    """Prescribed exterior stage with sequential bed and pore feedback."""
    validate_boundary(mesh,boundary)
    return _advance(mesh,x,bed,pore,datum,dt,material,cached,True,False,boundary=dict(boundary),cached_boundary=cached_boundary,hydraulic=hydraulic)


def _advance(mesh,x,bed,pore,datum,dt,material,cached,wetdry,reuse_geometry,*,boundary=None,cached_boundary=False,hydraulic=None):
    if hydraulic is not None and not wetdry:
        raise ValueError('custom hydraulic provider requires synchronous wetdry')
    g0=bed_geometry(mesh,bed,datum,cached=cached)
    if len(pore)!=len(bed) or any(type(p) is not F or not 0<=p<=g[1] for p,g in zip(pore,g0)):
        raise ValueError('initial pore stock')
    z0=tuple(g[0] for g in g0)
    if boundary is None:
        moved,log=(subcycle_bed(mesh,x,dt,2,z0,ratio=1 if wetdry else 2)
                   if hydraulic is None else hydraulic(mesh,x,dt,z0))
        if hydraulic is not None and (len(log)!=2 or log[0][0]!=tuple(tuple(row) for row in x) or log[-1][1]!=moved):
            raise ValueError('hydraulic window identity')
        wall,force,checks=audit_sided(mesh,log)
        net=gross=(F(0),)*4
    else:
        moved,log=(subcycle_open(mesh,x,dt,2,z0,boundary,cached_boundary=cached_boundary)
                   if hydraulic is None else hydraulic(mesh,x,dt,z0))
        if hydraulic is not None and (len(log)!=2 or log[0][0]!=tuple(tuple(row) for row in x) or log[-1][1]!=moved):
            raise ValueError('hydraulic window identity')
        wall,force,checks,net,gross=audit_sided(mesh,log,boundary=boundary)
        if gross[0]-gross[1]!=net[0] or gross[2]-gross[3]!=net[3]:raise ArithmeticError('open gross closure')
    y,b,rec,decisions,_,_=source(mesh,moved,bed,2*dt,material=material,cached=cached,wetdry=wetdry)
    g1=bed_geometry(mesh,b,datum,cached=cached)
    out=[];ps=[];prs=[];dry_deposits=[];b=list(b)
    for i,(k,a,v,p,c0,c1) in enumerate(zip(mesh.keys,mesh.areas,y,pore,g0,g1,strict=True)):
        r=rec[k]
        if c1[0]-c0[0]!=r.height_after-r.height_before or c1[0]-c0[0]!=(r.deposited-r.eroded)/(1600*F(a)):
            raise ArithmeticError('bed height closure')
        q,pnew,pr=pore_transfer(v,p,c0[1],c1[1],wetdry=wetdry)
        dry=F(0)
        if wetdry and not q[0] and q[3]:
            # Reuse T06 dry settling rule; no second pore uptake or erosion.
            dry=exchange({k:Column(F(a),0,b[i],q[3],datum[i],1600,0)},2*dt)[0][k].deposited
            b[i]+=dry;q=q[:3]+(q[3]-dry,)
        if wetdry and not q[0] and any(q[1:]):raise ArithmeticError('dry residue')
        h,qx,qy=(t/F(a) for t in q[:3]);status=stress((h,qx,qy),material).status
        if status!='SUPPORTED' and not (wetdry and status in ('DRY','UNSUPPORTED_SHALLOW')):
            raise ValueError('unsupported after pore exchange')
        if wetdry and h and qx*qx+qy*qy>(material.max_speed*h)**2:raise ValueError('UNSUPPORTED_SPEED')
        dry_deposits.append(dry)
        out.append(q);ps.append(pnew);prs.append(pr)
    out,ps,prs,b=tuple(out),tuple(ps),tuple(prs),tuple(b)
    if wetdry:
        if not reuse_geometry or any(dry_deposits):
            g1=bed_geometry(mesh,b,datum,cached=cached)
        if any(not 0<=p<=g[1] for p,g in zip(ps,g1)):raise ArithmeticError('final pore capacity')
        if any(z[0]-a[0]!=(r.deposited-r.eroded+d)/(1600*F(area)) for z,a,r,d,area in zip(g1,g0,(rec[k] for k in mesh.keys),dry_deposits,mesh.areas)):raise ArithmeticError('dry Exner closure')
    if sum(v[0] for v in out)+sum(ps)!=sum(v[0] for v in x)+sum(pore)+net[0]:raise ArithmeticError('water closure')
    if sum(v[3] for v in out)+sum(b)!=sum(v[3] for v in x)+sum(bed)+net[3]:raise ArithmeticError('solid closure')
    for d in range(2):
        if sum(v[d+1] for v in out)-sum(v[d+1] for v in x)!=wall[d]+force[d]+net[d+1]-sum(p[d+2] for p in prs):
            raise ArithmeticError('momentum ledger')
    result=out,b,ps,log,rec,prs,z0,tuple(g[0] for g in g1),wall,force,checks
    if wetdry:result+=(tuple(dry_deposits),tuple(decisions[k].status for k in mesh.keys))
    return result+(net,gross) if boundary is not None else result

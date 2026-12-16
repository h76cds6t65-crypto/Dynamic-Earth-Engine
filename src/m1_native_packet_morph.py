"""I19 adapter: reuse T06/R02 rates, M204/M216 geometry/pore and R02-25 tags.

Single quartz mass class; ordered porosity packets (not mineral fractions).
R02 cohesive stress/settling closure retained, NOT native FC/WP calibration.
No lateral bedload, groundwater flow, moving masks or exterior reservoir here.
"""
from fractions import Fraction as F
from src.m1_native_interface import PHI
from src.mixed_grain_volume_candidate import bulk_pore
from src.r02_bed_exchange import source
from src.r02_nonflat_feedback import pore_transfer,audit_sided
from src.mixed_bed_candidate import Column,exchange as bed_exchange
from src.mixed_shear_candidate import Material,stress
from src.r02_carbon_carriers import exchange as carbon_exchange,exchange_exact,check
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from src import m1_native_bedload as lateral

def mass(rows):
    return sum((m for _,m in rows),F(0))

def packets(rows):
    if type(rows) is not list:raise ValueError('packet list')
    out=tuple((p,fraction(m)) for p,m in rows)
    if wire(out)!=rows or any(type(p) is not int or not 0<=p<len(PHI) or m<0 for p,m in out):
        raise ValueError('packet fields')
    return out

def geom(active,substrate,datum,area):
    bulk=pore=F(0)
    for p,m in active+substrate:
        b,v=bulk_pore(m/F(2650),PHI[p]);bulk+=b;pore+=v
    return datum+bulk/area,pore

def layers(active,substrate,eroded,deposited,target):
    """Exact scalar specialization of native configurableFactory.layer ordering.

    Withdrawal from opening active surface, deposit porosity class 1 above
    remaining active, refill/bury at target. Merge adjacent identical classes
    only; exact same material and porosity and bulk-tag closure.
    """
    if any(type(q) is not F or q<0 for q in (eroded,deposited,target)) or eroded>mass(active):
        raise ValueError('opening active budget')
    left=eroded;rows=[]
    if deposited:rows.append((1,deposited))
    for p,m in active:
        q=min(m,left);left-=q
        if m>q:rows.append((p,m-q))
    if left:raise ArithmeticError('unpaid layer erosion')
    rows.extend((p,m) for p,m in substrate if m)
    merged=[]
    for p,m in rows:
        if merged and merged[-1][0]==p:merged[-1]=(p,merged[-1][1]+m)
        else:merged.append((p,m))
    a=[];b=[];remaining=target
    for p,m in merged:
        take=min(m,remaining);remaining-=take
        if take:a.append((p,take))
        if m>take:b.append((p,m-take))
    if mass(a)+mass(b)!=mass(active)+mass(substrate)-eroded+deposited or mass(a)!=min(target,mass(a)+mass(b)):
        raise ArithmeticError('layer mass or target')
    return tuple(a),tuple(b)

def row_for(old,active,substrate,pore,area):
    z,cap=geom(active,substrate,fraction(old['datum']),area)
    return dict(old,active=wire(active),substrate=wire(substrate),bed=wire(mass(active)+mass(substrate)),height=wire(z),capacity=wire(cap),pore=wire(pore))

def enable(static,areas):
    out=[]
    for old,a in zip(static,areas,strict=True):
        bed=fraction(old['bed']);p=fraction(old['pore'])
        if 'active' in old:
            # Keep original active target and porosity classes, including ordering.
            r=row_for(old,packets(old['active']),packets(old['substrate']),p,F(a))
        else:
            target=bed/3
            r=row_for(dict(old,target=wire(target)),((0,target),) if target else (),((0,bed-target),) if bed-target else (),p,F(a))
        if r['height']!=old['height'] or r['bed']!=old['bed']:raise ArithmeticError('migration height/bed')
        out.append(r)
    return out

def validate(rows,areas,*,opening=False):
    for r,a in zip(rows,areas,strict=True):
        if set(r)!={'height','pore','bed','datum','active','substrate','target','capacity'}:raise ValueError('column fields')
        active,substrate=packets(r['active']),packets(r['substrate'])
        target,p,cap,b=map(fraction,(r['target'],r['pore'],r['capacity'],r['bed']))
        if min(target,p,cap,b)<0 or mass(active)!=min(target,b) or row_for(r,active,substrate,p,F(a))!=r:
            raise ValueError('column identity')
        # Native genesis integer ng has bounded rounding; never increase geometry
        # to hide it. First physical source releases any excess to surface.
        if p>cap+(F(1,10**10) if opening else F(0)):raise ValueError('packet pore capacity')

def apply(ctx,static,moved,tags,log,dt,*,reuse_geometry=True,boundary=None,packet_bedload=False,sea=frozenset(),_checked_sided=None,reuse_typed=True,quantized=False):
    if type(reuse_geometry) is not bool:raise ValueError('geometry reuse flag')
    m=ctx.mesh;validate(static,m.areas,opening=True)
    b=tuple(fraction(r['bed']) for r in static);p=tuple(fraction(r['pore']) for r in static)
    # Reuse R02 source/T06 rate law with the ACTIVE mass as the donor limit.
    active=tuple(mass(packets(r['active'])) for r in static)
    if type(packet_bedload) is not bool:raise ValueError('packet bedload flag')
    if packet_bedload:
        y,erosion,deposition,bo,bi,bedfaces,bedstats=lateral.demands(m,moved,active,dt,sea=sea,quantized=quantized)
        decisions={k:stress(tuple(v[d]/F(a) for d in range(3))) for k,v,a in zip(m.keys,moved,m.areas,strict=True)}
        if any(v.status=='UNSUPPORTED_SPEED' for v in decisions.values()):raise ValueError('FC/WP source speed')
        counts=(len(decisions),)
    else:
        y,_,rec,decisions,counts,_=source(m,moved,active,dt,wetdry=True)
        erosion=tuple(rec[k].eroded for k in m.keys);deposition=tuple(rec[k].deposited for k in m.keys)
        bo=bi=(F(0),)*len(m.keys)
    out=[];columns=[];prs=[];dry=[];paid={};packet_receipts=[]
    for i,(k,area,r,u,p0) in enumerate(zip(m.keys,m.areas,static,y,p,strict=True)):
        area=F(area);e,d=erosion[i],deposition[i]
        a0,b0=packets(r['active']),packets(r['substrate'])
        a1,b1=layers(a0,b0,e+bo[i],d+bi[i],fraction(r['target']))
        n=row_for(r,a1,b1,p0,area);c0,c1=fraction(r['capacity']),fraction(n['capacity'])
        # Only the tiny original integer rounding allowance may affect opening
        # budget. Release/uptake uses actual closing capacity and opening surface.
        q,p1,pr=pore_transfer(u,p0,max(p0,c0),c1,wetdry=True)
        settled=F(0)
        if not q[0] and q[3]:
            # Existing T06 dry settling rule, no second pore fill.
            settled=bed_exchange({k:Column(area,0,mass(a1)+mass(b1),q[3],0,1600,0)},dt)[0][k].deposited
            a1,b1=layers(a1,b1,F(0),settled,fraction(r['target']));q=q[:3]+(q[3]-settled,)
        # Pore-water payment alone changes no solid geometry. Rebuild only
        # if a subsequent dry-settling payment changed the packets.
        n=dict(n,pore=wire(p1)) if reuse_geometry and not settled else row_for(r,a1,b1,p1,area)
        if not q[0] and any(q[1:]):raise ArithmeticError('dry residue')
        h,px,py=(v/area for v in q[:3]);status=stress((h,px,py),Material()).status
        if status not in ('SUPPORTED','DRY','UNSUPPORTED_SHALLOW') or (h and px*px+py*py>(Material().max_speed*h)**2):raise ValueError('source speed')
        if fraction(n['bed'])!=fraction(r['bed'])-e-bo[i]+d+bi[i]+settled:raise ArithmeticError('packet bed closure')
        paid[k]={'eroded':wire(e),'deposited':wire(d)}
        out.append(q);columns.append(n);prs.append(tuple(F(v) for v in pr));dry.append(settled)
        packet_receipts.append((k,wire(e),wire(d),wire(settled),r['height'],n['height'],r['capacity'],n['capacity']))
    out=tuple(out);bn=tuple(fraction(r['bed']) for r in columns);pn=tuple(fraction(r['pore']) for r in columns)
    validate(columns,m.areas)
    # Adapt actual source receipts to the existing R02-25 exchange contract.
    # Local source carbon ledger uses virtual bed excluding lateral movement.
    # Then pay lateral tags from the same opening bed concentration.
    local_bed=tuple(v+o-i for v,o,i in zip(bn,bo,bi,strict=True))
    if reuse_typed:
        newtags,local=exchange_exact(tags,m.keys,b,p,out,local_bed,pn,moved,paid,prs,dry)
    else:
        physical=[wire(out),wire(local_bed),wire(pn),wire(log),paid,wire(prs),None,None,None,None,None,wire(dry)]
        newtags,local=carbon_exchange(tags,m.keys,b,p,physical)
    if packet_bedload:newtags,bedcarbon=lateral.carbon_move(newtags,tags,b,bedfaces)
    wall,force,_,*external=(_checked_sided if _checked_sided is not None else audit_sided(m,log,boundary=boundary))
    net=external[0] if external else (F(0),)*4
    for d in (1,2):
        if sum(v[d] for v in out)-sum(v[d] for v in log[0][0])!=wall[d-1]+force[d-1]+net[d]-sum(r[d+1] for r in prs):
            raise ArithmeticError('packet source momentum')
    check(newtags,out,bn,pn)
    receipt=dict(packets=packet_receipts,pore=wire(prs),carbon=wire(local),decisions=[decisions[k].status for k in m.keys],source_counts=counts)
    if packet_bedload:receipt['bedload']=dict(faces=wire(bedfaces),carbon=wire(bedcarbon),opening_active=wire(active),erosion=wire(erosion),outgoing=wire(bo),incoming=wire(bi),stats=bedstats)
    return out,columns,bn,pn,newtags,receipt

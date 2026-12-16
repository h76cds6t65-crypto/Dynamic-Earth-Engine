"""I25 C0: opt-in bounded sync-boundary stock projection.
Existing binary64 flux laws and exact within-window checks are unchanged.
Numerical reserve is non-spendable; no global redistribution or error feedback
yet. Preserve exact raw-to-projected reconciliation and reject budget excess.
Not a compiled or entirely fixed-point FV solver; not production authority.
"""
from fractions import Fraction as F
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from src.r02_epoch_ledger import pin
from src.m1_native_packet_morph import packets,mass,layers,row_for,validate
from src.r02_carbon_carriers import check
from src.mixed_shear_candidate import Material,stress
from src.m1_finite_ocean import unpack

MODE='sync-stock-floor-1e12-v1'
Q=F(1,10**12)
# Numerical engineering screen, not a physical acceptance tolerance.
LIMIT=F(1,10**5)
FIELDS=('water_m3','solid_kg','carbon_kg')

def initial():
    return dict(mode=MODE,reserve=wire((F(0),)*3),impulse_units=0,windows=0)

def validate_state(v):
    if type(v) is not dict or set(v)!={'mode','reserve','impulse_units','windows'} or v['mode']!=MODE:raise ValueError('precision state')
    rs=tuple(map(fraction,v['reserve']))
    if len(rs)!=3 or any(not 0<=x<=LIMIT for x in rs) or type(v['windows']) is not int or v['windows']<0 or type(v['impulse_units']) is not int or not 0<=v['impulse_units']<=LIMIT/Q:raise ValueError('precision lifetime budget')
    return rs

def floor(x):
    if type(x) is not F or x<0:raise ValueError('projection nonnegative stock')
    return (x//Q)*Q

def signed(x):
    return floor(x) if x>=0 else -floor(-x)

def carrier(tag,stock,solid=False):
    if solid:return floor(min(tag,stock))
    return floor(tag) if stock else F(0)

def project(s,mesh,y,columns,tags,pool,*,inventory_rows):
    old=s['bounded_precision'];prior=validate_state(old)
    rows=[];ys=[];cols=[];cs=[];impulse=F(0);counts=[]
    b0=tuple(fraction(r['bed']) for r in columns);p0=tuple(fraction(r['pore']) for r in columns)
    raw=inventory_rows(y,b0,p0,tags,pool)
    for k,area,v,r,c in zip(mesh.keys,mesh.areas,y,columns,tags,strict=True):
        a=F(area);allp=packets(r['active'])+packets(r['substrate'])
        target=fraction(r['target']);paid=tuple((p,floor(m)) for p,m in allp if floor(m))
        ac,sub=layers((),paid,F(0),F(0),target)
        nr=row_for(r,ac,sub,F(0),a)
        b=fraction(nr['bed']);oldb=fraction(r['bed']);oldp=fraction(r['pore'])
        p=floor(min(oldp,fraction(nr['capacity'])));nr=dict(nr,pore=wire(p))
        nv=(floor(v[0]),signed(v[1]),signed(v[2]),floor(v[3]))
        # No silently dry momentum/sediment or positive depth below quantum.
        if v[0] and not nv[0]:raise ValueError('precision unresolved shallow water')
        if not nv[0] and any(nv[1:]):raise ValueError('precision dry residue')
        h,px,py=(q/a for q in nv[:3]);m=Material()
        if h and (px*px+py*py>(m.max_speed*h)**2 or stress((h,px,py),m).status not in ('SUPPORTED','UNSUPPORTED_SHALLOW')):raise ValueError('precision velocity bound')
        nc=(carrier(c[0],nv[0]),carrier(c[1],nv[3],True),carrier(c[2],b,True),carrier(c[3],p))
        dv=tuple(q-z for q,z in zip(v,nv));dc=tuple(q-z for q,z in zip(c,nc))
        db=oldb-b;dp=oldp-p;bound=Q*(len(allp)+2)
        if any(not 0<=q<=bound for q in (dv[0],dv[3],db,dp,*dc)) or any(abs(q)>Q for q in dv[1:3]):raise ValueError('precision local budget')
        impulse+=abs(dv[1])+abs(dv[2]);rows.append((k,dv,db,dp,dc))
        ys.append(nv);cols.append(nr);cs.append(nc);counts.append(len(allp))
    npool=pool;pool_delta=(F(0),)*4
    if pool is not None:
        p,c,d=unpack(pool);w,sed=floor(p.water),floor(p.sediment)
        if p.water and not w:raise ValueError('precision unresolved reservoir')
        cd,sd=carrier(c,w),carrier(d,sed,True)
        pool_delta=(p.water-w,p.sediment-sed,c-cd,d-sd)
        if any(not 0<=v<=Q for v in pool_delta):raise ValueError('precision exterior budget')
        npool=dict(pool,pool=dict(pool['pool'],water=wire(w),sediment=wire(sed),dissolved=wire(cd),suspended=wire(sd)))
        unpack(npool)
    ys,cs=tuple(ys),tuple(cs)
    bs=tuple(fraction(r['bed']) for r in cols);ps=tuple(fraction(r['pore']) for r in cols)
    validate(cols,mesh.areas);check(cs,ys,bs,ps)
    closing=inventory_rows(ys,bs,ps,cs,npool)
    delta=tuple(fraction(raw[k])-fraction(closing[k]) for k in FIELDS)
    dw,ds,da,db=pool_delta
    independent=(dw+sum(v[0]+p for _,v,b,p,c in rows),ds+sum(v[3]+b for _,v,b,p,c in rows),da+db+sum(sum(c) for _,v,b,p,c in rows))
    if independent!=delta or any(x<0 for x in delta):raise ArithmeticError('precision stock reconciliation')
    for d in (1,2):
        if sum(v[d] for _,v,*_ in rows)!=fraction(raw['momentum_per_density'][d-1])-fraction(closing['momentum_per_density'][d-1]):raise ArithmeticError('precision impulse reconciliation')
    reserve=tuple(a+b for a,b in zip(prior,delta))
    units=old['impulse_units']+(-(-impulse//Q))
    new=dict(mode=MODE,reserve=wire(reserve),impulse_units=units,windows=old['windows']+1)
    validate_state(new)
    nxt=dict(s,stocks=wire(ys),static=cols,carbon=wire(cs),bounded_precision=new)
    if npool is not None:nxt['regional_open']=npool
    nxt['context']=pin([nxt['factor'],nxt['patches'],nxt['interface'],nxt['support'],cols,nxt['provenance']])
    return nxt,closing,dict(mode=MODE,quantum=wire(Q),raw_closing=raw,raw_state_pin=pin(s),rows=wire(rows),pool_delta=wire(pool_delta),
        reserve_open=wire(prior),reserve_close=wire(reserve),impulse_abs=wire(impulse),impulse_units=units,packet_count=max(counts,default=0))

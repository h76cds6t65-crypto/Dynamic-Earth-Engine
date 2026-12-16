"""Scalar FC/WP source adapter for the common packet mesh.

Port of pinned m0r268_material_registry.js 9f1e130a1613baaaee41b8a272f7f1740fc966f2:
quartz-0p8mm, FC/WP, Manning shear and proportional opening E+B payment.
Rates are binary64 as in the native kernel; extensive payments are exact
Fractions. Split source uses post-hydraulic state, not native microstep timing.
No external bedload, sea mask, or claim of native trace equivalence.
"""
from fractions import Fraction as F
from math import hypot,sqrt,expm1,isfinite
from src.r02_joint_checkpoint import wire
from src.m1_quantized_payments import floor as quantize_mass,Q

G=9.81
D=.0008
R=1.65
TC=.045*1650*G*D
W=R*G*D*D/(18e-6+sqrt(.75*R*G*D**3))

def shear(v,a):
    if not v[0]:return (0.,0.)
    h=float(v[0]/a);u,w=(float(q/v[0]) for q in v[1:3])
    factor=1000*G*.025**2*hypot(u,w)/h**(1/3)
    return u*factor,w*factor

def capacity(tau):
    return 2650*3.97*max(0.,tau/(1650*G*D)-.0495)**1.5*sqrt(R*G*D**3)

def pay(active,erosion,faces,*,indexed=True):
    # A face is a single immutable demand (id, donor, receiver, mass).
    n=len(active)
    if len(erosion)!=n or any(type(v) is not F or v<0 for v in (*active,*erosion)):
        raise ValueError('opening active domain')
    by=[[] for _ in active];seen=set();rows=sorted(faces)
    for k,i,j,q in rows:
        if type(k) is not int or k in seen or not 0<=i<n or not 0<=j<n or i==j or type(q) is not F or q<0:raise ValueError('bedload face demand')
        seen.add(k);by[i].append((k,i,j,q))
    er=[];out=[F(0)]*n;inc=[F(0)]*n;paid=[];limits=0
    for i,stock in enumerate(active):
        group=by[i] if indexed else [r for r in rows if r[1]==i]
        demand=erosion[i]+sum((r[3] for r in group),F(0))
        scale=min(F(1),stock/demand) if demand else F(1)
        limits+=scale<1;er.append(erosion[i]*scale)
        for k,a,b,q in group:
            v=q*scale;out[a]+=v;inc[b]+=v;paid.append((k,a,b,v))
        if er[i]+out[i]>stock:raise ArithmeticError('joint opening active budget')
    if sum(out)!=sum(inc):raise ArithmeticError('bedload solid closure')
    return tuple(er),tuple(out),tuple(inc),tuple(sorted(paid)),limits

def demands(mesh,x,active,dt,*,indexed=True,sea=frozenset(),quantized=False):
    if len(x)!=len(active) or len(x)!=len(mesh.keys) or type(dt) is not F or dt<=0:raise ValueError('FC/WP shape')
    a=tuple(map(F,mesh.areas));tau=tuple(shear(v,s) for v,s in zip(x,a,strict=True))
    e=[];d=[];faces=[]
    for i,(v,s,t,b) in enumerate(zip(x,a,tau,active,strict=True)):
        if i in sea:
            e.append(F(0));d.append(F(0));continue
        h=float(v[0]/s)
        if h:
            e.append(b*F(-expm1(-.1*max(0.,hypot(*t)/TC-1)*float(dt))))
            d.append(v[3]*F(-expm1(-W/h*float(dt))))
        else:
            e.append(F(0));d.append(v[3])
    for k,(i,j,L,frame) in enumerate(mesh.faces):
        if j is None or i in sea or j in sea:continue
        tx=(tau[i][0]+tau[j][0])*.5;ty=(tau[i][1]+tau[j][1])*.5
        mag=hypot(tx,ty);normal=tx*frame.nx+ty*frame.ny
        if not mag or not normal:continue
        u,v=(i,j) if normal>0 else (j,i)
        if not x[u][0] or not active[u]:continue
        q=float(dt)*L*capacity(mag)*abs(normal)/mag
        if not isfinite(q) or q<0:raise ValueError('WP rate')
        if q:faces.append((k,u,v,F(q)))
    er,out,inc,paid,limits=pay(active,tuple(e),faces,indexed=indexed)
    stats=dict(limited=limits,face_demands=len(faces),shear_evals=len(tau))
    if quantized:
        raw_e,raw_d,raw_paid=er,tuple(d),paid
        er=tuple(quantize_mass(q) for q in er)
        # All dry suspension must settle; never leave dry carrier stock.
        d=tuple(quantize_mass(q) if v[0] else q for q,v in zip(d,x,strict=True))
        paid=tuple((k,i,j,quantize_mass(q)) for k,i,j,q in paid)
        out=[F(0)]*len(x);inc=[F(0)]*len(x)
        for k,i,j,q in paid:out[i]+=q;inc[j]+=q
        out,inc=tuple(out),tuple(inc)
        de=tuple(a-b for a,b in zip(raw_e,er,strict=True));dd=tuple(a-b for a,b in zip(raw_d,d,strict=True));df=tuple((k,i,j,v-q) for (k,i,j,v),(_,_,_,q) in zip(raw_paid,paid,strict=True))
        if any(not 0<=q<Q for q in (*de,*dd,*(q for _,_,_,q in df))) or any(a+b>v for a,b,v in zip(er,out,active,strict=True)):raise ArithmeticError('quantized source budget')
        stats['quantization']=dict(erosion=wire(de),deposition=wire(dd),faces=wire(df))
    y=tuple(v[:3]+(v[3]+ee-dd,) for v,ee,dd in zip(x,er,d,strict=True))
    return y,er,tuple(d),out,inc,paid,stats

def carbon_move(tags,opening,b,paid):
    # Opening uniform bulk-bed tag concentration; erosion and bedload spend
    # the same old carrier stock. No incoming/deposited carbon funds exports.
    delta=[F(0)]*len(b);rows=[]
    for k,i,j,q in paid:
        c=q*opening[i][2]/b[i] if q else F(0)
        delta[i]-=c;delta[j]+=c;rows.append((k,i,j,c))
    result=tuple((v[0],v[1],v[2]+d,v[3]) for v,d in zip(tags,delta,strict=True))
    if any(v[2]<0 for v in result) or sum(map(sum,result))!=sum(map(sum,tags)):
        raise ArithmeticError('bedload carbon closure')
    return result,tuple(rows)

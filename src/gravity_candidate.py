"""Static anchor-relative Newtonian gravity; diagnostic, not force authority."""
from math import hypot, fsum, log1p, expm1, exp
from src.deep_frame_reference import Stamp
from src.solar_thermal_candidate import real


def vector(v):
    if type(v) not in (tuple,list) or len(v)!=3: raise ValueError('vector')
    return tuple(real(x,-1e15,1e15,'coordinate') for x in v)


def coefficients(r,mu):
    d=hypot(*r)
    if not 1<=d<=1e15: raise ValueError('source separation')
    return d,tuple(x/d for x in r),mu/d**2,mu/d**3


def field(frame,stamp,sources,offsets,*,cached=True):
    if type(frame) is not str or not frame or type(stamp) is not Stamp: raise ValueError('frame/stamp')
    if type(sources) not in (list,tuple) or not sources or type(offsets) not in (list,tuple) or not offsets: raise ValueError('records')
    clean={}
    for s in sources:
        if type(s) is not dict or set(s)!={'id','offset_m','gm_m3_s2','radius_m'}: raise ValueError('source fields')
        name=s['id']
        if type(name) is not str or not name or name in clean: raise ValueError('source identity')
        r=vector(s['offset_m']);mu=real(s['gm_m3_s2'],1,1e25,'GM');radius=real(s['radius_m'],0,1e15,'radius')
        c=coefficients(r,mu)
        if c[0]<=radius: raise ValueError('anchor inside source')
        clean[name]=(r,mu,radius,c)
    ds=[vector(v) for v in offsets]; rows=[]
    for name,(r,mu,radius,c) in sorted(clean.items()):
        d,u,a,k=c; anchor=[a*x for x in u]
        tensor=[[k*(3*u[i]*u[j]-int(i==j)) for j in range(3)] for i in range(3)]
        delta=[]
        for v in ds:
            d,u,a,k=c if cached else coefficients(r,mu)
            if hypot(*v)>d/4 or hypot(*(x-y for x,y in zip(r,v)))<=radius: raise ValueError('point domain')
            w=tuple(x/d for x in v)
            q=fsum(x*x-2*x*y for x,y in zip(w,u)); e=-1.5*log1p(q)
            change=expm1(e); scale=exp(e)
            delta.append([a*(x*change-y*scale) for x,y in zip(u,w)])
        rows.append(dict(id=name,anchor_m_s2=anchor,tensor_s2_inv=tensor,delta_m_s2=delta))
    return dict(frame=frame,epoch=stamp.epoch,tick_ns=stamp.ns,offsets_m=ds,sources=rows,anchor_m_s2=[fsum(s['anchor_m_s2'][i] for s in rows) for i in range(3)],delta_m_s2=[[fsum(s['delta_m_s2'][j][i] for s in rows) for i in range(3)] for j in range(len(ds))],scope='STATIC_NONROTATING_DIAGNOSTIC_NOT_ACTIVATED')

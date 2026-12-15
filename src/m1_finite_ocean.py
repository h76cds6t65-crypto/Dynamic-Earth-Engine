"""I16 finite well-mixed stationary exterior pool on the I15 audited receipts.

One shared opening snapshot per two-microstep window. No same-window borrowing,
clipping or momentum/energy conservation claim for the reduced exterior model.
"""
from fractions import Fraction as F
from src.r02_finite_reservoir import Reservoir,settle
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire

def unpack(cfg):
    if type(cfg) is not dict or set(cfg)!={'patches','pool'}:raise ValueError('finite exterior config')
    patches=cfg['patches'];p=cfg['pool']
    if type(patches) is not list or not patches or any(type(k) is not str or not k for k in patches) or patches!=sorted(set(patches)):
        raise ValueError('finite exterior patches')
    if type(p) is not dict or set(p)!={'water','sediment','area','datum','dissolved','suspended'}:raise ValueError('finite exterior fields')
    w,s,a,z,c,d=(fraction(p[k]) for k in ('water','sediment','area','datum','dissolved','suspended'))
    pool=Reservoir(w,s,a,z)
    if min(c,d)<0 or d>s or (not w and c):raise ValueError('finite exterior carbon stock')
    return pool,c,d

def prescribed(cfg):
    p,c,d=unpack(cfg)
    return [dict(patch=k,stage=wire(p.datum+p.water/p.area),sediment=wire(p.sediment/p.water if p.water else F(0)),
        dissolved=wire(c/p.water if p.water else F(0)),solid_fraction=wire(d/p.sediment if p.sediment else F(0))) for k in cfg['patches']]

def settle_window(cfg,net,gross,flows):
    p,c,d=unpack(cfg);new=settle(p,net,gross)
    # Sum all external face receipts across every owner and microstep.
    incoming=[F(0),F(0)];outgoing=[F(0),F(0)]
    for step in flows:
        for i,j,a,b in step:
            if j is not None:continue
            for k,v in enumerate((a,b)):
                incoming[k]+=max(F(0),-v);outgoing[k]+=max(F(0),v)
    if incoming[0]>c or incoming[1]>d:raise ValueError('shared reservoir opening carbon donor budget')
    cn,dn=c-incoming[0]+outgoing[0],d-incoming[1]+outgoing[1]
    nxt=dict(patches=cfg['patches'],pool=dict(water=wire(new.water),sediment=wire(new.sediment),area=wire(new.area),datum=wire(new.datum),dissolved=wire(cn),suspended=wire(dn)))
    unpack(nxt)
    return nxt,dict(opening=cfg,closing=nxt,gross=wire(gross),carbon_import=wire(incoming),carbon_export=wire(outgoing),
        stationary_support_impulse_per_density=wire(tuple(-v for v in net[1:3])))

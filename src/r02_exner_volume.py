"""R02 isolated exact bed-volume and local finite pore diagnostics."""
from fractions import Fraction as F
from src.mixed_grain_volume_candidate import bulk_pore
from src.pore_water_candidate import local_capacity_exchange

RHO=F(2650)
PHI=1-F(1600)/RHO


def geometry(mass,area,*,coeff=None):
    if type(mass) is not F or type(area) is not F or mass<0 or area<=0:
        raise ValueError('geometry domain')
    if coeff is None:
        solid=mass/RHO
        bulk,pore=bulk_pore(solid,PHI)
        return solid,pore,bulk,bulk/area
    return tuple(mass*q for q in coeff)


def inspect(rec, surface, saturation, *, cached=True):
    """Separate counterfactual per source receipt; never commits water or bed.

    Surface volume is m3, saturation is fraction of opening pore capacity.
    Opening surface only can fund fill. Displaced water cannot finance fill.
    """
    if type(saturation) is not F or not 0<=saturation<=1 or set(rec)!=set(surface):
        raise ValueError('pore identity/saturation')
    cache={};out={}
    for k,r in rec.items():
        a=r.before.area; w=surface[k]
        if type(w) is not F or w<0 or r.after.area!=a or r.before.density!=1600 or r.after.density!=1600 or r.before.datum!=r.after.datum:
            raise ValueError('receipt geometry/water')
        if min(r.eroded,r.deposited)<0 or r.eroded>r.before.bed or r.deposited>r.before.suspended or r.after.bed!=r.before.bed+r.deposited-r.eroded or r.after.suspended!=r.before.suspended+r.eroded-r.deposited:
            raise ValueError('receipt ledger')
        if cached and a not in cache:cache[a]=geometry(F(1),a)
        c=cache.get(a)
        b=geometry(r.before.bed,a,coeff=c);t=geometry(r.after.bed,a,coeff=c)
        delta=tuple(y-x for x,y in zip(b,t));net=r.deposited-r.eroded
        if b[0]+b[1]!=b[2] or t[0]+t[1]!=t[2] or delta[0]!=net/RHO or delta[2]!=net/1600 or delta[3]!=net/(1600*a) or delta[3]!=r.height_after-r.height_before or b[3]+r.before.datum!=r.height_before or t[3]+r.after.datum!=r.height_after or b[0]+r.before.suspended/RHO!=t[0]+r.after.suspended/RHO:
            raise ArithmeticError('Exner/volume closure')
        p=saturation*b[1];req=w
        released,filled,pnew=local_capacity_exchange(p,b[1],t[1],req)
        wnew=w+released-filled
        if min(wnew,pnew)<0 or pnew>t[1] or filled>w or wnew+pnew!=w+p:
            raise ArithmeticError('pore closure')
        out[k]=(b,t,delta,p,w,released,filled,pnew,wnew,t[1]-pnew)
    return out

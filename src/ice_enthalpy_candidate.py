"""Isolated synthetic pure-water equilibrium diagnostic, not a native stock writer."""
from fractions import Fraction
from math import gcd
from src.natural import need

OWNERS=('land','snow','permafrost','floating')
# Synthetic fixed constants: nJ/ng, nJ/ng/K.
L=334

def ratio(n,d,fast):
    if fast:
        g=gcd(n,d)
        return [n//g,d//g]
    f=Fraction(n,d)
    return [f.numerator,f.denominator]

def invert(mass_ng, enthalpy_nj, owner, *, salt_ng=0, fast=True):
    need(type(mass_ng) is int and 0<mass_ng<=10**15,'mass')
    need(type(enthalpy_nj) is int,'enthalpy')
    need(type(owner) is str and owner in OWNERS,'owner')
    need(type(salt_ng) is int and salt_ng==0,'pure water only')
    cap=L*mass_ng
    need(-42*mass_ng<=enthalpy_nj<=cap+84*mass_ng,'temperature range')
    h=enthalpy_nj
    if h<0:
        phase='ice'; ice=[mass_ng,1]; liquid=[0,1]; t=ratio(10*h,21*mass_ng,fast)
    elif h>cap:
        phase='liquid'; ice=[0,1]; liquid=[mass_ng,1]; t=ratio(10*(h-cap),42*mass_ng,fast)
    else:
        phase='plateau'; ice=ratio(cap-h,L,fast); liquid=ratio(h,L,fast); t=[0,1]
    return dict(owner=owner,mass_ng=mass_ng,enthalpy_nj=h,phase=phase,ice_ng=ice,liquid_ng=liquid,offset_K=t,reference='ice_at_273.15K',scope='synthetic pure-water equilibrium only')

def advance(mass_ng,h,q,owner,*,salt_ng=0,fast=True):
    need(type(q) is int,'external heat')
    before=invert(mass_ng,h,owner,salt_ng=salt_ng,fast=fast)
    after=invert(mass_ng,h+q,owner,salt_ng=salt_ng,fast=fast)
    return dict(before=before,after=after,external_heat_nj=q,residual_nj=after['enthalpy_nj']-before['enthalpy_nj']-q)

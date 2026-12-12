"""Isolated planar dry isothermal hydrostatic column; not a weather solver."""
from math import exp, expm1
from src.solar_thermal_candidate import real


def column(p0, temperature, gas_r, gravity, edges, *, cached=True):
    p0=real(p0,0,1e7,'pressure')
    t=real(temperature,100,1000,'temperature')
    r=real(gas_r,100,5000,'gas constant')
    g=real(gravity,.1,30,'gravity')
    if type(edges) not in (list,tuple) or len(edges)<2: raise ValueError('edges')
    z=[real(x,0,100000,'height') for x in edges]
    if z[0]!=0 or any(b<=a for a,b in zip(z,z[1:])): raise ValueError('edge order')
    if z[-1]*(g/(r*t))>50: raise ValueError('scale height domain')
    if p0==0:
        return dict(status='NO_ATMOSPHERE',height_m=z,pressure_pa=[0.0]*len(z),density_kg_m3=[0.0]*len(z),layer_mass_kg_m2=[0.0]*(len(z)-1),remaining_mass_kg_m2=0.0,weight_residual_pa=0.0,temperature_k=None,scale_height_m=None)
    rt=r*t; k=g/rt
    p=[p0*exp(-x*(k if cached else g/(r*t))) for x in z]
    rho=[v/(rt if cached else r*t) for v in p]
    mass=[p[i]*(-expm1(-(b-a)*(k if cached else g/(r*t))))/g for i,(a,b) in enumerate(zip(z,z[1:]))]
    from math import fsum
    remaining=p[-1]/g
    return dict(status='IDEAL_STATIC_NOT_ACTIVATED',height_m=z,pressure_pa=p,density_kg_m3=rho,layer_mass_kg_m2=mass,remaining_mass_kg_m2=remaining,weight_residual_pa=g*fsum(mass+[remaining])-p0,temperature_k=t,scale_height_m=rt/g)

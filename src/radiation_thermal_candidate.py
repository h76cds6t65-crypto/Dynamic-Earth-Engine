"""Synthetic matched-support radiation/thermal adapter, not runtime authority."""
from dataclasses import dataclass
from math import fsum
from src.radiation_candidate import Column, Prepared
from src.solar_thermal_candidate import thermal_step, real, DAY

@dataclass(frozen=True)
class Support:
    world: str
    frame: str
    cell: str
    clock: str
    area_m2: int
    def __post_init__(self):
        if not all(type(x) is str and x for x in (self.world,self.frame,self.cell,self.clock)) or type(self.area_m2) is not int or not 1<=self.area_m2<=10**12:
            raise ValueError('support')

@dataclass(frozen=True)
class State:
    support: Support
    version: int
    tick_s: int
    temperature_k: float
    capacity: float
    def __post_init__(self):
        if type(self.support) is not Support or any(type(x) is not int or x<0 for x in (self.version,self.tick_s)):
            raise ValueError('state identity')
        real(self.temperature_k,220,340,'temperature');real(self.capacity,1e6,1e9,'capacity')

@dataclass(frozen=True)
class Forcing:
    support: Support
    version: int
    start_s: int
    end_s: int
    incident_w_m2: float
    def __post_init__(self):
        if type(self.support) is not Support or any(type(x) is not int or x<0 for x in (self.version,self.start_s,self.end_s)) or not 1<=self.end_s-self.start_s<=DAY:
            raise ValueError('forcing identity/window')
        real(self.incident_w_m2,0,2000,'incident')

def step(s, f, optics):
    if type(s) is not State or type(f) is not Forcing or (s.support,s.version,s.tick_s)!=(f.support,f.version,f.start_s) or type(optics) not in (Column,Prepared):
        raise ValueError('binding')
    dt=f.end_s-f.start_s
    incident=f.incident_w_m2*dt
    down,up,surface,escape,rad_res=optics.solve(incident)
    heat=thermal_step(s.temperature_k,surface/dt,s.capacity,dt)
    atmosphere=fsum((*down,*up))
    residual=fsum((heat['stored_change_j_m2'],heat['outgoing_j_m2'],atmosphere,escape,-incident))
    return State(s.support,s.version+1,f.end_s,heat['end_k'],s.capacity),dict(incident_j_m2=incident,down_j_m2=down,up_j_m2=up,surface_j_m2=surface,atmosphere_j_m2=atmosphere,escaped_j_m2=escape,radiation_residual_j_m2=rad_res,thermal=heat,open_residual_j_m2=residual,open_residual_j=residual*s.support.area_m2,reference='constant_capacity_temperature_difference',scope='SYNTHETIC_NOT_ACTIVATED')

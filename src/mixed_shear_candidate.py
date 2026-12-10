"""Offline cohesive excess-stress diagnostic; unsupported is not zero physics."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
from src.mixed_bed_candidate import rational
from src.mixed_morph_candidate import step

@dataclass(frozen=True)
class Material:
    rho: F=F(1000)
    drag: F=F(3,1000)
    critical: F=F(3,100)
    kd: F=F(1,50)
    min_depth: F=F(1,100)
    max_speed: F=F(3)
    def __post_init__(self):
        for k in self.__dataclass_fields__:
            object.__setattr__(self,k,rational(getattr(self,k)))
        if min(self.rho,self.min_depth,self.max_speed)<=0 or min(self.drag,self.critical,self.kd)<0:raise ValueError('material')

@dataclass(frozen=True)
class Stress:
    status: str
    tau: F|None
    erosion: F

def stress(state,material=Material()):
    if len(state)!=3 or type(material) is not Material:raise ValueError('state/material')
    h,x,y=map(rational,state)
    if h<0 or (not h and (x or y)):raise ValueError('state')
    if not h:return Stress('DRY',None,F(0))
    if h<material.min_depth:return Stress('UNSUPPORTED_SHALLOW',None,F(0))
    speed2=(x*x+y*y)/(h*h)
    if speed2>material.max_speed**2:return Stress('UNSUPPORTED_SPEED',None,F(0))
    tau=material.rho*material.drag*speed2
    return Stress('SUPPORTED',tau,material.kd*max(F(0),tau-material.critical))

def coupled(mesh,old,new,transfers,columns,dt,*,material=Material(),cached=True):
    if type(cached) is not bool or len(new)!=len(mesh.keys) or set(columns)!=set(mesh.keys):raise ValueError('shape')
    cache={}; decisions={}; prepared={}; evaluations=0
    for k,u in zip(mesh.keys,new):
        state=tuple(F(v) for v in u)
        if not cached or state not in cache:
            decision=stress(state,material);evaluations+=1
            if cached:cache[state]=decision
        else:decision=cache[state]
        decisions[k]=decision;prepared[k]=replace(columns[k],erosion=decision.erosion)
    return step(mesh,old,new,transfers,prepared,dt,cached=cached),decisions,evaluations

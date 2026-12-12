"""Prescribed spherical rigid rotation, not deformation or plate dynamics."""
from math import sin, cos, hypot, isfinite, pi
from src.deep_frame_reference import Stamp
from src.globe_land_candidate import RADIUS_M


def unit(v):
    if type(v) is not tuple or len(v)!=3 or any(type(x) not in (int,float) or not isfinite(x) or abs(x)>1 for x in v) or abs(hypot(*v)-1)>1e-12:
        raise ValueError('unit vector')
    return v


def cross(a,b):
    x,y,z=a;u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u


def prepare(axis,angle):
    return sin(angle),cos(angle),2*sin(angle/2)**2


def rotate(p,axis,coeff):
    s,c,h=coeff; d=sum(a*b for a,b in zip(axis,p)); k=cross(axis,p)
    return tuple(c*x+s*y+h*d*z for x,y,z in zip(p,k,axis))


def step(frame,enabled,axis,rate,start,end,points,*,shared=True):
    if frame!='synthetic-body-fixed' or enabled is not True:
        raise ValueError('plate applicability/frame')
    axis=unit(axis)
    if type(rate) not in (float,int) or not isfinite(rate) or abs(rate)>1:
        raise ValueError('rate rad/s')
    if type(start) is not Stamp or type(end) is not Stamp or end.difference(start)<=0:
        raise ValueError('interval')
    angle=rate*(end.difference(start)/1e9)
    if abs(angle)>2*pi or type(points) is not tuple or len(points)>4096:
        raise ValueError('angle/support')
    coeff=prepare(axis,angle) if shared else None
    rows=[]
    for p in points:
        q=rotate(unit(p),axis,coeff if shared else prepare(axis,angle))
        v=tuple(rate*RADIUS_M*x for x in cross(axis,q))
        rows.append((q,v))
    return dict(frame=frame,start_ns=start.ns,end_ns=end.ns,axis=axis,rate_rad_s=rate,rows=tuple(rows),scope='RIGID_NOT_ACTIVATED')

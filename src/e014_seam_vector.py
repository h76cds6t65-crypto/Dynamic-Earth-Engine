"""Same-point nominal spherical chart vector rotation; not transport between points."""
from math import hypot, isfinite
from src import cube_topology_candidate as cube


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def unit(a):
    h=hypot(*a)
    return tuple(x/h for x in a)


def basis(face, ray):
    if type(face) is not int or not 0<=face<6:
        raise ValueError('face')
    p=cube.ray_key(ray)
    w,u,_=cube.FRAMES[face]
    if cube.dot(w,p)!=max(map(abs,p)):
        raise ValueError('ray outside face closure')
    r=unit(p)
    e=unit(tuple(x-cube.dot(u,r)*y for x,y in zip(u,r)))
    return e,cross(r,e)


def matrix(source,target,ray):
    a,b=basis(source,ray),basis(target,ray)
    return tuple(tuple(cube.dot(t,s) for s in a) for t in b)


def apply(m,v):
    if len(v)!=2 or any(type(x) not in (int,float) or not isfinite(x) for x in v):
        raise ValueError('finite two-component vector required')
    return tuple(cube.dot(row,v) for row in m)


def convert(source,target,ray,v):
    return apply(matrix(source,target,ray),v)

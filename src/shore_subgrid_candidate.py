"""Exact four-triangle storage geometry; one water level, no independent flow."""
from src.shore_geometry import rational


def triangle(area, depths):
    a,b,c=sorted(depths)
    if c<=0: return area*0,area*0
    if a>=0: return area,area*(a+b+c)/3
    if b<=0:
        wet=area*c*c/((c-a)*(c-b))
        return wet,wet*c/3
    dry=area*a*a/((b-a)*(c-a))
    return area-dry,area*(a+b+c)/3-dry*a/3


def square(level, corners, center, side=1):
    eta=rational(level); s=rational(side); z=tuple(map(rational,corners)); zc=rational(center)
    if len(z)!=4 or s<=0: raise ValueError('square geometry')
    area=s*s/4
    rows=tuple(triangle(area,(eta-z[i],eta-z[(i+1)%4],eta-zc)) for i in range(4))
    return rows, sum(a for a,v in rows), sum(v for a,v in rows)

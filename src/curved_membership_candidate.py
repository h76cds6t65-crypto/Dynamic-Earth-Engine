"""M206 closed spherical support lookup, no area/ownership/authority inference."""
from math import atan2, degrees, hypot, floor
from src.plate_rotation_candidate import unit, prepare, rotate
from src.rotated_support_candidate import image

# 1e-6 millidegree angular band (~1.1e-4 m on nominal Earth).
EPS = 1e-6


def lookup(args, points, *, indexed=False):
    """Only accept source arguments to M191, not an unvalidated external view.

    Closed fragments may share boundary points. Polar tolerance deliberately
    returns all incident fragments, not a unique owner. No area from counts.
    """
    if type(indexed) is not bool or type(points) is not tuple or len(points)>16384:
        raise ValueError('query budget/mode')
    view = image(*args, shared=True)
    axis = view['axis']
    angle = -view['rate_rad_s']*((view['end_ns']-view['start_ns'])/1e9)
    coeff = prepare(axis,angle)
    parts = tuple((i,cell,box) for i,(cell,box,_) in enumerate(view['fragments']))
    buckets = {}
    if indexed:
        for row in parts:
            buckets.setdefault(row[1]//180,[]).append(row)
    result=[]
    for p in points:
        x,y,z=rotate(unit(p),axis,coeff)
        lat=1000*degrees(atan2(z,hypot(x,y)))
        lon=1000*degrees(atan2(y,x))
        polar=90_000-abs(lat)<=EPS
        if indexed:
            lo=max(0,floor((lat+90000-EPS)/2000))
            hi=min(89,floor((lat+90000+EPS)/2000))
            rows=(r for k in range(lo,hi+1) for r in buckets.get(k,()))
        else:
            rows=parts
        hits=[]
        for i,cell,(s,n,w,e) in rows:
            if not s-EPS<=lat<=n+EPS:
                continue
            if polar:
                hits.append((i,cell,'polar_band'))
                continue
            d=(lon-w)%360000
            if not (d<=e-w+EPS or d>=360000-EPS):
                continue
            edge=min(abs(lat-s),abs(lat-n),abs(d),abs(d-(e-w)),360000-d)<=EPS
            hits.append((i,cell,'edge_band' if edge else 'interior'))
        result.append(tuple(hits))
    return tuple(result)

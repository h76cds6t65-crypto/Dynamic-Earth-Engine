"""Diagnostic lat/lon rectangle overlap on the GEO09 nominal sphere."""
from math import radians, sin, cos, fsum, floor
from fractions import Fraction
from src.globe_hierarchy_candidate import NR, NC
from src.globe_land_candidate import RADIUS_M
from src.subsurface_view_candidate import need, integer

D=2000

def area(s,n,w):
    return RADIUS_M**2*radians(w/1000)*2*cos(radians((s+n)/2000))*sin(radians((n-s)/2000))

def project(binding,rect,stocks,*,indexed=True):
    need(type(binding) is dict and set(binding)=={'world','frame','datum','version','tick_ns'},'binding')
    need(type(binding['world']) is str and bool(binding['world']) and binding['frame']=='synthetic-body-fixed' and binding['datum']=='nominal-sphere-6371000m','frame/datum')
    need(all(integer(binding[k]) and binding[k]>=0 for k in ('version','tick_ns')),'version/time')
    need(type(rect) in (list,tuple) and len(rect)==4 and all(integer(v) for v in rect),'rectangle')
    s,n,w,width=rect
    need(-90000<=s<n<=90000 and -180000<=w<180000 and 0<width<=360000,'bounds')
    need(type(stocks) is dict and all(integer(k) and 0<=k<NR*NC and integer(v) and 0<=v<=10**18 for k,v in stocks.items()),'stocks')
    e=w+width; spans=[(w,min(e,180000))]+([(-180000,e-360000)] if e>180000 else [])
    if indexed:
        # Last intersecting cell is floor((north-1+90000)/D).
        rs=range((s+90000)//D,(n-1+90000)//D+1)
        cs=sorted({c for a,b in spans for c in range((a+180000)//D,(b-1+180000)//D+1)})
        pairs=((r,c) for r in rs for c in cs)
    else:pairs=((r,c) for r in range(NR) for c in range(NC))
    rows=[]
    for r,c in pairs:
        y=-90000+r*D;x=-180000+c*D
        lo,hi=max(s,y),min(n,y+D)
        if lo>=hi:continue
        dx=sum(max(0,min(b,x+D)-max(a,x)) for a,b in spans)
        if not dx:continue
        ident=r*NC+c; overlap=area(lo,hi,dx); full=area(y,y+D,D);v=stocks.get(ident)
        ratio=min(Fraction(1),Fraction(overlap)/Fraction(full))
        q=None if v is None else floor(v*ratio)
        rows.append(dict(cell=ident,area_m2=overlap,cell_area_m2=full,source_ng=v,allocated_ng=q,remainder_ng=None if v is None else v-q))
    known=[r for r in rows if r['source_ng'] is not None];unknown=[r for r in rows if r['source_ng'] is None]
    return dict(binding=dict(binding),rectangle_mdeg=list(rect),rows=rows,query_area_m2=area(s,n,width),known_area_m2=fsum(r['area_m2'] for r in known),unknown_area_m2=fsum(r['area_m2'] for r in unknown),known_subtotal_ng=sum(r['allocated_ng'] for r in known) if known else None,total_ng=None if unknown else sum(r['allocated_ng'] for r in known),scope='UNIFORM_SYNTHETIC_SURFACE_READ_ONLY')

"""Exact manufactured ramp equilibrium; not a production ocean or wet/dry solver."""
from fractions import Fraction as F
from src.natural import need

def rational(x):
    need(type(x) in (int,F),'exact rational required')
    return F(x)

def ramp(level, *, length=4, width=1, slope=1, cells=4):
    """Return per-cell wet area (m²), water volume (m³), no dynamics."""
    h,L,W,S=map(rational,(level,length,width,slope))
    need(L>0 and W>0 and S>0 and type(cells) is int and 1<=cells<=4096,'ramp geometry')
    dx=L/cells;rows=[]
    for i in range(cells):
        a,b=i*dx,(i+1)*dx
        end=max(a,min(b,h/S));wet=end-a
        volume=W*(h*wet-S*(end**2-a**2)/2)
        need(volume>=0,'negative water volume')
        rows.append((W*wet,volume))
    return tuple(rows)

def analytical(level, *, length=4,width=1,slope=1):
    h,L,W,S=map(rational,(level,length,width,slope))
    need(L>0 and W>0 and S>0,'ramp geometry')
    if h<=0:return F(0),F(0)
    if h>=S*L:return W*L,W*L*(h-S*L/2)
    return W*h/S,W*h*h/(2*S)

def tide(levels,**geom):
    prev=F(0);ins=outs=F(0);rows=[]
    for h in levels:
        cells=ramp(h,**geom);area=sum(x[0] for x in cells);volume=sum(x[1] for x in cells)
        delta=volume-prev;ins+=max(delta,0);outs+=max(-delta,0)
        need(volume==ins-outs,'ramp ledger')
        rows.append(dict(level=F(h),wet_area=area,volume=volume,sea_in=ins,sea_out=outs,residual=volume-ins+outs));prev=volume
    return rows

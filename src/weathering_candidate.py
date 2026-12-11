"""Isolated mechanical weathering and diagnostic soil element inventory; no kinetics."""
from fractions import Fraction as F
from types import MappingProxyType
from src.natural import need, bounded
from src.catchment_exchange import exchange

# Synthetic packets in ng; no claim of actual mineral or nutrient composition.
MATERIALS=MappingProxyType({'mineral':(28,32,0,0,0),'carbon':(0,0,1,0,0),
                            'nitrogen':(0,0,0,1,0),'phosphorus':(0,0,0,0,1)})
ELEMENTS=('Si','O','C','N','P')
ROLES=('rock','soil','mobile','deposit','crop','export','amendment')
GEOMETRY=('rock','soil','deposit')
ROUTES={'fragment':('rock','soil'), 'erode':('soil','mobile'),
        'settle':('mobile','deposit'),'uptake':('soil','crop'),
        'harvest':('crop','export'),'return':('crop','soil'),
        'amend':('amendment','soil')}

def inventory(stocks):
    return {e:sum(stocks[r,m]*v[i] for r in ROLES for m,v in MATERIALS.items())
            for i,e in enumerate(ELEMENTS)}

def thickness(stocks,geometry):
    out={}
    for r in GEOMETRY:
        area,density,porosity=geometry[r]
        # ng -> kg, mm2 -> m2, m -> nm; porosity is integer ppm.
        mass=sum(stocks[r,m]*sum(v) for m,v in MATERIALS.items())
        h=F(mass*10**9,area*density*(10**6-porosity))
        out[r]=[h.numerator,h.denominator]
    return out

def step(stocks,geometry,events,start,end,*,indexed=True):
    need(type(stocks) is dict and set(stocks)=={(r,m) for r in ROLES for m in MATERIALS},'stock registry')
    for n in stocks.values():bounded(n)
    need(type(geometry) is dict and set(geometry)==set(GEOMETRY),'geometry registry')
    for row in geometry.values():
        need(type(row) in (list,tuple) and len(row)==3 and all(type(x) is int for x in row),'geometry schema')
        a,d,p=row;need(a>0 and d>0 and 0<=p<10**6,'geometry domain')
    need(type(indexed) is bool and type(events) in (tuple,list),'events schema')
    seen=set();by={m:[] for m in MATERIALS};receipts=[]
    for row in events:
        need(type(row) in (list,tuple) and len(row)==4,'event row')
        k,kind,m,n=row
        need(type(k) is str and bool(k) and k not in seen,'event id');seen.add(k)
        need(type(kind) is str and kind in ROUTES and type(m) is str and m in MATERIALS,'route/material')
        need(kind!='fragment' or m=='mineral','only mineral fragments')
        need(kind not in ('uptake','harvest','return','amend') or m!='mineral','only diagnostic nutrient carriers')
        bounded(n);a,b=ROUTES[kind];by[m].append((k,a,b,n))
        receipts.append([k,kind,m,n,a,b])
    after={}
    for m in MATERIALS:
        rec=exchange({r:stocks[r,m] for r in ROLES},by[m],start,end,indexed=indexed)
        after.update({(r,m):v for r,v in rec['after_ng'].items()}) # M107 scalar arithmetic; unit here is packet count, not ng
    a,b=inventory(stocks),inventory(after);need(a==b,'element conservation')
    return dict(start_ns=start,end_ns=end,events=sorted(receipts),
                before_packets=[[r,m,n] for (r,m),n in sorted(stocks.items())],
                after_packets=[[r,m,n] for (r,m),n in sorted(after.items())],
                element_before_ng=a,element_after_ng=b,element_residual_ng={e:b[e]-a[e] for e in ELEMENTS},
                dry_mass_residual_ng=sum(b.values())-sum(a.values()),
                thickness_before_nm=thickness(stocks,geometry),thickness_after_nm=thickness(after,geometry))

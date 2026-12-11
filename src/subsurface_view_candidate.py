"""Read-only local-grid aggregation; missing support never means zero stock."""
from copy import deepcopy
from fractions import Fraction
from src.m0 import digest

FIELDS={'soil_dry_ng':'ng','rock_dry_ng':'ng','aquifer_water_ng':'ng'}
SURFACE=('water_ng','bed_solid_ng','suspended_ng')

def need(ok,message):
    if not ok: raise ValueError(message)

def integer(x):return type(x) is int

def natural_int(x):
    need(type(x) is str and x.isascii() and x.isdecimal() and str(int(x))==x,'stock encoding')
    return int(x)

def binding(frame):
    m=frame['map'];c=frame['civil']
    keys=('identity','grid','source_hash','version','tick_ns')
    need(all(m[k]==c[k] for k in keys if k!='grid') and all(m['grid'][k]==c['grid'][k] for k in ('rows','cols','side_mm')),'mixed frame')
    need(all(m['grid'].get(k)==v for k,v in c['grid'].items()),'civil grid mismatch')
    need(m['frame']=='local-static' and m['synthetic'] is True,'unsupported datum')
    return {k:deepcopy(m[k]) for k in keys}|{'datum':'local-static-mm'}

def aggregate(frame,expected,factor,evidence=None,evidence_digest=None,*,indexed=True):
    need(digest(frame)==expected,'untrusted frame')
    b=binding(frame);g=b['grid'];r,c,a,s=(g[k] for k in ('rows','cols','area_mm2','side_mm'))
    need(all(integer(x) and x>0 for x in (r,c,a,s)) and a==s*s,'grid geometry')
    need(integer(factor) and 1<=factor<=max(r,c) and type(indexed) is bool,'factor')
    cells=frame['cells'];coords={f'r{i}c{j}':(i,j) for i in range(r) for j in range(c)}
    need(set(cells)==set(coords),'cell coverage')
    for k,row in cells.items():
        n,q=row['natural'],row['registry'];need(n['id']==k and q['area_mm2']==a and type(n['ocean']) is bool and n['ocean']==q['ocean'] and integer(n['elevation_mm']),'native support')
        for f in SURFACE:natural_int(n[f])
    bands={f:None for f in FIELDS};values={f:{} for f in FIELDS}
    if evidence is None:need(evidence_digest is None,'digest without evidence')
    else:
        need(digest(evidence)==evidence_digest,'untrusted subsurface evidence')
        need(b['identity'].get('schema')==0 and b['identity'].get('profile')=='fixture','synthetic evidence must not attach to historical authority')
        need(set(evidence)=={'binding','kind','layers'} and evidence['binding']==b and evidence['kind']=='synthetic_explicit_stock_fixture','unsupported or stale evidence')
        need(set(evidence['layers'])<=set(FIELDS),'unknown layer')
        for f,l in evidence['layers'].items():
            need(set(l)=={'unit','band_mm','rows'} and l['unit']==FIELDS[f],'layer unit/schema')
            band=l['band_mm'];need(type(band) is list and len(band)==2 and all(integer(z) for z in band) and band[0]<band[1],'vertical band')
            need(all(band[1]<=q['natural']['elevation_mm'] for q in cells.values()),'band crosses surface')
            bands[f]=band.copy();need(type(l['rows']) is list,'rows')
            for pair in l['rows']:
                need(type(pair) is list and len(pair)==2,'stock row');k,v=pair
                need(type(k) is str and k in coords and k not in values[f] and integer(v) and v>=0,'duplicate or invalid stock')
                values[f][k]=v
    groups={(i,j):[] for i in range(0,r,factor) for j in range(0,c,factor)}
    if indexed:
        for k,(i,j) in coords.items():groups[i//factor*factor,j//factor*factor].append(k)
    else:
        for i,j in groups:groups[i,j]=[k for k,(y,x) in coords.items() if i<=y<i+factor and j<=x<j+factor]
    blocks=[]
    for (i,j),ks in groups.items():
        ns=[cells[k]['natural'] for k in ks];area=a*len(ks)
        surface={f:sum(int(n[f]) for n in ns) for f in SURFACE}
        h=Fraction(sum(n['elevation_mm']*a for n in ns),area)
        surface.update(elevation_mm=[h.numerator,h.denominator],ocean_area_mm2=a*sum(n['ocean'] for n in ns))
        layers={}
        for f,v in values.items():
            known=[v[k] for k in ks if k in v];n=len(known);subtotal=sum(known) if n else None
            layers[f]=dict(unit=FIELDS[f],band_mm=bands[f],known_area_mm2=n*a,unknown_area_mm2=area-n*a,known_subtotal=subtotal,total=subtotal if n==len(ks) else None)
        blocks.append(dict(origin_rc=[i,j],shape_rc=[min(factor,r-i),min(factor,c-j)],cells=ks,area_mm2=area,surface=surface,subsurface=layers))
    return dict(binding=b,frame_sha256=expected,evidence_sha256=evidence_digest,factor=factor,blocks=blocks,scope='read-only local aggregate; no inferred geology or physics')

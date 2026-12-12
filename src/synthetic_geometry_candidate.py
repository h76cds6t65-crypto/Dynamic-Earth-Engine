"""M172: external declared local geometry, read-only whole-stock observation."""
from dataclasses import dataclass
import json
from src.m0 import canonical,digest
from src.natural import need
from src.aquifer_river_interface import Contact
from src.local_domain_candidate import packet
from src.physical_durable_candidate import clock
from src.committed_map_candidate import Captured,prepare,NODES

NM_PER_MM=10**6
SCOPE='DECLARED_NEW_SYNTHETIC_CARTESIAN_NM_NOT_TERRAIN'
POINTS=('land/A','land/B','river/inlet','river/mouth')
@dataclass(frozen=True)
class Declaration:
    payload:str
    pin:str

def ints(x,n):
    need(type(x) is list and len(x)==n and all(type(v) is int and abs(v)<=10**15 for v in x),'integer coordinates')
    return x

def geometry(g,area,depth,datum):
    need(type(g) is dict and set(g)=={'rect','surface_z','points'},'geometry schema')
    x,y,w,h=ints(g['rect'],4);z=g['surface_z'];ints([z],1)
    need(type(area) is int and 1<=area<=10**6 and w>0 and h>0 and w*h==area*NM_PER_MM**2,'footprint area')
    need(type(depth) is int and 1<=depth<=10**9,'soil depth')
    ints(datum,2)
    need(type(g['points']) is dict and set(g['points'])==set(POINTS),'point owners')
    p={k:ints(g['points'][k],3) for k in POINTS}
    for k,d in zip(POINTS[:2],datum):
        a,b,c=p[k];need(x<=a<x+w and y<=b<y+h and c==d*NM_PER_MM,'aquifer datum/support')
    a,b,c=p['river/inlet'];need(a==x+w and y<=b<y+h,'declared inlet boundary')
    need(len({tuple(v) for v in p.values()})==4,'distinct anchors')
    need(p['river/mouth'][0]>a,'declared river orientation')
    def sq(a,b):return sum((i-j)**2 for i,j in zip(p[a],p[b]))
    return dict(rect=[x,y,w,h],area_mm2=area,surface_z_nm=z,soil_bottom_z_nm=z-depth,depth_nm=depth,points=p,
                distance_squared_nm2={k:sq(k,'river/inlet') for k in ('land/A','land/B','river/mouth')},contact_area_mm2=None,frame='local_right_handed_cartesian_nm',vertical_datum='declared_local_not_geodetic',scope=SCOPE)

def declare(c,s,g):
    need(type(c) is Contact and clock(s)==(0,0),'new genesis only')
    d=c.runoff.land.domain;need(d.world.startswith('m172-') and d.frame=='cart-nm','new geometry namespace')
    need(s['contact']==c.identity and s['state']['binding']==c.runoff.identity,'genesis contact')
    l=s['state']['land'];packet(c.runoff.land,l);cfg=l['column']['config'];
    p=dict(identity=digest(['physical-durable-v1',c.identity,canonical(s)]),domain=d.identity,genesis_pin=digest(s),geometry=geometry(g,d.area_mm2,cfg[1],cfg[6]),scope=SCOPE)
    return Declaration(canonical(p),digest(p))

def verified(d,c,identity,head,expected_declaration):
    need(type(d) is Declaration and d.pin==expected_declaration,'declaration pin')
    p=json.loads(d.payload);need(digest(p)==d.pin and p['scope']==SCOPE,'declaration integrity')
    q=prepare(c,identity,head)
    need(p['identity']==q['identity'] and p['domain']==q['domain'] and p['genesis_pin']==q['snapshots'][0]['pin'] and p['geometry']['area_mm2']==q['area_mm2'] and q['geometry'] is None,'geometry/capture support')
    return p,q

def viewport(p,q,seq,rect):
    need(type(seq) is int and seq>=0,'sequence');x,y,w,h=ints(rect,4);need(w>0 and h>0,'viewport extent')
    s=next((s for s in q['snapshots'] if s['seq']==seq),None)
    if s is None:return None
    g=p['geometry'];a,b,u,v=g['rect'];overlap=max(x,a)<min(x+w,a+u) and max(y,b)<min(y+h,b+v)
    rows=[];unknown=[]
    for r in s['rows']:
        k=r['id'];shape=None;visible=False
        if k in ('land/surface','land/soil'):
            shape=dict(kind='footprint',rect=g['rect'],z_nm=g['surface_z_nm'] if k=='land/surface' else None,vertical_nm=[g['soil_bottom_z_nm'],g['surface_z_nm']] if k=='land/soil' else None);visible=overlap
        elif k in g['points']:
            point=g['points'][k];shape=dict(kind='anchor_only',point_nm=point);visible=x<=point[0]<x+w and y<=point[1]<y+h
        if shape is None:unknown.append(dict(r,geometry=None))
        elif visible:rows.append(dict(r,geometry=shape))
    return dict(seq=seq,version=s['version'],tick=s['tick'],state_pin=s['pin'],terminal=s['terminal'],domain=q['domain'],rect=rect,rows=rows,unknown=unknown,topology=q['edges'],whole_stock=True,scope=SCOPE)

def views(d,c,identity,head,expected_declaration,requests,*,batched=True):
    need(type(requests) is tuple and len(requests)>0,'requests')
    if batched:
        p,q=verified(d,c,identity,head,expected_declaration)
        return [viewport(p,q,*r) for r in requests]
    return [viewport(*verified(d,c,identity,head,expected_declaration),*r) for r in requests]

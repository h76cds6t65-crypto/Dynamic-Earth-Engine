"""GEO10 display-only nominal sphere/ENU adapter and coherent diagnostic catalog."""
from copy import deepcopy
from fractions import Fraction
import math,json,re
from threading import Lock
from src import globe_land_candidate as g, globe_hierarchy_candidate as h
from src.m0 import canonical,digest
from src.micro_world_map import require
from src.political_geography_candidate import validate as validate_local

REV='m0r79-global-local-v1'
SOURCE_SHA='b4905990479daaa9ba10f69b101ebb6ccb9580ab470a7ca836a49acac7727d93'
STATIC=dict(source_sha256=SOURCE_SHA,radius_m=6371000,child_deg=2,parent_deg=10,datum='nominal_sphere_no_real_elevation')
def name(x):return type(x) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',x) is not None
def finite(x):return type(x) in (float,int) and math.isfinite(x)
def dot(a,b):return math.fsum(x*y for x,y in zip(a,b))
def longitude(x):return (x+180)%360-180

def frame(patch,lat,lon):
    require(name(patch) and finite(lat) and finite(lon) and -90<lat<90,'frame anchor')
    return dict(patch=patch,lat_deg=float(lat),lon_deg=longitude(float(lon)),model='synthetic_enu_tangent_mm_centered',datum='arbitrary_local_zero_on_nominal_sphere')

def basis(f):
    require(type(f) is dict and f==frame(f['patch'],f['lat_deg'],f['lon_deg']),'frame schema')
    p,l=map(math.radians,(f['lat_deg'],f['lon_deg']));s,c=math.sin(p),math.cos(p);u,v=math.sin(l),math.cos(l)
    return ((-u,v,0.),(-s*v,-s*u,c),(c*v,c*u,s))

def forward(f,enu):
    require(len(enu)==3 and all(finite(x) for x in enu) and max(map(abs,enu))<=1000,'bounded ENU metres')
    a=basis(f);return tuple(math.fsum([g.RADIUS_M*a[2][j],*(enu[k]*a[k][j] for k in range(3))]) for j in range(3))

def inverse(f,xyz):
    require(len(xyz)==3 and all(finite(x) for x in xyz),'ECEF coordinate')
    a=basis(f);d=tuple(x-g.RADIUS_M*u for x,u in zip(xyz,a[2]));return tuple(dot(row,d) for row in a)

def locate(xyz):
    x,y,z=xyz;require(all(finite(v) for v in xyz) and math.hypot(x,y,z)>0,'ECEF point')
    lat=math.degrees(math.atan2(z,math.hypot(x,y)));lon=longitude(math.degrees(math.atan2(y,x)))
    c,p=h.point(lat,lon);return dict(lat_deg=lat,lon_deg=lon,child=c,parent=p)

def static_data(raw):
    a=g.decode(raw,SOURCE_SHA);area,fr=g.aggregate(a,2);fine,coarse=h.hierarchy(area,fr)
    return fine.reshape(-1,3),coarse.reshape(-1,3)

def local_m(v,m):
    x,y,z=(float(Fraction(int(a),int(b))/1000) for a,b in v)
    return (x-m['cols']*m['side_mm']/2000,y+m['rows']*m['side_mm']/2000,z)

def project(f,bundle):
    bh=validate_local(bundle);m=bundle['terrain']['layers']['mesh']['content'];c=bundle['civil']['content'];p=bundle['political']['content'];require(m['synthetic'] is True and m['unit']=='mm','synthetic local mesh')
    require(m['rows']==c['grid']['rows'] and m['cols']==c['grid']['cols'] and m['side_mm']==c['grid']['side_mm'],'grid mismatch')
    rows,cols=m['rows'],m['cols'];require(len(m['vertices'])==(rows+1)*(cols+1)+rows*cols,'vertex count')
    def mapped(v):
        enu=local_m(v,m);xyz=forward(f,enu);return dict(enu_m=list(enu),ecef_m=list(xyz),**locate(xyz))
    vertices=[mapped(v) for v in m['vertices']];cells={}
    for r in range(rows):
        for col in range(cols):
            k=f'r{r}c{col}';idx=(rows+1)*(cols+1)+r*cols+col;v=vertices[idx];q=c['cells'][k];require(q['mesh_face_ids']==list(range(4*(r*cols+col),4*(r*cols+col)+4)) and all(m['owners'][i]==k for i in q['mesh_face_ids']),'owner face mapping')
            cells[k]=dict(id=f"{f['patch']}:{k}",center_vertex=idx,child=v['child'],parent=v['parent'],face_ids=deepcopy(q['mesh_face_ids']),registered_owner=q['registered_owner'],political_labels=deepcopy(p['cells'][k]['labels']))
    return dict(frame=deepcopy(f),frame_hash=digest(f),identity=deepcopy(c['identity']),binding=deepcopy(bundle['binding']),local_bundle_hash=bh,vertices=vertices,cells=cells,villages={k:dict(id=f"{f['patch']}:village:{k}",cell=f"{f['patch']}:{v['cell']}",anchor=mapped(v['anchor_mm'])) for k,v in c['villages'].items()},road_links=[dict(cells=[f"{f['patch']}:{k}" for k in q['cells']],available=q['available'],points=[mapped(v) for v in q['polyline_mm']]) for q in c['road_links']],scope='synthetic placement; point samples only; not real terrain or footprint mapping')

def assemble(raw,entries,tick):
    require(type(tick) is str and tick.isascii() and tick.isdigit() and str(int(tick))==tick,'catalog clock');fine,coarse=static_data(raw);patches={};identities=set();chosen=set();child_ids=set()
    for f,b in entries:
        q=project(f,b);k=f['patch'];i=digest(q['identity']);require(k not in patches and i not in identities,'duplicate patch or world identity');require(q['binding']['tick_ns']==tick,'mixed world time');identities.add(i)
        patches[k]=dict(local=deepcopy(b),projection=q)
        for v in q['vertices']:chosen.add(v['parent']);child_ids.add(v['child'])
    require(bool(patches),'empty catalog')
    return dict(format=REV,static=deepcopy(STATIC),tick_ns=tick,patches=patches,selected_parents=sorted(chosen),sampled_child_area_m2={str(k):fine[k].tolist() for k in sorted(child_ids)},selected_parent_area_m2={str(k):coarse[k].tolist() for k in sorted(chosen)},scope='read-only synthetic diagnostic, no merged physical authority or global time scheduler')

def validate(raw,catalog):
    require(type(catalog) is dict and catalog.get('format')==REV and catalog.get('static')==STATIC,'catalog source/schema');p=catalog['patches'];require(all(k==v['projection']['frame']['patch'] for k,v in p.items()),'patch keys')
    expected=assemble(raw,[(v['projection']['frame'],v['local']) for v in p.values()],catalog['tick_ns']);require(digest(expected)==digest(catalog),'catalog mapping/content mismatch');return digest(catalog)

class Publisher:
    def __init__(self,raw):
        g.decode(raw,SOURCE_SHA);self.source=bytes(raw);self.lock=Lock();self.raw=None;self.hash=None
    def publish(self,catalog,expected):
        data=canonical(catalog);new=json.loads(data);nh=validate(self.source,new)
        with self.lock:
            require(expected==self.hash,'parent conflict')
            if self.raw is not None:
                old=json.loads(self.raw);require(set(old['patches'])==set(new['patches']) and int(new['tick_ns'])>=int(old['tick_ns']),'catalog order/membership')
                for k,v in old['patches'].items():
                    a,b=v['projection'],new['patches'][k]['projection'];require(a['frame']==b['frame'] and a['identity']==b['identity'],'placement or world changed');x,y=a['binding'],b['binding'];require(y['generation']==x['generation'] and y['version']>=x['version'],'snapshot order');require(y['version']!=x['version'] or digest(a)==digest(b),'same version conflict')
            self.raw=data;self.hash=nh;return nh
    def read(self):
        with self.lock:require(self.raw is not None,'not ready');return self.hash,json.loads(self.raw)
    def view(self,patch=None):
        hsh,c=self.read();require(patch is None or patch in c['patches'],'unknown patch')
        return dict(catalog_hash=hsh,tick_ns=c['tick_ns'],selected_parents=c['selected_parents'] if patch is not None else [],patch=None if patch is None else c['patches'][patch]['projection'])

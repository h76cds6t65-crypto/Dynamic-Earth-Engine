"""GEO04 display-only rational clipping; not hydraulic state or river network."""
from fractions import Fraction as F
from collections import defaultdict
from src.terrain_diagnostic import pair, require
from src.terrain_mesh_candidate import snapshot
from src.shore_subgrid_candidate import triangle
from src.micro_world_map import project
from src.m0 import digest
from src.shore_geometry import rational


def area(a,b,c):
    return ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2


def clip(tri, level):
    """Strict positive depth wet area; zero-depth boundary vertices retained."""
    h=rational(level); A=area(*tri)
    require(A>0,'triangle winding')
    if max(h-p[2] for p in tri)<=0:return (),F(0),F(0)
    poly=[]
    for a,b in zip(tri,tri[1:]+tri[:1]):
        da,db=h-a[2],h-b[2]
        if da>=0:poly.append(a)
        if (da<0<db) or (db<0<da):
            t=da/(da-db);poly.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),h))
    ar=vol=F(0)
    for i in range(1,len(poly)-1):
        t=(poly[0],poly[i],poly[i+1]); s=area(*t);require(s>=0,'clipped winding');ar+=s;vol+=s*sum(h-p[2] for p in t)/3
    require((ar,vol)==triangle(A,tuple(h-p[2] for p in tri)),'G1 cross-check')
    return tuple((x,y,h) for x,y,z in poly),ar,vol


def storage(tris,h):
    return sum((triangle(area(*t),tuple(h-p[2] for p in t))[1] for t in tris),F(0))


def fit(tris,target):
    target=rational(target);require(target>=0 and bool(tris),'target')
    lo=min(p[2] for t in tris for p in t); hi=max(p[2] for t in tris for p in t)+target/sum(area(*t) for t in tris)
    if target==0:return lo
    for _ in range(64):
        mid=(lo+hi)/2;v=storage(tris,mid)
        if v==target:return mid
        if v<target:lo=mid
        else:hi=mid
        if target-storage(tris,lo)<=target/F(10**9):return lo
    require(target-storage(tris,lo)<=target/F(10**9),'fit tolerance')
    return lo


def groups(m):
    vs=[tuple(F(*map(int,p)) for p in v) for v in m['vertices']];out=defaultdict(list)
    for f,k in zip(m['faces'],m['owners']):out[k].append(tuple(vs[i] for i in f))
    return out


def render_cell(tris,h,target=None):
    p=[];a=v=F(0)
    for t in tris:
        poly,ar,vol=clip(t,h);a+=ar;v+=vol
        if ar:p.append([[pair(x) for x in q] for q in poly])
    return {'level_mm':pair(h),'wet_area_mm2':pair(a),'volume_mm3':pair(v),'target_mm3':None if target is None else pair(target),'residual_mm3':None if target is None else pair(v-target),'polygons':p}


def from_snapshot(state,identity,expected_hash):
    info=project(state,identity,expected_hash); m=snapshot(state,identity,expected_hash);g=groups(m);rho=state['natural']['config']['water_density_kg_m3'];stocks={};sea={}
    for q in info['cells']:
        k=q['id'];target=F(int(q['water_ng']),1000*rho);ts=g[k];h=fit(ts,target); stocks[k]=render_cell(ts,h,target)
        if q['ocean']:sea[k]=render_cell(ts,F(info['sea_level_mm']),target)
    require(digest(state)==expected_hash,'source mutation')
    return {'format':'geo04-water-v1','source_hash':expected_hash,'geometry_hash':digest(m),'version':info['version'],'tick_ns':info['tick_ns'],'stock_fit':stocks,'ocean_level':sea,'display_only':True,'synthetic':True,'scope':'cell-local horizontal diagnostic surfaces; no flow, network, or cross-level stitching; ocean view is independent of stock fit'}


def obj(cells):
    """Deduplicate exact positions; equal-level coincident edges share vertices."""
    verts={};faces=[]
    for k,r in cells.items():
        faces.append('g '+k)
        for p in r['polygons']:
            ids=[]
            for q in p:
                key=tuple(F(*map(int,x)) for x in q)
                if key not in verts:verts[key]=len(verts)+1
                ids.append(verts[key])
            for i in range(1,len(ids)-1):faces.append(f'f {ids[0]} {ids[i]} {ids[i+1]}')
    return '\n'.join(['# diagnostic water only; metres; no walls']+['v '+' '.join(f'{float(x/1000):.12f}' for x in q) for q in verts]+faces)+'\n'

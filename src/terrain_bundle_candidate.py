"""GEO06 bounded snapshot display cache and in-memory atomic publication.
No physical writer, scheduler, access control or runtime activation.
"""
from copy import deepcopy
from fractions import Fraction as F
from math import sqrt,fsum
from threading import Lock
import json
from src.m0 import digest,canonical
from src.micro_world_map import project,require
from src.terrain_update_candidate import SnapshotDisplay
from src.terrain_lod_candidate import xyz
from src.terrain_block_lod_candidate import select,emit
from src.terrain_material_candidate import PALETTE
from src.terrain_diagnostic import pair
from src.terrain_water_candidate import groups,fit,render_cell
from src.terrain_body_candidate import reconstruct,components
from src.spatial import geometry,ocean_mask

REV='m0r74-bundle-v1'
LAYERS=('mesh','normals','material','water','bodies','lod')

def unit(a):
    b=tuple(map(float,a)); length=sqrt(fsum(x*x for x in b)); return tuple(x/length for x in b)

class NormalCache:
    def __init__(self):self.cross={};self.vertex={}
    def build(self,m):
        v=list(map(xyz,m['vertices'])); new={}; affected=set(); incident=[[] for _ in v]; count=0
        for i,f in enumerate(m['faces']):
            p,q,r=(v[j] for j in f);key=(p,q,r)
            if i in self.cross and self.cross[i][0]==key:cross=self.cross[i][1]
            else:
                a=tuple(y-x for x,y in zip(p,q));b=tuple(y-x for x,y in zip(p,r));cross=tuple(a[(j+1)%3]*b[(j+2)%3]-a[(j+2)%3]*b[(j+1)%3] for j in range(3));require(cross[2]>0,'normal winding');affected.update(f);count+=1
            new[i]=(key,cross)
            for j in f:incident[j].append(cross)
        require(not self.cross or len(self.cross)==len(new),'fixed topology')
        nv={}
        for i,cs in enumerate(incident):
            nv[i]=self.vertex[i] if i in self.vertex and i not in affected else unit(tuple(sum(c[k] for c in cs) for k in range(3)))
        self.cross=new;self.vertex=nv
        return [list(nv[i]) for i in range(len(v))],dict(normal_faces_rebuilt=count,normal_vertices_rebuilt=len(affected))

class RecordCache:
    def __init__(self):self.data={}
    def build(self,items,fn):
        new={};hits=0
        for k,key in items.items():
            if k in self.data and self.data[k][0]==key:result=self.data[k][1];hits+=1
            else:result=fn(k)
            new[k]=(key,result)
        self.data=new
        return {k:deepcopy(v[1]) for k,v in new.items()},len(new)-hits

def binding(s,h,m):return dict(source_hash=h,version=s['version'],tick_ns=str(s['tick']),generation=s['generation'],geometry_hash=digest(m))

def wrap(meta,content):return dict(binding=deepcopy(meta),content=content,content_hash=digest(content))

class Builder:
    """One fixed-grid serial builder; results detached. Publisher independent of builder."""
    def __init__(self,state,identity,h):
        self.identity=deepcopy(identity);self.mesh=SnapshotDisplay(state,identity,h);self.norm=NormalCache();self.mat=RecordCache();self.water=RecordCache();self.sea=RecordCache();self.body=RecordCache()
    def build(self,state,h):
        p=project(state,self.identity,h);m,stats=self.mesh.advance(state,h);stats.pop('water_body_cache');stats.pop('material_cache');meta=binding(state,h,m);g=groups(m);rows={x['id']:x for x in p['cells']};cfg=state['natural']['config'];area=cfg['side_mm']**2;rho=cfg['water_density_kg_m3'];sea=p['sea_level_mm'];stocks={k:F(int(x['water_ng']),1000*rho) for k,x in rows.items()}
        vn,ns=self.norm.build(m);stats.update(ns)
        tags={k:('ocean' if x['ocean'] else 'wet' if stocks[k]>0 else 'dry',x['use']) for k,x in rows.items()}
        amounts={name:area if name=='unknown' else 0 for name in PALETTE}
        def mat(k):return dict(cover_area_mm2=amounts.copy(),cover_fraction={name:pair(F(v,area)) for name,v in amounts.items()},wet_status=tags[k][0],land_use=tags[k][1],diagnostic_rgb=list(PALETTE['unknown']))
        mats,stats['material_records_rebuilt']=self.mat.build({k:(REV,area,*t) for k,t in tags.items()},mat)
        material=dict(cells=mats,cover_total_mm2={k:v*len(rows) for k,v in amounts.items()},wet_status_area_mm2={t:area*sum(x[0]==t for x in tags.values()) for t in ('unknown','dry','wet','ocean')})
        keys={k:(REV,tuple(g[k]),stocks[k]) for k in rows}
        water,stats['stock_records_rebuilt']=self.water.build(keys,lambda k:render_cell(g[k],fit(g[k],stocks[k]),stocks[k]))
        owners={k for k,x in rows.items() if x['ocean']};geo=geometry(cfg['rows'],cfg['cols'],cfg['side_mm']);require(owners==set(ocean_mask(state['natural']['elevation_mm'],sea,geo)),'coarse ocean evidence')
        fixed,stats['fixed_ocean_records_rebuilt']=self.sea.build({k:(keys[k],sea) for k in sorted(owners)},lambda k:render_cell(g[k],F(sea),stocks[k]))
        edges=[e for e in geo[2] if set(e)<=owners];declarations={}
        for i,ks in enumerate(components(owners,edges)):
            declarations[f'ocean-{i}']=dict(id=f'ocean-{i}',members=ks,links=[list(e) for e in edges if set(e)<=set(ks)],source_hash=h,evidence='checked schema19 MAP ocean mask and four-neighbor faces; coarse synthetic hypothesis only',fixed_level_mm=sea)
        bk={k:(REV,sea,tuple((o,keys[o]) for o in b['members']),tuple(map(tuple,b['links']))) for k,b in declarations.items()}
        old_ids=set(self.body.data);bodies,stats['bodies_rebuilt']=self.body.build(bk,lambda k:reconstruct(m,stocks,[declarations[k]],h)['bodies'][k]);stats['bodies_removed']=len(old_ids-set(bodies));stats['body_members_current']=len(owners)
        plan,ls=self.mesh.block_plan();stats.update(ls);bare={k:v for k,v in m.items() if k not in ('source_hash','version','tick_ns','synthetic')};lod={name:emit(bare,plan,select(plan,scale)) for name,scale in [('near',1),('far',125000)]}
        contents=dict(mesh=m,normals=vn,material=material,water=dict(stock_fit=water,ocean_level=fixed),bodies=dict(bodies=bodies,unassigned=sorted(set(rows)-owners)),lod=lod)
        out=dict(format=REV,binding=meta,layers={k:wrap(meta,v) for k,v in contents.items()});require(digest(state)==h,'authority mutation')
        return deepcopy(out),stats

def validate(bundle):
    require(set(bundle)=={'format','binding','layers'} and bundle['format']==REV,'bundle format');b=bundle['binding'];require(set(b)=={'source_hash','version','tick_ns','generation','geometry_hash'},'binding fields');require(type(b['version']) is int and b['version']>=0 and type(b['generation']) is int and b['generation']>=0 and type(b['tick_ns']) is str and b['tick_ns'].isdigit(),'clock')
    require(set(bundle['layers'])==set(LAYERS),'missing layer')
    for name,layer in bundle['layers'].items():require(set(layer)=={'binding','content','content_hash'} and layer['binding']==b and digest(layer['content'])==layer['content_hash'],'mixed or corrupt layer '+name)
    m=bundle['layers']['mesh']['content'];require(digest(m)==b['geometry_hash'] and all(m[k]==b[k] for k in ('source_hash','version','tick_ns')),'mesh binding');require(len(bundle['layers']['normals']['content'])==len(m['vertices']),'normal count')
    return digest(bundle)

class Publisher:
    """Process-local CAS; immutable canonical bytes; readers see complete old or new bundle.
    Integrity check, not authorization or proof of correct layer content.
    """
    def __init__(self):self._lock=Lock();self._raw=None;self._id=None
    def publish(self,bundle,expected):
        raw=canonical(bundle);candidate=json.loads(raw);h=validate(candidate)
        with self._lock:
            require(expected==self._id,'publication parent conflict')
            if self._raw is not None:
                old=json.loads(self._raw)['binding'];new=candidate['binding'];require(new['generation']==old['generation'] and new['version']>=old['version'] and int(new['tick_ns'])>=int(old['tick_ns']),'publication order')
                require(new['version']!=old['version'] or h==self._id,'same version bundle conflict')
            self._raw=raw;self._id=h;return h
    def read(self):
        with self._lock:raw,h=self._raw,self._id
        require(raw is not None,'not ready');return h,json.loads(raw)
    def view(self,mode):
        require(mode in ('near','far'),'camera mode');h,b=self.read();return dict(bundle_hash=h,binding=b['binding'],mode=mode,mesh=b['layers']['lod']['content'][mode])

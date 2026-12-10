"""GEO07 explicit synthetic evidence, not political authority or access control."""
from copy import deepcopy
from threading import Lock
import json
from src.m0 import digest, canonical
from src.micro_world_map import require
from src.civil_geography_candidate import project as civil_project
from src.terrain_bundle_candidate import validate as terrain_validate, wrap

REV='m0r76-political-v1'
KINDS=('claim','control','admin')

def token(x): return type(x) is str and bool(x.strip())
def uint(x): return type(x) is int and x>=0

def project(civil, evidence, expected_hash):
    require(type(evidence) is dict and digest(evidence)==expected_hash,'missing or corrupt evidence')
    require(set(evidence)=={'format','binding','sources','records'} and evidence['format']==REV,'evidence schema')
    b={k:deepcopy(civil[k]) for k in ('identity','source_hash','version','tick_ns','generation','geometry_hash')}
    require(evidence['binding']==b,'stale evidence snapshot')
    t=int(b['tick_ns']); cells=civil['cells']; sources=evidence['sources']; records=evidence['records']
    require(type(sources) is dict and type(records) is list,'evidence collections')
    for k,v in sources.items():
        require(token(k) and type(v) is dict and set(v)=={'description','sha256'} and token(v['description']) and digest(v['description'])==v['sha256'],'source metadata hash')
    seen=set(); active=[]; history=[]
    for r in records:
        require(type(r) is dict and set(r)=={'id','source','kind','actor','level','cells','start','end','known_at'},'record schema')
        require(token(r['id']) and r['id'] not in seen and token(r['source']) and r['source'] in sources and token(r['actor']),'record identity/source')
        seen.add(r['id']); require(r['kind'] in KINDS and (token(r['level']) if r['kind']=='admin' else r['level'] is None),'layer/level')
        require(uint(r['start']) and (r['end'] is None or uint(r['end']) and r['end']>r['start']) and uint(r['known_at']) and r['known_at']<=t,'validity/knowledge')
        cs=r['cells'];require(type(cs) is list and bool(cs) and all(token(c) and c in cells for c in cs) and len(set(cs))==len(cs),'cell membership')
        (active if r['start']<=t and (r['end'] is None or t<r['end']) else history).append(deepcopy(r))
    active.sort(key=lambda r:r['id']);history.sort(key=lambda r:r['id'])
    rows={}; areas={};union={k:0 for k in KINDS}
    for k,c in sorted(cells.items()):
        rs=[r for r in active if k in r['cells']]; groups={}; refs={}
        for r in rs:
            key=r['kind'] if r['kind']!='admin' else 'admin:'+r['level'];groups.setdefault(key,set()).add(r['actor']);refs.setdefault(key,[]).append(r['id'])
        labels={key:sorted(v) for key,v in sorted(groups.items())}; flags=sorted(key for key,v in labels.items() if len(v)>1)
        for kind in KINDS:
            if any(r['kind']==kind for r in rs):union[kind]+=c['area_mm2']
        for key,vs in labels.items():
            for v in vs:areas.setdefault(key,{});areas[key][v]=areas[key].get(v,0)+c['area_mm2']
        rows[k]=dict(labels=labels,record_ids=refs,competing=flags,unknown_layers=[kind for kind in KINDS if not any(r['kind']==kind for r in rs)],claim_control_differ=bool(labels.get('claim') and labels.get('control') and labels['claim']!=labels['control']),mesh_face_ids=deepcopy(c['mesh_face_ids']),area_mm2=c['area_mm2'])
    edges=[];g=civil['grid'];cols=g['cols'];rmax=g['rows']
    for r in range(rmax):
        for c in range(cols):
            k=f'r{r}c{c}';a=r*(cols+1)+c
            for rr,cc,vs in ((r,c+1,[a+1,a+cols+2]),(r+1,c,[a+cols+1,a+cols+2])):
                if rr>=rmax or cc>=cols:continue
                j=f'r{rr}c{cc}';x,y=rows[k]['labels'],rows[j]['labels']
                for key in sorted(set(x)|set(y)):
                    if x.get(key)!=y.get(key):edges.append(dict(cells=[k,j],layer=key,labels=[x.get(key),y.get(key)],edge_vertices=vs,unknown_side=key not in x or key not in y))
    return dict(format=REV,display_only=True,privileged_diagnostic=True,binding=b,evidence_hash=expected_hash,sources=deepcopy(sources),active=active,inactive=history,cells=rows,union_area_mm2=union,actor_area_mm2=areas,label_edges=edges,scope='synthetic explicit evidence; not sovereignty determination or permission')

def assemble(terrain,state,identity,h,evidence,eh):
    terrain_validate(terrain);civil=civil_project(state,identity,h);meta=terrain['binding'];require(all(civil[k]==v for k,v in meta.items()),'civil terrain mismatch')
    political=project(civil,evidence,eh)
    return dict(format=REV,binding=deepcopy(meta),terrain=deepcopy(terrain),civil=wrap(meta,civil),political=wrap(meta,political))

def validate(bundle):
    require(set(bundle)=={'format','binding','terrain','civil','political'} and bundle['format']==REV,'extended bundle schema');b=bundle['binding'];terrain_validate(bundle['terrain']);require(bundle['terrain']['binding']==b,'terrain mismatch')
    for k in ('civil','political'):
        l=bundle[k];require(set(l)=={'binding','content','content_hash'} and l['binding']==b and digest(l['content'])==l['content_hash'],'mixed or corrupt '+k)
    c=bundle['civil']['content'];p=bundle['political']['content'];require(all(c[k]==v and p['binding'][k]==v for k,v in b.items()) and p['binding']['identity']==c['identity'],'internal binding')
    return digest(bundle)

class Publisher:
    def __init__(self):self.lock=Lock();self.raw=None;self.h=None
    def publish(self,bundle,expected):
        raw=canonical(bundle);candidate=json.loads(raw);h=validate(candidate)
        with self.lock:
            require(expected==self.h,'parent conflict')
            if self.raw is not None:
                old=json.loads(self.raw)['binding'];new=candidate['binding'];require(old['generation']==new['generation'] and new['version']>=old['version'] and int(new['tick_ns'])>=int(old['tick_ns']),'publication order');require(new['version']!=old['version'] or h==self.h,'same version conflict')
            self.raw=raw;self.h=h;return h
    def read(self):
        with self.lock:require(self.raw is not None,'not ready');return self.h,json.loads(self.raw)

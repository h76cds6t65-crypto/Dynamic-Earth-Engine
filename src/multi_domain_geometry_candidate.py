"""M182: externally pinned translations, common tick, read-only composition."""
import json
from dataclasses import dataclass
from src.m0 import canonical,digest
from src.natural import need
from src.synthetic_geometry_candidate import verified,ints,viewport
from src.committed_map_candidate import Captured

SCOPE='DECLARED_SHARED_CARTESIAN_NM_READ_ONLY_NOT_PHYSICAL_CONTACT'
@dataclass(frozen=True)
class Layout:
    payload:str
    pin:str

def layout(frame,members):
    need(type(frame) is str and frame.startswith('m182-') and len(frame)<=100,'explicit synthetic frame')
    need(type(members) is list and 2<=len(members)<=32,'member count')
    ids=[];worlds=[]
    for m in members:
        need(type(m) is dict and set(m)=={'identity','domain','declaration_pin','capture_pin','head','offset_nm'},'member schema')
        need(all(type(m[k]) is str and len(m[k])==64 and all(c in '0123456789abcdef' for c in m[k]) for k in ('identity','declaration_pin','capture_pin','head')),'member pins')
        d=m['domain'];need(type(d) is list and len(d)==6 and type(d[0]) is str and d[0].startswith('m172-') and d[1:4]==['cart-nm','column','ns'],'member domain')
        ints(m['offset_nm'],3);ids.append(m['identity']);worlds.append(d[0])
    need(len(set(ids))==len(ids) and len(set(worlds))==len(worlds),'unique domain and identity')
    p=dict(frame=frame,clock='declared_common_ns_epoch',members=members,scope=SCOPE)
    return Layout(canonical(p),digest(p))

def overlap(a,b):
    x,y,w,h=a;u,v,r,s=b
    return max(x,u)<min(x+w,u+r) and max(y,v)<min(y+h,v+s)

def prepare(l,expected_pin,sources):
    need(type(l) is Layout and l.pin==expected_pin,'expected layout pin')
    try:p=json.loads(l.payload)
    except (ValueError,TypeError):need(False,'layout JSON')
    need(type(p) is dict and set(p)=={'frame','clock','members','scope'},'layout schema')
    need(digest(p)==l.pin and layout(p['frame'],p['members']).payload==l.payload,'layout integrity')
    need(type(sources) is dict and set(sources)=={m['identity'] for m in p['members']},'exact source roster')
    result=[]
    for m in p['members']:
        source=sources[m['identity']];need(type(source) is tuple and len(source)==2,'source pair')
        d,c=source;need(type(c) is Captured and c.pin==m['capture_pin'],'capture pin')
        decl,q=verified(d,c,m['identity'],m['head'],m['declaration_pin']);need(q['domain']==m['domain'],'domain pin')
        g=decl['geometry'];dx,dy,dz=m['offset_nm'];x,y,w,h=g['rect'];g['rect']=ints([x+dx,y+dy,w,h],4)
        ints([x+dx+w,y+dy+h],2)
        for k in ('surface_z_nm','soil_bottom_z_nm'):g[k]+=dz;ints([g[k]],1)
        g['points']={k:ints([x+dx,y+dy,z+dz],3) for k,(x,y,z) in g['points'].items()}
        need(not any(overlap(g['rect'],a[1]['geometry']['rect']) for a in result),'overlapping land supports')
        result.append((m,decl,q,{s['seq']:s for s in q['snapshots']}))
    return p,result

def observe(prepared,tick,sequences,rect):
    p,domains=prepared;need(type(tick) is int and tick>=0,'common tick');x,y,w,h=ints(rect,4);need(w>0 and h>0,'viewport extent')
    need(type(sequences) is dict and set(sequences)=={m['identity'] for m,_,_,_ in domains},'exact sequence roster')
    rows=[];stocks=[];edges=[];pins=[]
    for m,decl,q,idx in domains:
        ident=m['identity'];seq=sequences[ident];need(type(seq) is int and seq>=0,'sequence');s=idx.get(seq)
        need(s is not None and s['tick']==tick,'missing or different committed tick')
        v=viewport(decl,q,seq,rect);known={r['id'] for r in v['rows']};unknown={r['id'] for r in v['unknown']}
        rows.extend(dict(id=r['id'],domain_identity=ident,geometry=r['geometry']) for r in v['rows'])
        stocks.extend(dict(r,domain_identity=ident,spatial_support=None if r['id'] in unknown else 'declared',visible=r['id'] in known) for r in s['rows'])
        edges.extend(dict(domain_identity=ident,edge=e) for e in q['edges'])
        pins.append(dict(identity=ident,domain=m['domain'],seq=seq,version=s['version'],state_pin=s['pin'],terminal=s['terminal'],capture_pin=m['capture_pin'],declaration_pin=m['declaration_pin'],head=m['head']))
    # Detach nested lists/dicts, including caller rect and prepared capture data.
    return json.loads(canonical(dict(frame=p['frame'],scope=SCOPE,tick=tick,rect=rect,pins=pins,visible_rows=rows,stocks=stocks,edges=edges,physical_contact=None,atomic_multidomain=False)))

def views(l,expected_pin,sources,requests,*,batched=True):
    need(type(requests) is tuple and 1<=len(requests)<=64,'request count')
    if batched:
        p=prepare(l,expected_pin,sources)
        return [observe(p,*r) for r in requests]
    return [observe(prepare(l,expected_pin,sources),*r) for r in requests]

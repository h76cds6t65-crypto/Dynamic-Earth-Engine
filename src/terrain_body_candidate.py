"""Connected display water hypotheses; no changes to hydraulic stocks or topology."""
from fractions import Fraction as F
from collections import defaultdict
from src.terrain_diagnostic import pair,require
from src.terrain_water_candidate import groups,fit,render_cell,clip
from src.shore_geometry import rational
from src.m0 import digest
from src.micro_world_map import project
from src.terrain_mesh_candidate import snapshot
from src.spatial import geometry,ocean_mask


def components(nodes,edges):
    left=set(nodes); adj=defaultdict(set)
    for a,b in edges: adj[a].add(b);adj[b].add(a)
    out=[]
    while left:
        root=min(left); left.remove(root); found={root}; todo=[root]
        while todo:
            for b in sorted(adj[todo.pop()] & left):
                left.remove(b);found.add(b);todo.append(b)
        out.append(sorted(found))
    return out


def edge_index(g):
    edges=defaultdict(list); tris={}
    for k,ts in sorted(g.items()):
        for i,t in enumerate(ts):
            key=(k,i);tris[key]=t
            for a,b in zip(t,t[1:]+t[:1]):edges[tuple(sorted((a,b)))].append(key)
    require(all(len(v)<=2 for v in edges.values()),'nonmanifold geometry')
    return tris,edges


def wet_segment(edge,h):
    a,b=edge
    if h<=min(a[2],b[2]):return ()
    if h>=max(a[2],b[2]):return ((a[0],a[1],h),(b[0],b[1],h))
    lo,hi=sorted(edge,key=lambda p:p[2]);t=(h-lo[2])/(hi[2]-lo[2]);p=(lo[0]+t*(hi[0]-lo[0]),lo[1]+t*(hi[1]-lo[1]),h)
    return tuple(sorted(((lo[0],lo[1],h),p)))


def reconstruct(m,stocks,bodies,source_hash):
    """Caller supplies independently justified body declarations; validate support, not provenance truth."""
    require(m.get('source_hash')==source_hash,'source binding')
    before=digest(m);g=groups(m);tris,edges=edge_index(g)
    require(set(stocks)==set(g),'stock support');stocks={k:rational(v) for k,v in stocks.items()};require(all(v>=0 for v in stocks.values()),'negative stock')
    adjacent={tuple(sorted((v[0][0],v[1][0]))) for v in edges.values() if len(v)==2 and v[0][0]!=v[1][0]}
    used=set();ids=set();out={}
    for b in bodies:
        require(set(b)=={'id','members','links','evidence','source_hash','fixed_level_mm'},'body fields')
        bid=b['id'];ks=b['members'];require(type(bid) is str and bid and bid not in ids,'body id');ids.add(bid)
        require(type(ks) is list and ks and len(set(ks))==len(ks) and set(ks)<=set(g) and not set(ks)&used,'body membership');members=set(ks);used|=members
        require(b['source_hash']==source_hash and type(b['evidence']) is str and bool(b['evidence'].strip()),'body evidence')
        raw=b['links'];require(type(raw) is list and all(type(e) in (list,tuple) and len(e)==2 and all(k in members for k in e) for e in raw),'link fields');links={tuple(sorted(e)) for e in raw};require(len(links)==len(raw) and links<=adjacent and len(components(members,links))==1,'evidenced face graph')
        ts=[t for k in sorted(members) for t in g[k]];target=sum(stocks[k] for k in members);h=fit(ts,target)
        def view(level):
            cells={k:render_cell(g[k],level,stocks[k]) for k in sorted(members)}; wet={i for i,t in tris.items() if i[0] in members and clip(t,level)[1]>0}; pairs=[];real_links=set();unknown=[];seams=0
            for e,v in edges.items():
                if len(v)!=2 or not wet_segment(e,level):continue
                a,c=v; k,l=a[0],c[0]
                if k not in members and l not in members:continue
                if k not in members or l not in members:
                    unknown.append(tuple(sorted((k,l))));continue
                if a not in wet or c not in wet:continue
                if k==l or tuple(sorted((k,l))) in links:
                    pairs.append((a,c))
                    if k!=l:
                        real_links.add(tuple(sorted((k,l))))
                        p,q=clip(tris[a],level)[0],clip(tris[c],level)[0]
                        seg=set(wet_segment(e,level));require(seg<=set(p) and seg<=set(q),'seam mismatch');seams+=1
                else:unknown.append(tuple(sorted((k,l))))
            cc=components(wet,pairs);r={k:F(*map(int,v['residual_mm3'])) for k,v in cells.items()};actual=target+sum(r.values()); topology=(not wet and target==0 and not links) or (len(cc)==1 and real_links==links and all(any(i[0]==k for i in wet) for k in members if stocks[k]>0))
            return dict(level_mm=pair(level),volume_mm3=pair(actual),target_mm3=pair(target),residual_mm3=pair(actual-target),max_owner_abs_residual_mm3=pair(max(map(abs,r.values()),default=F(0))),owner_l1_mm3=pair(sum(map(abs,r.values()))),owner_residual_mm3={k:pair(v) for k,v in r.items()},wet_triangle_components=len(cc),approved_wet_links=len(real_links),equal_level_seams=seams,unresolved_contacts=[list(x) for x in sorted(set(unknown))],topology_ok=topology,volume_ok=abs(actual-target)<=target/F(10**9),cells=cells)
        stock=view(h);require(stock['volume_ok'],'aggregate bracket');fixed=None if b['fixed_level_mm'] is None else view(rational(b['fixed_level_mm']))
        out[bid]=dict(evidence=b['evidence'],members=sorted(members),links=[list(x) for x in sorted(links)],stock_fit=stock,fixed_stage=fixed,stock_screen='PASS_BOUNDED' if stock['topology_ok'] else 'REJECT_TOPOLOGY',fixed_screen=None if fixed is None else 'PASS_BOUNDED' if fixed['topology_ok'] and fixed['volume_ok'] else 'DISCREPANCY_NOT_ADOPTED')
    require(digest(m)==before,'mesh mutation')
    return dict(format='geo04-body-v1',source_hash=source_hash,geometry_hash=before,display_only=True,bodies=out,unassigned=sorted(set(g)-used),runtime='NOT_ACTIVATED')


def archived_ocean(state,identity,source_hash):
    p=project(state,identity,source_hash);m=snapshot(state,identity,source_hash);n=state['natural'];cfg=n['config'];g=geometry(cfg['rows'],cfg['cols'],cfg['side_mm']);owners={q['id'] for q in p['cells'] if q['ocean']};require(owners==set(ocean_mask(n['elevation_mm'],p['sea_level_mm'],g)),'coarse ocean evidence');edges=[e for e in g[2] if set(e)<=owners];bodies=[dict(id=f'ocean-{i}',members=ks,links=[list(e) for e in edges if set(e)<=set(ks)],source_hash=source_hash,evidence='checked schema19 MAP ocean mask and four-neighbor faces; coarse synthetic hypothesis only',fixed_level_mm=p['sea_level_mm']) for i,ks in enumerate(components(owners,edges))];stocks={q['id']:F(int(q['water_ng']),1000*cfg['water_density_kg_m3']) for q in p['cells']};out=reconstruct(m,stocks,bodies,source_hash);require(digest(state)==source_hash,'state mutation');return out

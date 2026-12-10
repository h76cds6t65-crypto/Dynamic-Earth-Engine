"""Lossless display-only per-owner LOD; no simulation or water rewrite."""
from collections import Counter
from fractions import Fraction as F
from src.m0 import digest
from src.terrain_diagnostic import pair, require


def xyz(v):
    return tuple(F(*map(int, q)) for q in v)


def plan(m):
    nr,nc=m['rows'],m['cols']; n=nr*nc; k=(nr+1)*(nc+1)
    require(m.get('display_only') is True and len(m['vertices'])==k+n and len(m['faces'])==4*n and len(m['owners'])==4*n,'GEO01 source required')
    v=tuple(map(xyz,m['vertices'])); entries=[]
    for r in range(nr):
        for c in range(nc):
            j=r*nc+c; a=r*(nc+1)+c; b=a+nc+1; d=a+1; e=b+1; mid=k+j; owner=f'r{r}c{c}'
            fine=((a,b,mid),(b,e,mid),(e,d,mid),(d,a,mid))
            require(tuple(map(tuple,m['faces'][4*j:4*j+4]))==fine and m['owners'][4*j:4*j+4]==[owner]*4,'source face/owner mismatch')
            coarse=None
            for i,h,faces in ((a,e,((a,b,e),(a,e,d))),(b,d,((a,b,d),(b,e,d)))):
                if all(2*v[mid][p]==v[i][p]+v[h][p] for p in range(3)):
                    coarse=faces;break
            entries.append((owner,mid,fine,coarse))
    return dict(source=digest(m),entries=tuple(entries),vertices=v,rows=nr,cols=nc)


def select(p,camera,enter,exit,*,previous=None,protected=()):
    require(type(camera) in (tuple,list) and len(camera)==3 and all(type(x) is int for x in camera),'integer camera mm')
    require(type(enter) is int and type(exit) is int and enter>exit>=0,'LOD thresholds')
    owners={x[0] for x in p['entries']}; protected=set(protected)
    require(protected<=owners,'protected owner')
    prior=set()
    if previous is not None:
        require(previous.get('source')==p['source'] and type(previous.get('coarse')) is list,'stale LOD state')
        prior=set(previous['coarse']); require(len(prior)==len(previous['coarse']) and prior<={o for o,_,_,q in p['entries'] if q is not None},'invalid LOD state')
    chosen=[]
    for owner,mid,_,coarse in p['entries']:
        if coarse is None or owner in protected:continue
        dist2=sum((x-y)**2 for x,y in zip(p['vertices'][mid],camera))
        if (owner in prior and dist2>=exit**2) or (owner not in prior and dist2>enter**2):chosen.append(owner)
    return dict(source=p['source'],coarse=chosen)


def emit(m,p,state):
    require(digest(m)==p['source']==state.get('source'),'stale LOD source')
    chosen=set(state['coarse']); require(len(chosen)==len(state['coarse']) and chosen<={o for o,_,_,q in p['entries'] if q is not None},'invalid coarse owners')
    faces=[];owners=[]
    for owner,_,fine,coarse in p['entries']:
        f=coarse if owner in chosen else fine
        faces.extend(f);owners.extend([owner]*len(f))
    used=sorted({i for f in faces for i in f}); remap={i:j for j,i in enumerate(used)}
    return dict(m,format='local-display-terrain-lod-v1',vertices=[m['vertices'][i] for i in used],faces=[tuple(remap[i] for i in f) for f in faces],owners=owners,source_vertex_indices=used,lod_source=p['source'],coarse_owners=state['coarse'][:],edge_count=None,boundary_edges=None)


def verify(m,lod):
    """Independent area/integral, edge pairing, exact source-vertex and local surface checks."""
    require(lod['lod_source']==digest(m),'source mismatch'); v=list(map(xyz,lod['vertices'])); original=list(map(xyz,m['vertices'])); ids=lod['source_vertex_indices']; require(len(ids)==len(set(ids))==len(v) and all(v[j]==original[i] for j,i in enumerate(ids)),'vertex mismatch')
    areas=Counter(); integrals=Counter(); edges=Counter(); groups={}
    for f,o in zip(lod['faces'],lod['owners']):
        a,b,c=(v[i] for i in f); area=((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
        require(area>0,'orientation'); areas[o]+=area; integrals[o]+=area*(a[2]+b[2]+c[2])/3;groups.setdefault(o,[]).append(tuple(ids[i] for i in f))
        for x,y in zip(f,f[1:]+f[:1]):edges[x,y]+=1
    require(len(lod['faces'])==len(lod['owners']),'face owner count')
    unique={tuple(sorted(e)) for e in edges}; boundary=[]
    for a,b in unique:
        counts=edges[a,b],edges[b,a];require(counts in ((1,1),(1,0),(0,1)),'edge incidence')
        if sum(counts)==1:boundary.append((a,b))
    nr,nc=m['rows'],m['cols']; side=m['side_mm']; k=(nr+1)*(nc+1)
    require(len(boundary)==2*(nr+nc) and len(v)-len(unique)+len(lod['faces'])==1,'disk topology')
    require(all((v[a][0]==v[b][0] in (0,nc*side)) or (v[a][1]==v[b][1] in (0,-nr*side)) for a,b in boundary),'interior boundary')
    for r in range(nr):
        for c in range(nc):
            j=r*nc+c;o=f'r{r}c{c}'; a=r*(nc+1)+c;b=a+nc+1;d=a+1;e=b+1;mid=k+j
            require(areas[o]==F(*map(int,m['cell_area_mm2'][j])) and integrals[o]==F(*map(int,m['cell_integral_mm3'][j])),'per-owner integral')
            fs=groups[o]
            if len(fs)==4:require(fs==list(map(tuple,m['faces'][4*j:4*j+4])),'fine topology')
            else:
                require(len(fs)==2,'coarse face count')
                if fs==[(a,b,e),(a,e,d)]:i,h=a,e
                elif fs==[(a,b,d),(b,e,d)]:i,h=b,d
                else:require(False,'diagonal topology')
                require(all(2*original[mid][p]==original[i][p]+original[h][p] for p in range(3)),'surface changed')
    require(len(groups)==nr*nc,'owner coverage')
    return dict(edges=len(unique),boundary_edges=len(boundary),exact_surface=True,exact_owner_integrals=True,vertices=len(v),faces=len(lod['faces']))

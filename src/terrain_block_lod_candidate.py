"""Exact overlay, bounded cross-owner display-only LOD; no authority write."""
from collections import Counter
from fractions import Fraction as F
from src.m0 import digest
from src.terrain_diagnostic import require, pair
from src.terrain_lod_candidate import plan


def cross(a,b,p):
    return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])


def clip(poly, tri):
    for a,b in zip(tri,tri[1:]+tri[:1]):
        out=[]
        if not poly: break
        for p,q in zip(poly,poly[1:]+poly[:1]):
            u,w=cross(a,b,p),cross(a,b,q)
            if u>=0:out.append(p)
            if (u<0<w) or (w<0<u):
                t=u/(u-w);out.append(tuple(x+t*(y-x) for x,y in zip(p,q)))
        poly=out
    return poly


def height(tri,p):
    a,b,c=tri;d=cross(a,b,c);require(d>0,'orientation')
    return (cross(b,c,p)*a[2]+cross(c,a,p)*b[2]+cross(a,b,p)*c[2])/d


def integral(tri):
    a,b,c=tri;return cross(a,b,c)*sum(p[2] for p in tri)/6


def overlay(v, fine, coarse):
    """Exact maximum over overlay vertices; exact overlap projected areas/integrals."""
    areas=Counter(); delta=Counter(); face_owners=[];err=F(0)
    for cf in coarse:
        t=tuple(v[i] for i in cf); mapping=Counter()
        require(cross(*t)>0,'coarse winding')
        for o,ff in fine:
            s=tuple(v[i] for i in ff);p=clip([q[:2] for q in s],t)
            if len(p)<3:continue
            e=[height(t,q)-height(s,q) for q in p]
            for i in range(1,len(p)-1):
                a=cross(p[0],p[i],p[i+1])/2
                if not a:continue
                require(a>0,'overlay orientation');mapping[o]+=a;areas[o]+=a
                delta[o]+=a*(e[0]+e[i]+e[i+1])/3
                err=max(err,abs(e[0]),abs(e[i]),abs(e[i+1]))
        require(sum(mapping.values())==cross(*t)/2,'coarse coverage')
        face_owners.append(dict(mapping))
    return areas,delta,err,face_owners


def prepare(m, evidence):
    p=plan(m);v=p['vertices'];nr,nc=p['rows'],p['cols'];side=m['side_mm'];known={o for o,*_ in p['entries']}
    require(evidence.get('source')==p['source'],'stale evidence')
    cells=evidence.get('cells',{});require(set(cells)<=known,'unknown owner')
    blocks=[]
    for r in range(0,nr,2):
        for c in range(0,nc,2):
            entries=[p['entries'][i*nc+j] for i in (r,r+1) for j in (c,c+1)]; owners=[e[0] for e in entries]; fine=[(o,f) for o,_,fs,_ in entries for f in fs]
            info=[cells.get(o) for o in owners];reason=None
            if not all(isinstance(q,dict) and q.get('dry') is True and q.get('protected') is False and isinstance(q.get('material'),str) and q['material'] for q in info):reason='PROTECTED_OR_UNKNOWN_OR_WET'
            elif len({q['material'] for q in info})!=1:reason='MIXED_MATERIAL'
            if reason:blocks.append(dict(owners=owners,fine=fine,reason=reason,options=[]));continue
            a=r*(nc+1)+c; w=nc+1; A,B,C,D,E,G,H,I=(a,a+w,a+2*w,a+2*w+1,a+2*w+2,a+w+2,a+2,a+1)
            outer=((A,B,I),(B,C,D),(D,E,G),(G,H,I)); options=[]
            candidates=[('six_bd',outer+((B,D,G),(B,G,I)),None),('six_di',outer+((B,D,I),(D,G,I)),None)]
            # Off-center interior vertex; exact integral via affine dependence on its height.
            k=len(v); xy=(v[A][0]+F(5,4)*side,v[A][1]-F(3,4)*side);v0=v+((xy[0],xy[1],F(0)),)
            fs=outer+((B,D,k),(D,G,k),(G,I,k),(I,B,k));target=sum(integral(tuple(v[i] for i in f)) for _,f in fine)
            base=sum(integral(tuple(v0[i] for i in f)) for f in fs);weight=sum(cross(*(v0[i] for i in f))/6 for f in fs if k in f)
            candidates.append(('eight_conservative',fs,(xy[0],xy[1],(target-base)/weight)))
            for name,fs,new in candidates:
                vv=v+((new,) if new is not None else ());areas,delta,err,mapping=overlay(vv,fine,fs)
                require(set(areas)==set(owners) and all(x==side**2 for x in areas.values()),'owner area')
                options.append(dict(name=name,faces=fs,new=new,delta=delta,err=err,mapping=mapping))
            blocks.append(dict(owners=owners,fine=fine,reason=None,options=options))
    return dict(source=p['source'],vertices=v,blocks=blocks,side=side,rows=nr,cols=nc)


def select(p, scale_mm_per_px, *, approximate=False):
    require(type(scale_mm_per_px) is int and scale_mm_per_px>0,'orthographic scale')
    side=p['side'];out=[]
    if scale_mm_per_px<F(side,100):return [None]*len(p["blocks"])
    for b in p['blocks']:
        allowed=[]
        for q in b['options']:
            err=q['err'];delta=q['delta'];mean=max(map(abs,delta.values()),default=0)/side**2
            if err>F(side,10) or 2*err>scale_mm_per_px:continue
            if sum(delta.values())!=0:continue
            if mean and (not approximate or mean>F(side,50)):continue
            allowed.append(q)
        out.append(min(allowed,key=lambda q:(len(q['faces']),q['err'],q['name'])) if allowed else None)
    return out


def emit(m,p,choices):
    require(digest(m)==p['source'] and len(choices)==len(p['blocks']),'stale plan')
    v=list(p['vertices']); faces=[];maps=[]; labels=[]; maxerr=F(0);delta=Counter();coarse=0
    for b,q in zip(p['blocks'],choices):
        if q is None:
            for o,f in b['fine']:faces.append(f);maps.append({o:cross(*(v[i] for i in f))/2});labels.append(o)
            continue
        require(any(q is x for x in b['options']),'invalid choice');coarse+=1; maxerr=max(maxerr,q['err']);delta.update(q['delta'])
        k=len(v); old=len(p['vertices']);
        if q['new'] is not None:v.append(q['new'])
        for f,mp in zip(q['faces'],q['mapping']):faces.append(tuple(k if i==old else i for i in f));maps.append(mp);labels.append('patch_'+'_'.join(b['owners']))
    used=sorted({i for f in faces for i in f});remap={i:j for j,i in enumerate(used)};vv=[v[i] for i in used];fs=[tuple(remap[i] for i in f) for f in faces]
    edges=Counter();area=Counter()
    for f,mp in zip(fs,maps):
        require(cross(*(vv[i] for i in f))>0,'winding');require(sum(mp.values())==cross(*(vv[i] for i in f))/2,'face mapping');area.update(mp)
        for a,b in zip(f,f[1:]+f[:1]):edges[a,b]+=1
    unique={tuple(sorted(e)) for e in edges};boundary=[]
    for a,b in unique:
        counts=edges[a,b],edges[b,a];require(counts in ((1,1),(0,1),(1,0)),'edge incidence')
        if sum(counts)==1:boundary.append((a,b))
    nr,nc,side=p['rows'],p['cols'],p['side'];require(len(boundary)==2*(nr+nc) and len(vv)-len(unique)+len(fs)==1,'disk')
    require(all((vv[a][0]==vv[b][0] in (0,nc*side)) or (vv[a][1]==vv[b][1] in (0,-nr*side)) for a,b in boundary),'interior boundary')
    require(len(area)==nr*nc and all(x==side**2 for x in area.values()),'owner coverage');require(sum(delta.values())==0,'aggregate integral')
    require(sum(integral(tuple(vv[i] for i in f)) for f in fs)==F(int(m['integral_mm3'])),'mesh integral')
    return dict(format='cross-owner-display-lod-v1',display_only=True,source=p['source'],vertices=[[pair(x) for x in a] for a in vv],faces=fs,owners=labels,face_owner_areas=[{o:pair(x) for o,x in sorted(mp.items())} for mp in maps],coarse_blocks=coarse,max_error_mm=pair(maxerr),max_owner_mean_error_mm=pair(max(map(abs,delta.values()),default=0)/side**2),owner_integral_residual_mm3={o:pair(x) for o,x in sorted(delta.items()) if x},boundary_edges=len(boundary),edge_count=len(unique))

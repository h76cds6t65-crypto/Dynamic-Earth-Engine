"""Read-only exact local terrain display mesh, not physical AMR."""
from fractions import Fraction as F
from collections import Counter
from src.terrain_diagnostic import analyze, project, pair, require
from src.m0 import digest


def mesh(z, side, *, corner_heights=None):
    info=analyze(z,side); nr,nc=info['rows'],info['cols']
    def weights(i,n):
        if i==0: return ((0,F(3,2)),(1,F(-1,2)))
        if i==n: return ((n-1,F(3,2)),(n-2,F(-1,2)))
        return ((i-1,F(1,2)),(i,F(1,2)))
    verts=[(F(c*side),F(-r*side),sum(z[i][j]*a*b for i,a in weights(r,nr) for j,b in weights(c,nc))) for r in range(nr+1) for c in range(nc+1)]
    if corner_heights is not None:
        require(len(corner_heights)==len(verts) and all(type(h) is F for h in corner_heights),'corner heights')
        verts=[(x,y,h) for (x,y,_),h in zip(verts,corner_heights)]
    faces=[]; owners=[]; boundary=Counter(); cell_integrals=[]; cell_areas=[]
    for r in range(nr):
        for c in range(nc):
            i=r*(nc+1)+c; corners=(i,i+nc+1,i+nc+2,i+1)
            h=3*z[r][c]-sum(verts[k][2] for k in corners)/2
            m=len(verts); verts.append((F((2*c+1)*side,2),F(-(2*r+1)*side,2),h))
            area=integral=F(0)
            for a,b in zip(corners,corners[1:]+corners[:1]):
                face=(a,b,m); faces.append(face); owners.append(f'r{r}c{c}')
                x,y,t=(verts[k] for k in face)
                A=((y[0]-x[0])*(t[1]-x[1])-(y[1]-x[1])*(t[0]-x[0]))/2
                require(A>0,'upward triangle'); area+=A; integral+=A*(x[2]+y[2]+t[2])/3
                for p,q in zip(face,face[1:]+face[:1]): boundary[p,q]+=1
            require(area==side**2 and integral==side**2*z[r][c],'cell geometry integral')
            cell_areas.append(pair(area)); cell_integrals.append(pair(integral))
    edges={tuple(sorted(e)) for e in boundary}; outer=0
    for a,b in edges:
        counts=(boundary[a,b],boundary[b,a]); require(counts in ((1,1),(1,0),(0,1)),'edge topology')
        if sum(counts)==1: outer+=1
    require(outer==2*(nr+nc) and len(verts)-len(edges)+len(faces)==1,'disk topology')
    lo,hi=min(v[2] for v in verts),max(v[2] for v in verts)
    return dict(format='local-display-terrain-v1',frame='local x column, y minus row, z up; arbitrary datum',unit='mm',rows=nr,cols=nc,side_mm=side,vertices=[[pair(v) for v in p] for p in verts],faces=faces,owners=owners,cell_area_mm2=cell_areas,cell_integral_mm3=cell_integrals,integral_mm3=info['elevation_area_integral_mm3'],edge_count=len(edges),boundary_edges=outer,source_min_mm=info['min_mm'],source_max_mm=info['max_mm'],mesh_min_mm=pair(lo),mesh_max_mm=pair(hi),overshoot_mm=pair(max(F(0),info['min_mm']-lo,hi-info['max_mm'])),display_only=True)


def snapshot(state,identity,expected_hash):
    p=project(state,identity,expected_hash); nr,nc=p['rows'],p['cols']
    z=[[p['cells'][r*nc+c]['elevation_mm'] for c in range(nc)] for r in range(nr)]
    m=mesh(z,p['side_mm']); require(digest(state)==expected_hash,'source mutation')
    return dict(m,source_hash=expected_hash,version=p['version'],tick_ns=p['tick_ns'],synthetic=True)


def obj(m):
    lines=['# Dynamic Earth Engine; display only; local metres; arbitrary datum', '# source '+str(m.get('source_hash','synthetic fixture'))]
    for v in m['vertices']:
        lines.append('v '+' '.join(f'{float(F(int(a),int(b))/1000):.9f}' for a,b in v))
    last=None
    for f,owner in zip(m['faces'],m['owners']):
        if owner!=last: lines.append('g '+owner); last=owner
        lines.append('f '+' '.join(str(i+1) for i in f))
    return '\n'.join(lines)+'\n'

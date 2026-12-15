"""T01 planar geometry only. Integer coordinates are twice millimetres."""
from collections import defaultdict
from math import isqrt, sqrt


def _area2(poly):
    return sum(x*v-y*u for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]))


def cells(rows, cols, side_mm, refined):
    if any(type(v) is not int for v in (rows,cols,side_mm)) or not (1<=rows<=64 and 1<=cols<=64 and side_mm>0):
        raise ValueError('invalid dimensions')
    if not isinstance(refined,(set,frozenset)) or any(type(p) is not tuple or len(p)!=2 or any(type(v) is not int for v in p) or not (0<=p[0]<rows and 0<=p[1]<cols) for p in refined):
        raise ValueError('invalid refinement mask')
    s=2*side_mm
    out={}
    for r in range(rows):
        for c in range(cols):
            x,y=c*s,-r*s
            corners=((x,y),(x,y-s),(x+s,y-s),(x+s,y))
            owner=f'r{r}c{c}'
            if (r,c) in refined:
                m=(x+side_mm,y-side_mm)
                for i in range(4): out[owner+f'/t{i}']=(owner,(corners[i],corners[(i+1)%4],m))
            else: out[owner]=(owner,corners)
    return out


def multistrip_cells(rows, cols, side_mm, refined, *, indexed=True):
    """One-level eight-triangle fan; coarse sides split only at shared midpoints.

    Reuse T01 parent geometry and exact twice-mm coordinates. No remap implied.
    """
    original = cells(rows, cols, side_mm, refined)
    split = []
    for key, (_, poly) in original.items():
        if '/t' in key:
            a, b, _ = poly
            split.append(tuple(sorted((a, b))))
    lookup = set(split) if indexed else tuple(split)
    out = {}
    for key, (owner, poly) in original.items():
        if '/t' in key:
            a, b, center = poly
            mid = tuple((x+y)//2 for x,y in zip(a,b))
            k = int(key.rsplit('/t',1)[1])*2
            out[f'{owner}/t{k}'] = (owner,(a,mid,center))
            out[f'{owner}/t{k+1}'] = (owner,(mid,b,center))
        else:
            vertices = []
            for a,b in zip(poly,poly[1:]+poly[:1]):
                vertices.append(a)
                if tuple(sorted((a,b))) in lookup:
                    vertices.append(tuple((x+y)//2 for x,y in zip(a,b)))
            out[key] = (owner,tuple(vertices))
    return out


def coarse_fine_strips(polygons):
    """Group actual shared edges by coarse owner and axis/line; coarse outward orientation."""
    groups = defaultdict(list)
    for endpoints, owners in edge_index(polygons).items():
        if len(owners) != 2:
            continue
        a,b = owners
        if ('/t' in a[0]) == ('/t' in b[0]):
            continue
        coarse,fine = (b,a) if '/t' in a[0] else (a,b)
        if coarse[1:] != fine[1:][::-1]:
            raise ValueError('interface orientation')
        u,v = endpoints
        if u[0] == v[0]:
            axis,line = 0,u[0]
        elif u[1] == v[1]:
            axis,line = 1,u[1]
        else:
            raise ValueError('non-axis coarse interface')
        groups[(coarse[0],axis,line)].append((endpoints,fine[0],coarse[1],coarse[2]))
    return tuple((key,tuple(sorted(strips))) for key,strips in sorted(groups.items()))


def directed_edges(polygons):
    for key,(_,poly) in polygons.items():
        for a,b in zip(poly,poly[1:]+poly[:1]):
            yield key,a,b


def edge_index(polygons):
    out=defaultdict(list)
    for k,a,b in directed_edges(polygons):
        out[tuple(sorted((a,b)))].append((k,a,b))
    return dict(sorted((e,tuple(sorted(v))) for e,v in out.items()))


def audit(rows,cols,side_mm,refined):
    p=cells(rows,cols,side_mm,refined); edges=edge_index(p)
    area=defaultdict(int); vertices=set(); boundary=interior=mixed=0; max_unit_error=0.
    for k,(owner,poly) in p.items():
        a2=_area2(poly); assert a2>0
        area[owner]+=a2
        vertices.update(poly)
        nx=ny=xx=xy=yx=yy=0
        for a,b in zip(poly,poly[1:]+poly[:1]):
            dx,dy=b[0]-a[0],b[1]-a[1]; u,v=dy,-dx
            nx+=u; ny+=v
            xx+=(a[0]+b[0])*u; xy+=(a[0]+b[0])*v
            yx+=(a[1]+b[1])*u; yy+=(a[1]+b[1])*v
            length=sqrt(dx*dx+dy*dy)
            max_unit_error=max(max_unit_error,abs((u/length)**2+(v/length)**2-1))
        assert (nx,ny,xx,xy,yx,yy)==(0,0,a2,0,0,a2)
    for (a,b),owners in edges.items():
        if len(owners)==1:
            assert (a[0]==b[0] and a[0] in (0,2*cols*side_mm)) or (a[1]==b[1] and a[1] in (0,-2*rows*side_mm))
            boundary+=1
        else:
            assert len(owners)==2
            (i,u,v),(j,w,z)=owners
            assert i!=j and u==z and v==w
            interior+=1
            mixed+=('/t' in i)!=('/t' in j)
    assert len(area)==rows*cols and set(area.values())=={8*side_mm**2}
    assert boundary==2*(rows+cols) and len(vertices)-len(edges)+len(p)==1
    assert len(p)==rows*cols+3*len(refined)
    assert len(vertices)==(rows+1)*(cols+1)+len(refined)
    assert max_unit_error<=1e-14
    return dict(cells=len(p),vertices=len(vertices),edges=len(edges),boundary=boundary,interior=interior,mixed=mixed,area_mm2=rows*cols*side_mm**2,edge_visits=sum(len(v) for v in edges.values()),max_unit_norm_squared_error=max_unit_error)

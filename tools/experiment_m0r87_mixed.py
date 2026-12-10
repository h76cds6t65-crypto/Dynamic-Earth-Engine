import json
from fractions import Fraction as F
from src.mixed_mesh_candidate import cells, edge_index, directed_edges,audit
from src.terrain_mesh_candidate import mesh
from src.shore_subgrid_candidate import square


def reference(p):
    # Independent quadratic scan: each new directed edge scans earlier groups.
    groups=[]; comparisons=0
    for k,a,b in directed_edges(p):
        for e,ls in groups:
            comparisons+=1
            if (a,b)==e or (b,a)==e:
                ls.append((k,a,b)); break
        else: groups.append((tuple(sorted((a,b))),[(k,a,b)]))
    return dict(sorted((e,tuple(sorted(v))) for e,v in groups)),comparisons


def cases():
    for mask in range(16):
        yield f'mask{mask}',2,2,501,{divmod(i,2) for i in range(4) if mask>>i&1}
    for name,fn in [('empty',lambda r,c:False),('full',lambda r,c:True),('checker',lambda r,c:(r+c)%2==0),('diagonal',lambda r,c:r==c),('river',lambda r,c:abs(c-(r//2+2))<=1)]:
        yield name,10,10,500,{(r,c) for r in range(10) for c in range(10) if fn(r,c)}


def compare_geo(rows,cols,s):
    p=cells(rows,cols,s,{(r,c) for r in range(rows) for c in range(cols)})
    m=mesh([[0]*cols for _ in range(rows)],s)
    verts=[tuple(F(*map(int,a))*2 for a in v[:2]) for v in m['vertices']]
    geo=[tuple(verts[i] for i in f) for f in m['faces']]
    assert list(v[1] for v in p.values())==geo
    a=square(1,[0]*4,0,s)[1]; assert a==s*s
    return len(geo)


def main():
    rows=[]
    for name,nr,nc,s,mask in cases():
        p=cells(nr,nc,s,mask); ref,num=reference(p); assert ref==edge_index(p)
        r=audit(nr,nc,s,mask); r.update(name=name,refined=len(mask),reference_comparisons=num)
        rows.append(r)
    return dict(scope='T01 planar nonperiodic geometry only',cases=rows,geo_comparison_faces=[compare_geo(2,2,501),compare_geo(10,10,500)],sum_edge_visits=sum(r['edge_visits'] for r in rows),sum_reference_comparisons=sum(r['reference_comparisons'] for r in rows))
if __name__=='__main__': print(json.dumps(main(),indent=2,sort_keys=True))

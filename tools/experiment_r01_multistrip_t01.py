import json
from collections import defaultdict
from fractions import Fraction as F
from src.mixed_mesh_candidate import cells,multistrip_cells,coarse_fine_strips,edge_index,_area2
from src.mixed_exchange_candidate import multistrip_geometry
from src.e018_subcycle import subcycle,subcycle_exact,hydro
from tools.experiment_m0r267_e018 import MASKS,init,audit


def geometry_check(rows,cols,side,mask):
    p=multistrip_cells(rows,cols,side,mask)
    assert p==multistrip_cells(rows,cols,side,mask,indexed=False)
    old=cells(rows,cols,side,mask);edges=edge_index(p)
    areas=defaultdict(int);vertices=set()
    for owner,poly in p.values():
        a=_area2(poly);assert a>0;areas[owner]+=a;vertices.update(poly)
    assert len(areas)==rows*cols and set(areas.values())=={8*side**2}
    assert len(p)==rows*cols+7*len(mask)
    assert len(vertices)-len(edges)+len(p)==1
    for (a,b),owners in edges.items():
        if len(owners)==1:
            assert (a[0]==b[0] and a[0] in (0,2*cols*side)) or (a[1]==b[1] and a[1] in (0,-2*rows*side))
        else:
            assert len(owners)==2 and owners[0][0]!=owners[1][0] and owners[0][1:]==owners[1][1:][::-1]
    expected={}
    for e,owners in edge_index(old).items():
        if len(owners)==2 and ('/t' in owners[0][0])!=('/t' in owners[1][0]):
            coarse=next(o for o in owners if '/t' not in o[0]);a,b=e
            axis=0 if a[0]==b[0] else 1
            expected[(coarse[0],axis,a[axis])]=(a[1-axis],b[1-axis])
    groups=coarse_fine_strips(p);assert set(dict(groups))==set(expected)
    for key,strips in groups:
        assert len(strips)==2 and len({s[1] for s in strips})==2
        axis=key[1];lo,hi=expected[key];mid=(lo+hi)//2
        assert tuple((e[0][1-axis],e[1][1-axis]) for e,*_ in strips)==((lo,mid),(mid,hi))
        assert hi-lo==2*side
    return len(groups),len(edges)


def science():
    cases=groups=edges=0
    domain=[(r,c) for r in range(2) for c in range(3)]
    for side in (500,501):
        for bits in range(1,63):
            mask={p for i,p in enumerate(domain) if bits>>i&1}
            g,e=geometry_check(2,3,side,mask);cases+=1;groups+=g;edges+=e
    for mask in ({(0,0)},{(r,c) for r in range(8) for c in range(8) if (r+c)%2==0}):
        g,e=geometry_check(8,8,501,mask);cases+=1;groups+=g;edges+=e
    steps=checks=mixed=nonzero=windows=reverse=rest_cases=0;maxcfl=0.;maxrest=0.
    dt=F(1,4000)
    for mask in MASKS:
        p=multistrip_cells(2,3,500,mask);m=multistrip_geometry(2,3,500,mask)
        ix={e:k for k,e in enumerate(edge_index(p))};support=coarse_fine_strips(p)
        for kind in ('rest','pulse','moving'):
            u,s=init(m,kind);x,log=subcycle(m,u,s,dt,8,ratio=2)
            mid,l1=subcycle(m,u,s,dt,4,ratio=2);end,l2=subcycle_exact(m,mid,dt,4,ratio=2)
            assert x==end and log==l1+l2
            c,z,n,cfl=audit(m,log,2);checks+=c;mixed+=z;nonzero+=n;maxcfl=max(maxcfl,cfl);steps+=len(log)
            if kind!='pulse':assert all(a[3]==2*a[0] for a in x)
            if kind=='rest':
                rest=max(abs(v-w) for a,b in zip(hydro(m,x),u) for v,w in zip(a,b));assert rest<=1e-12;maxrest=max(maxrest,rest);rest_cases+=1
            for start in range(0,8,2):
                for (coarse,_,_),strips in support:
                    ci=m.keys.index(coarse);vals=[]
                    for e,owner,_,_ in strips:
                        k=ix[e];fi=m.keys.index(owner)
                        for _,_,rs,_,_ in log[start:start+2]:
                            i,j,v=rs[k];assert {i,j}=={ci,fi}
                            vals.append(v[3] if i==ci else -v[3])
                    assert len(vals)==4
                    net=sum(vals);pos=sum(max(v,0) for v in vals);neg=sum(max(-v,0) for v in vals)
                    assert net==pos-neg
                    windows+=1;reverse+=bool(neg)
    rejects=0
    for mask in ({(2,0)},{(0,3)},[(0,0)]):
        try:multistrip_cells(2,3,500,mask)
        except ValueError:rejects+=1
        else:raise AssertionError('invalid accepted')
    return dict(geometry_cases=cases,geometry_groups=groups,geometry_edges=edges,physics_cases=6,steps=steps,exact_state_checks=checks,mixed_receipts=mixed,nonzero_mixed_water_receipts=nonzero,two_strip_windows=windows,negative_gross_windows=reverse,max_cfl=maxcfl,rest_cases=rest_cases,max_rest_error=maxrest,rejections=rejects,segmented_exact_cases=6,formal='NOT_RUN',r02='NOT_ACTIVATED')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

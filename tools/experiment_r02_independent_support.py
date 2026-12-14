import json
from dataclasses import replace
from fractions import Fraction as F
from math import gcd
from src.r02_independent_support import Patch,stitch,intervals
from src.mixed_mesh_candidate import multistrip_cells,_area2
from src.mixed_exchange_candidate import geometry_from_cells
from src.e018_subcycle import extensive,subcycle_bed
from src.r02_shared_face import prepare,advance_partitioned,audit_partitions


def fixtures():
    for axis in (0,1):
        for a,b in ((500,500),(500,250),(300,200)):
            length=2*a*b//gcd(a,b)
            na,nb=length//a,length//b
            for flip in (False,True):
                if axis==0:
                    A=Patch('A',na,2,a,(0,0),frozenset({(0,1)} if not flip else {(na-1,0)}))
                    B=Patch('B',nb,2,b,(4*a,0),frozenset({(0,0)} if flip else {(nb-1,1)}))
                else:
                    A=Patch('A',2,na,a,(0,0),frozenset({(0,0)} if not flip else {(1,na-1)}))
                    B=Patch('B',2,nb,b,(0,-4*a),frozenset({(1,0)} if flip else {(0,nb-1)}))
                yield axis,A,B


def monolithic(axis,A,B,p):
    rows=A.rows+B.rows if axis==1 else A.rows;cols=A.cols+B.cols if axis==0 else A.cols
    def local(k):
        head,*tail=k.split('/');r,c=map(int,head[1:].split('c'));other=r>=A.rows if axis==1 else c>=A.cols
        if other:r,c=r-(A.rows if axis==1 else 0),c-(A.cols if axis==0 else 0)
        return ('B:' if other else 'A:')+f'r{r}c{c}'+('/'+tail[0] if tail else '')
    mask=set(A.mask)|{(r+(A.rows if axis==1 else 0),c+(A.cols if axis==0 else 0)) for r,c in B.mask}
    raw=multistrip_cells(rows,cols,A.side,mask);renamed={local(k):(local(o),v) for k,(o,v) in raw.items()}
    assert p==renamed
    return geometry_from_cells({k:renamed[k] for k in p})


def science():
    rows=[];checks=steps=mono=0;rejections=0
    for axis,A,B in fixtures():
        p,s,d=stitch(A,B);assert (p,s,d)==stitch(B,A)==stitch(A,B,sweep=False)
        m=geometry_from_cells(p);plan=prepare(m,tuple(k.split(':')[0] for k in m.keys))
        assert sum(_area2(v) for _,v in p.values())==8*(A.rows*A.cols*A.side**2+B.rows*B.cols*B.side**2)
        refm=monolithic(axis,A,B,p) if A.side==B.side else None
        if refm is not None:assert refm==m;mono+=1
        local=seams=0
        for kind in ('rest','moving','dry'):
            z=tuple(F(0) if kind=='dry' else F(i%4,128) for i in range(len(m.keys)))
            u=tuple((float(F(0) if kind=='dry' and k.startswith('B:') else F(1,4)-v),.012 if kind=='moving' else 0.,0.) for k,v in zip(m.keys,z))
            x=extensive(m,u,tuple(F(w[0])*F(a)*2 for w,a in zip(u,m.areas)))
            dt=F(1,4000);out=advance_partitioned(m,x,dt,4,z,plan);assert out==subcycle_bed(refm or m,x,dt,4,z,ratio=1)
            a=audit_partitions(m,out[1],plan);checks+=a['partition_global'];local+=a['local'];seams+=a['seams'];steps+=4
        rows.append(dict(axis=axis,sides=[A.side,B.side],strips=len(s),cells=len(p),local_checks=local,seam_receipts=seams,monolithic=refm is not None))
    _,A,B=next(fixtures())
    for bad in (replace(B,name=A.name),replace(B,origin=(B.origin[0]+1,B.origin[1])),replace(B,origin=(B.origin[0],B.origin[1]+1)),replace(B,origin=A.origin),replace(B,origin=(F(B.origin[0]),B.origin[1]))):
        try:stitch(A,bad)
        except ValueError:rejections+=1
        else:raise AssertionError('bad adjacency')
    p=A.polygons();axis,line,lo,hi=0,A.bounds()[1],A.bounds()[2],A.bounds()[3]
    for direction,start,end in ((-1,lo,hi),(1,lo-1,hi),(1,lo,hi+1)):
        try:intervals(p,axis,line,start,end,direction)
        except ValueError:rejections+=1
        else:raise AssertionError('bad support')
    overlap=p|replace(A,name='C',origin=(A.origin[0],A.origin[1]-A.side)).polygons()
    try:intervals(overlap,axis,line,lo,hi,1)
    except ValueError:rejections+=1
    else:raise AssertionError('overlapping seam accepted')
    return dict(scope='independent rectangular patches, assembled synchronous fixed bed',cases=rows,monolithic_geometries=mono,physical_trajectories=len(rows)*3,partition_steps=steps,partition_global_checks=checks,rejections=rejections,formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

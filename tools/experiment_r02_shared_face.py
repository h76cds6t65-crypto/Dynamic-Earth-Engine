import json
from dataclasses import replace
from fractions import Fraction as F
from src.mixed_exchange_candidate import multistrip_geometry
from src.e018_subcycle import extensive,subcycle_bed,hydro
from src.r02_shared_face import prepare,advance_partitioned,audit_partitions
from tools.experiment_m0r267_e018 import MASKS

DT=F(1,4000)


def fixtures():
    for mask in MASKS:
        m=multistrip_geometry(2,3,500,mask)
        rc=tuple((int(k.split('c')[0][1:]),int(k.split('c')[1].split('/')[0])) for k in m.keys)
        for kind in ('rest','moving','dry','reverse'):
            z=tuple(F(0) if kind=='dry' else F(i%4,128) for i in range(len(rc)))
            u=tuple((float(F(0) if kind=='dry' and c>=1 else F(1,4)-v),.012 if kind=='moving' else -.012 if kind=='reverse' else 0.,0.) for (r,c),v in zip(rc,z))
            x=extensive(m,u,tuple(F(h)*F(a)*(i%3+1) for i,((h,_,_),a) in enumerate(zip(u,m.areas))))
            yield mask,kind,m,x,z,rc


def science():
    rows=[];rejections=0;checked=False
    for mask,kind,m,x,z,rc in fixtures():
        ref=subcycle_bed(m,x,DT,8,z,ratio=1)
        for axis in (0,1):
            plan=prepare(m,tuple('A' if v[axis]==0 else 'B' for v in rc))
            result=advance_partitioned(m,x,DT,8,z,plan);assert result==ref
            assert result==advance_partitioned(m,x,DT,8,z,plan,indexed=False)
            stats=audit_partitions(m,result[1],plan)
            if not checked:
                for bad in (replace(plan,topology='bad'),replace(plan,groups=plan.groups[:-1]),replace(plan,owners=('A',)*len(x))):
                    try:advance_partitioned(m,x,DT,8,z,bad)
                    except ValueError:rejections+=1
                    else:raise AssertionError('bad plan')
                a,b,rs,p,cfl=result[1][0];rs=list(rs);k=next(k for k,(i,j,_,_) in enumerate(rs) if j is not None and plan.owners[i]!=plan.owners[j]);i,j,l,r=rs[k];rs[k]=(i,j,l[:3]+(l[3]+1,),r[:3]+(r[3]+1,))
                try:audit_partitions(m,((a,b,tuple(rs),p,cfl),)+result[1][1:],plan)
                except ValueError:rejections+=1
                else:raise AssertionError('tampered seam')
                checked=True
            rows.append(dict(mask=sorted(mask),kind=kind,axis=axis,**stats,max_cfl=max(v[-1] for v in result[1]),wet_after=sum(v[0]>0 for v in result[0])))
    return dict(scope='local partition schedule on same mesh, synchronous closed fixed bed',cases=rows,reference_steps=64,partition_steps=128,rejections=rejections,formal='NOT_RUN')


if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

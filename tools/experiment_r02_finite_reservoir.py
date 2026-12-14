import json
from fractions import Fraction as F
from dataclasses import replace
from src.r02_finite_reservoir import Reservoir,Domain,advance_pool,reaudit,settle
from src.r02_nonflat_feedback import advance_open,bed_geometry
from src.e018_subcycle import extensive,subcycle_open
from tools.experiment_r02_open_morph import fixtures,DT


def fixture(kind):
    ds=[]
    for i,(_,_,m,_,b,_,d,z,maps) in enumerate(q for q in fixtures() if q[1]=='reverse'):
        stage={'opposite':(F(1,8),F(3,8)), 'import':(F(1,8),)*2,'export':(F(3,8),)*2,'empty':(F(3,8),)*2,'overdraw':(F(1,8),)*2}[kind][i]
        h=tuple(max(F(0),stage-v) for v in z)
        x=extensive(m,tuple((float(v),0.,0.) for v in h),tuple(2*v*F(a) for v,a in zip(h,m.areas)))
        p=tuple(g[1] for g in bed_geometry(m,b,d));ds.append(Domain(str(i),m,x,b,p,d,tuple(maps[0])))
    area=F(1,5000) if kind=='overdraw' else F(1,10)
    water=F(0) if kind=='empty' else area/4
    return Reservoir(water,3*water,area,F(0)),tuple(ds)


def science():
    cases=[];windows=checks=0;rejects=0
    for kind in ('opposite','import','export','empty'):
        p,ds=fixture(kind);initial=p;rows=[];changed=None
        for k in range(2):
            result=advance_pool(p,ds,DT);new,updated,rs,net,gross,reaction=result
            assert result==advance_pool(p,ds[::-1],DT)
            assert (net,gross)==reaudit(p,ds,rs)
            if k:
                changed=[]
                for d,r in zip(ds,rs):
                    old_map={f:(initial.datum+initial.water/initial.area,c) for f,(_,c) in p.boundary(d.faces).items()}
                    _,old=subcycle_open(d.mesh,d.x,DT,2,r[6],old_map)
                    changed.append(tuple(q[2] for q in old)!=tuple(q[2] for q in r[3]))
            rows.append(dict(stage=float(p.datum+p.water/p.area),concentration=float(p.sediment/p.water) if p.water else 0.,water_after=float(new.water),sediment_after=float(new.sediment),gross=list(map(float,gross)),net=list(map(float,net)),reaction=list(map(float,reaction)),domain_gross=[list(map(float,r[-1])) for r in rs]))
            p,ds=new,updated;windows+=1;checks+=sum(r[10] for r in rs)
        cases.append(dict(kind=kind,rows=rows,old_stage_changed=changed))
    p,ds=fixture('overdraw');individual=[advance_pool(p,(d,),DT)[4][0] for d in ds]
    assert max(individual)<=p.water<sum(individual)
    before=p,ds
    try:advance_pool(p,ds,DT)
    except ValueError as e:assert str(e)=='shared reservoir opening donor budget';rejects+=1
    else:raise AssertionError('aggregate overspend')
    assert before==(p,ds)
    for bad in ((ds[0],ds[0]),(replace(ds[0],faces=ds[0].faces*2),),()):
        try:advance_pool(p,bad,DT)
        except ValueError:rejects+=1
        else:raise AssertionError('invalid domain')
    for values in ((F(-1),F(0),F(1),F(0)),(F(0),F(1),F(1),F(0)),(F(1),F(0),F(0),F(0))):
        try:Reservoir(*values)
        except ValueError:rejects+=1
        else:raise AssertionError('invalid pool')
    # Gross exports exceed opening stock even though net withdrawal is zero.
    try:settle(Reservoir(F(1),F(2),F(1),F(0)),(F(0),)*4,(F(2),F(2),F(4),F(4)))
    except ValueError as e:assert str(e)=='shared reservoir opening donor budget';rejects+=1
    else:raise AssertionError('incoming credit accepted')
    try:settle(p,(F(0),)*4,(F(1),F(0),F(0),F(0)))
    except ValueError as e:assert str(e)=='signed budget';rejects+=1
    else:raise AssertionError('inconsistent gross accepted')
    return dict(scope='finite well-mixed prescribed-stage reservoir; no external PDE',cases=cases,batches=windows,domain_windows=windows*2,microsteps=windows*4,local_checks=checks,global_checks=windows*4,rejections=rejects,aggregate_overspend=dict(opening_water=float(p.water),individual_requests=list(map(float,individual))),formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

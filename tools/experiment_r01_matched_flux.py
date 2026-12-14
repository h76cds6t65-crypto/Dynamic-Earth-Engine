import json
from dataclasses import replace
from fractions import Fraction as F
from src.e018_subcycle import extensive,subcycle_exact
from src.r01_matched_flux import prepare,Run,compare,register
from tools.experiment_m0r267_e018 import MASKS,init


def science():
    cases=[]; rejects=steps=windows=opposite=reversals=fractional=0
    for mask in MASKS:
        s=prepare(2,3,500,mask);m=s.mesh
        assert s==prepare(2,3,500,mask,indexed=False)
        for kind in ('rest','pulse','moving'):
            u,z=init(m,kind);x=extensive(m,u,z);runs=[]
            for dt in (250000,125000,62500):
                _,log=subcycle_exact(m,x,F(dt,10**9),2000000//dt,ratio=2)
                runs.append(Run(s.topology,3,1000000,dt,x,log));steps+=len(log)
            a,b=compare(s,runs[0],runs[2],500000),compare(s,runs[1],runs[2],500000)
            assert tuple(row[0] for row in a)==tuple(row[0] for row in b)
            errors=[]
            for rows in (a,b):
                errors.append([float(sum(abs((r[d]-r[d+1])-(l[d]-l[d+1])) for _,l,r,*_ in rows)) for d in (0,2)])
                windows+=len(rows)
                for _,l,r,g,integer,debt in rows:
                    assert tuple(v.exact for v in g)==tuple(v*10**12 for v in (l[2],l[3],r[2],r[3]))
                    opposite+=(l[2]-l[3])*(r[2]-r[3])<0
                    reversals+=bool((l[2] and l[3]) or (r[2] and r[3]))
                    fractional+=bool(debt)
            cases.append(dict(mask=sorted(mask),kind=kind,low_error=errors[0],mid_error=errors[1],nonincreasing=[b<=a for a,b in zip(*errors)]))
            if not rejects:
                l,r=runs[0],runs[2];aa,bb,rs,p,c=r.log[0]
                i,j,v=rs[0];alter=((i,j,(v[0],v[1]+1,v[2],v[3])),)+rs[1:]
                for bad in (replace(r,topology='bad'),replace(r,epoch=4),replace(r,start=1),replace(r,initial=()),replace(r,log=r.log[:-1]),replace(r,log=((aa,bb,alter,p,c),)+r.log[1:])):
                    try:compare(s,l,bad,500000)
                    except ValueError:rejects+=1
                    else:raise AssertionError('invalid accepted')
    return dict(cases=cases,steps=steps,matched_strip_windows=windows,opposite_net_pairs=opposite,within_window_gross_both_directions=reversals,fractional_correction_pairs=fractional,rejections=rejects,formal='NOT_RUN',r02='NOT_ACTIVATED')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

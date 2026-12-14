import json
from fractions import Fraction as F
from src.r01_coupled_window import coupled,cap,aggregate,aggregate_fused
from src.r01_matched_flux import prepare,Run
from src.e018_subcycle import extensive,subcycle_exact
from tools.experiment_m0r267_e018 import MASKS,init


def science():
    assert cap(F(2),F(-4))==F(1,2) and cap(F(0),F(-4))==0 and cap(F(1),F(4))==1
    try:cap(F(-1),F(0))
    except ValueError:pass
    else:raise AssertionError('invalid baseline accepted')
    cases=[];steps=windows=selected=checks=uniform=0
    for mask in MASKS:
        s=prepare(2,3,500,mask);m=s.mesh
        for kind in ('rest','pulse','moving'):
            u,z=init(m,kind);x=extensive(m,u,z);genesis=x
            baseline,_=subcycle_exact(m,x,F(1,4000),8);truth,_=subcycle_exact(m,x,F(1,16000),32);steps+=40
            alphas=[];nselected=0;walls=[F(0)]*4;maxcfl=0.;worse=0
            for n in range(4):
                a,al=subcycle_exact(m,x,F(1,4000),2);b,bl=subcycle_exact(m,x,F(1,16000),8);steps+=10
                lo=Run(s.topology,1,n*500000,250000,x,al);hi=Run(s.topology,1,n*500000,62500,x,bl)
                assert all(aggregate(m,r)==aggregate_fused(m,r) for r in (lo,hi))
                x,rs,alpha,count=coupled(s,lo,hi,500000);alphas.append(float(alpha));selected+=count;nselected+=count;windows+=1
                maxcfl=max(maxcfl,max(q[-1] for q in al+bl))
                for d in range(4):
                    walls[d]+=sum(v[d] for i,j,v,_,_ in rs if j is None)
                    assert sum(v[d] for v in x)-sum(v[d] for v in genesis)+walls[d]==0;checks+=1
                if kind!='pulse':assert all(v[3]==2*v[0] for v in x);uniform+=1
                worse+=sum(abs(v[3]-w[3]) for v,w in zip(x,b))>sum(abs(v[3]-w[3]) for v,w in zip(a,b))
            l1=lambda q:[float(sum(abs(v[d]-w[d]) for v,w in zip(q,truth))) for d in range(4)]
            cases.append(dict(mask=sorted(mask),kind=kind,alphas=alphas,selected=nselected,baseline_l1=l1(baseline),candidate_l1=l1(x),stock_worse_windows=worse,max_cfl=maxcfl))
    return dict(cases=cases,physical_steps=steps,feedback_windows=windows,selected_strips=selected,exact_global_checks=checks,constant_tracer_windows=uniform,cap_controls=4,formal='NOT_RUN',r02='NOT_ACTIVATED')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))

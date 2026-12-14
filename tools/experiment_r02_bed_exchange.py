import json,sys
from fractions import Fraction as F
from src.r02_bed_exchange import advance,source
from src.r01_matched_flux import prepare
from src.e018_subcycle import extensive
from src.mixed_bed_candidate import Column
from src.mixed_morph_candidate import local_source
from tools.experiment_m0r267_e018 import MASKS,init


def controls():
    # Static local backward Euler, no erosion. Exact analytic discrete solution.
    c=Column(F(1),F(1,5),F(1),F(2),F(0),F(1600),F(0))
    dt=F(1,100);n=20;start=c
    for _ in range(n):c=local_source({'a':c},dt)[0]['a'].after
    assert c.suspended==start.suspended/(1+start.settling*dt/start.depth)**n
    assert c.bed+c.suspended==3
    # Thin bed and simultaneous settling, no borrowing deposited stock.
    m=prepare(2,3,500,MASKS[0]).mesh
    x=extensive(m,tuple((.2,.08,0.) for _ in m.keys),tuple(F(1) for _ in m.keys))
    bed=tuple(F(1,10**12) for _ in x);y,b,rec,_,_,_=source(m,x,bed,dt)
    assert all(r.eroded==v and r.deposited>0 for r,v in zip(rec.values(),bed))
    assert all(r.after.bed==r.deposited for r in rec.values())
    rejects=0
    for state,stock,t in ((x,bed,-dt),(x,(-F(1),)+bed[1:],dt),(tuple((v[0]/100,v[1],v[2],v[3]) for v in x),bed,dt)):
        try:source(m,state,stock,t)
        except ValueError:rejects+=1
        else:raise AssertionError('invalid accepted')
    return dict(discrete_settling_steps=n,discrete_settling_error_kg=0,thin_bed_cells=len(x),rejections=rejects)


def science(duration=F(1,250)):
    rows=[];steps=windows=local=erosions=deposits=caps=checks=0
    for mask in MASKS:
        m=prepare(2,3,500,mask).mesh
        for kind in ('rest','pulse','strong','thin'):
            u,s=init(m,kind if kind in ('rest','pulse') else 'moving')
            if kind in ('strong','thin'):
                u=tuple((.2+.02*(i%3),.08,.03*(-1)**i) for i in range(len(m.keys)))
                s=tuple(F(w[0])*F(a)*(i%3+1) for i,(w,a) in enumerate(zip(u,m.areas)))
            initial=extensive(m,u,s);initialbed=tuple(F(1,10**10) if kind=='thin' else F(a)*2 for a in m.areas)
            ends=[];summaries=[]
            for dt in (F(1,4000),F(1,8000),F(1,16000)):
                x=initial;b=initialbed;walls=[F(0)]*3;er=F(0);dep=F(0);maxheight=F(0);cfl=0.;n=int(duration/(2*dt))
                for _ in range(n):
                    old=x;oldbed=b
                    y,b,log,rec,dec,counts,unsafe=advance(m,x,b,dt)
                    # Reuse exact output for feedback, never a float restart.
                    x=y;windows+=1;steps+=2;cfl=max(cfl,max(q[-1] for q in log))
                    assert not unsafe and all(d.status=='SUPPORTED' for d in dec.values())
                    for k,r in rec.items():
                        local+=1;erosions+=bool(r.eroded);deposits+=bool(r.deposited);caps+=bool(r.eroded and r.eroded==r.before.bed)
                        er+=r.eroded;dep+=r.deposited;maxheight=max(maxheight,abs(r.height_after-r.height_before))
                    for d in range(3):
                        walls[d]+=sum(v[d] for _,_,rs,_,_ in log for i,j,v in rs if j is None)
                        assert sum(v[d] for v in x)-sum(v[d] for v in initial)+walls[d]==0;checks+=1
                    assert sum(v[3] for v in x)+sum(b)==sum(v[3] for v in initial)+sum(initialbed);checks+=1
                    if kind=='rest':assert all(not r.eroded for r in rec.values())
                ends.append((x,b));summaries.append(dict(dt_ns=int(dt*10**9),windows=n,eroded_kg=float(er),deposited_kg=float(dep),max_single_height_change_m=float(maxheight),max_cfl=cfl,max_suspended_denominator_bits=max(v[3].denominator.bit_length() for v in x)))
            ref,rb=ends[-1];errors=[[float(sum(abs(v[3]-w[3]) for v,w in zip(x,ref))),float(sum(abs(v-w) for v,w in zip(b,rb)))] for x,b in ends[:-1]]
            rows.append(dict(mask=sorted(mask),kind=kind,runs=summaries,errors_kg=errors,nonincreasing=[errors[1][d]<=errors[0][d] for d in range(2)]))
    return dict(duration_ns=int(duration*10**9),cases=rows,physical_steps=steps,source_windows=windows,local_exchanges=local,nonzero_erosions=erosions,nonzero_depositions=deposits,bed_exhaustion_events=caps,global_checks=checks,formal='NOT_RUN',r02='ISOLATED_RESEARCH_ONLY',**controls())

if __name__=='__main__':print(json.dumps(science(F(1,1000) if "--short" in sys.argv else F(1,250)),sort_keys=True))

import json,random
from math import fsum,hypot
from src.swe_film_candidate import advance,regime
from src.swe_2d_candidate import step,speeds
from src.swe_stage_retry import retry_pair


def experiment():
    rows=[]; nu=1e-6; g=9.81
    for h in (.0001,.0005,.001):
        for name,slope,u in [('rest',(0.,0.),(0.,0.)),('decay',(0.,0.),(1e-6,-2e-6)),('slope',(.0001,.0002),(0.,0.)),('steady',(.0001,.0002),tuple(g*s*h*h/(3*nu) for s in (.0001,.0002)))]:
            state=(h,*(h*v for v in u)); dt=10*h*h/(3*nu)
            out,r=advance(state,slope,nu,1.,dt,smooth=True,front=False)
            ref=tuple(fsum(g*s/(2*nu)*(h*(2*(i+.5)*h/1000)-((i+.5)*h/1000)**2) for i in range(1000))*h/1000 for s in slope)
            eq=tuple(g*s*h**3/(3*nu) for s in slope)
            rows.append(dict(h=h,name=name,kind=r['kind'],initial=state,final=out,steady_q=eq,profile_error=max(abs(a-b) for a,b in zip(eq,ref)),**{k:v for k,v in r.items() if k!='kind'}))
    rng=random.Random(60); active=failed=accepted=0; max_c=max_res=0.; first=None
    for i in range(200):
        z=tuple(rng.uniform(0,.001) for _ in range(16)); u=tuple((h,h*rng.uniform(-.1,.1),h*rng.uniform(-.1,.1)) for h in (10**rng.uniform(-7,-2) for _ in range(16)))
        rate=max(speeds(v,g)[0] for v in u)+max(speeds(v,g)[1] for v in u); log=[]
        def stage(s,dt,a,cs): return step(4,4,z,s,1.,1.,dt,g,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=cs)
        try: v,imp,dt,a,low=retry_pair(u,.2/rate,stage,log)
        except (ArithmeticError,ValueError): failed+=1; continue
        accepted+=1; count=sum(x[1] for x in a); active+=count
        res=tuple(fsum(x[k] for x in v)-fsum(x[k] for x in u)-(imp[k-1] if k else 0.) for k in range(3))
        max_res=max(max_res,*map(abs,res)); max_c=max(max_c,*log[-1][2]);
        if count and first is None: first=dict(index=i,active=count,bed=z,initial=u,final=v,dt=dt,residual=res,stage_audit=a)
    ok=all(r['initial'][0]==r['final'][0] and r['loss']>=0 and abs(r['energy_residual'])<=1e-12 and max(map(abs,r['momentum_residual']))<=1e-12 and r['profile_error']<=1e-11 for r in rows)
    return dict(rows=rows,screen='PASS_BOUNDED' if ok else 'FAIL_BOUNDED',search=dict(seed=60,accepted=accepted,failed=failed,active_faces=active,max_c=max_c,max_residual=max_res,first_active=first,status='TRIGGERED_DIAGNOSTIC' if active else 'NOT_TRIGGERED'))

if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))

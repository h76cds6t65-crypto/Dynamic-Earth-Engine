import json,math,random,statistics,sys,time
from src.interior_heat_candidate import evolve


def fixture(n=16):
    r=[100+100*i/n for i in range(n+1)]
    return r,[10]*n,[1000]*n


def science():
    out=[]; errors=[]; rng=random.Random(134)
    for n in (8,16,32):
        r,k,c=fixture(n);m=[(a+b)/2 for a,b in zip(r,r[1:])];steady=[200+20000/x for x in m]
        a=(r,k,c,steady,[0]*n,[400,300],10,100);v=evolve(*a);assert v==evolve(*a,cached=True)
        assert max(abs(x-y) for x,y in zip(steady,v['steps'][-1]['temperature_k']))/400<=1e-12;out.append(v)
        t=[200+100*rng.random() for _ in m]
        for source in ([0]*n,[.01]*n):
            v=evolve(r,k,c,t,source,[None,None],10,100);out.append(v)
        # Analytic Dirichlet spherical diffusion eigenmode, constant material.
        t=[300+10000*math.sin(math.pi*(x-100)/100)/x for x in m];dt=1000/(n*n);steps=n*n//4
        v=evolve(r,k,c,t,[0]*n,[300,300],dt,steps);out.append(v)
        exact=[300+(x-300)*math.exp(-.01*(math.pi/100)**2*dt*steps) for x in t]
        errors.append(max(abs(x-y) for x,y in zip(v['steps'][-1]['temperature_k'],exact)))
    assert errors[2]<.25*errors[0] and errors[0]>errors[1]>errors[2],errors
    residual=max(abs(s['residual_j'])/v['initial_j'] for v in out for s in v['steps']);total=max(abs(v['residual_j'])/v['initial_j'] for v in out)
    assert max(residual,total)<=1e-12
    return dict(cases=out,transient_error_k=errors,max_step_relative_residual=residual,max_cumulative_relative_residual=total)


def cost():
    r,k,c=fixture(64);a=(r,k,c,[300]*64,[.01]*64,[400,300],5,80);assert evolve(*a,cached=False)==evolve(*a,cached=True);rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(12):evolve(*a,cached=mode)
            row[str(mode)]=time.perf_counter_ns()-t
        rows.append(row)
    ratios=[r['True']/r['False'] for r in rows];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(rows=rows,median_ratio=med,faster_pairs=wins,adopt=med<=.9 and wins>=4)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))

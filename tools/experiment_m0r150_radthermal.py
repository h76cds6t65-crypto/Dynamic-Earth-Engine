import json, random, time, statistics, sys
from dataclasses import asdict
from decimal import Decimal as D, localcontext
from src.radiation_candidate import Column
from src.radiation_thermal_candidate import Support,State,Forcing,step

def fixture(rng):
    return State(Support('synthetic','fixed','cell','seconds',rng.randrange(1,100000)),0,0,rng.uniform(270,310),10**rng.uniform(6,9)),Column(tuple(rng.uniform(0,3) for _ in range(rng.randrange(17))),rng.random()),[(rng.randrange(1,86401),rng.uniform(0,1400)) for _ in range(4)]

def trajectory(a,prepared=False):
    s,c,windows=a; o=c.prepare() if prepared else c; rows=[]
    for dt,q in windows:
        f=Forcing(s.support,s.version,s.tick_s,s.tick_s+dt,q);n,r=step(s,f,o);rows.append((s,f,n,r));s=n
    return rows

def check(a):
    rows=trajectory(a);assert rows==trajectory(a,True);err=[0.,0.,0.,0.]
    with localcontext() as ctx:
        ctx.prec=60
        c=a[1];depth=sum(map(D,c.depths),D(0));albedo=D(c.albedo)
        for s,f,n,r in rows:
            dt=D(f.end_s-f.start_s);e=D(f.incident_w_m2)*dt;trans=(-depth).exp();surf=e*trans*(1-albedo);escape=e*trans*trans*albedo;atm=e-surf-escape
            q=surf/dt;t=D(s.temperature_k);cap=D(s.capacity);eq=D(288)+(q-240)/2;x=2*dt/cap;end=eq+(t-eq)*(-x).exp();out=surf-cap*(end-t)
            vals=[abs(n.temperature_k-float(end)),max(abs(r[k]-float(v))/max(1.,float(e)) for k,v in [('surface_j_m2',surf),('escaped_j_m2',escape),('atmosphere_j_m2',atm)]),abs(r['thermal']['outgoing_j_m2']-float(out)),abs(r['open_residual_j_m2'])]
            assert all(v<=l for v,l in zip(vals,(2e-12,2e-14,1e-4,1e-4))),vals
            err=[max(x,y) for x,y in zip(err,vals)]
    return [dict(start=asdict(s),forcing=asdict(f),end=asdict(n),receipt=r) for s,f,n,r in rows],err

def science():
    rng=random.Random(150);args=[fixture(rng) for _ in range(200)];s=State(Support('synthetic','fixed','cell','seconds',1),0,0,288.,1e7)
    args.extend([(s,Column((1.,),.4),[(3600,0)]),(s,Column((),0),[(3600,240)]),(s,Column((),1),[(3600,1000)])]);rows=[];mx=[0.]*4
    for a in args:
        r,e=check(a);rows.append(r);mx=[max(x,y) for x,y in zip(mx,e)]
    return dict(cases=len(rows),windows=sum(map(len,rows)),max_errors=mx,rows=rows)

def cost():
    rng=random.Random(151);a=fixture(rng);a=(a[0],Column((.02,)*64,.3),[(60,300)]*32);ref=trajectory(a);pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(30):assert trajectory(a,mode)==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,windows_per_side=960,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

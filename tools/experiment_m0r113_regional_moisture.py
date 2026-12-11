import json,random,sys,time,statistics
from fractions import Fraction as F
from src.regional_moisture_candidate import step, CPV,CPL
from src.moisture_condensation_candidate import NG,L,T0
from tools.experiment_m0r112_moisture import reference as decimal_root

def reference(p,l,links,start,end,r):
    stocks={('v',k):v[0] for k,v in p.items()}|{('c',k):v[1] for k,v in p.items()}|{('l',k):v[0] for k,v in l.items()}
    heat={k:F(0) for k in p}; lh={k:F(0) for k in l}; energies={}
    for id,a,b,m in links:
        stocks['v',a]-=m;stocks['v',b]+=m
        h=F(CPV)*F(p[a][3]-T0)*m/NG; heat[a]-=h;heat[b]+=h;energies['v:'+id]=(h,F(L)*m/NG)
    for k,v in p.items():
        m=v[1]*(end-start)//v[7]; target=v[6]
        stocks['c',k]-=m;stocks['l',target]+=m
        h=F(CPL)*F(v[3]-T0)*m/NG;heat[k]-=h;lh[target]+=h;energies['r:'+k]=(h,F(0))
    assert all(r['exchange']['after_ng'][a+':'+k]==m for (a,k),m in stocks.items())
    e=max((abs(float(energies[k][i])-v) for k,*vs in r['energy_transfers'] for i,v in enumerate(vs)),default=0)
    t=max(abs(r['adjustment'][k]['start_k']-float(F(v[3])+heat[k]/F(v[5]))) for k,v in p.items())
    for k,v in l.items():
        assert abs(r['land'][k][1]-float(F(v[1])+lh[k]))<=1e-7
    for k,v in p.items():
        a=r['adjustment'][k]; assert a['vapor_after_ng']+a['cloud_after_ng']==stocks['v',k]+stocks['c',k]
        assert a['condensed_ng']==stocks['v',k]-a['vapor_after_ng']
        q=decimal_root((stocks['v',k],stocks['c',k],v[2],a['start_k'],v[4],v[5],end))
        assert abs(a['condensed_ng']-q)<=1
    assert e<=1e-7 and t<=1e-9
    return e,t

def fixture(rng,n=4):
    p={str(k):(rng.randrange(0,20_000_000_001),rng.randrange(0,5_000_000_001),NG,rng.uniform(280,300),100000,2500,'soil'+str(k%2),4_000_000_000) for k in range(n)}
    l={'soil0':(0,0.),'soil1':(0,0.)}; links=[(str(k),str(k),str((k+1)%n),p[str(k)][0]//10) for k in range(n)]
    return p,l,links,0,1_000_000_000

def science():
    rng=random.Random(113); rows=[]
    for i in range(200):
        args=fixture(rng); r=step(*args); e,t=reference(*args,r)
        assert r==step(args[0],args[1],list(reversed(args[2])),args[3],args[4],cached=True)
        rows.append(dict(reference_energy_error_j=e,reference_t_error_k=t,result=r))
    p={'a':(20_000_000_000,0,NG,280.,100000,2000.,'soil',2_000_000_000)}; land={'soil':(0,0.)}
    r1=step(p,land,[],0,1_000_000_000); r2=step(r1['parcels'],r1['land'],[],1_000_000_000,2_000_000_000)
    assert r1['land']['soil'][0]==0 and r1['adjustment']['a']['condensed_ng']>0
    assert r2['land']['soil'][0]==r1['parcels']['a'][1]//2
    reference(p,land,[],0,1_000_000_000,r1); reference(r1['parcels'],r1['land'],[],1_000_000_000,2_000_000_000,r2)
    # No condensation: cloud recurrence with exact floor at every step.
    p0={'a':(0,8*NG//1000,NG,300.,100000,2500.,'soil',4_000_000_000)}; l0={'soil':(0,0.)}; q=p0['a'][1]; initial=q; trace=[]
    for i in range(16):
        rr=step(p0,l0,[],i*10**9,(i+1)*10**9); q-=q//4
        assert rr['parcels']['a'][1]==q and rr['land']['soil'][0]==initial-q
        reference(p0,l0,[],i*10**9,(i+1)*10**9,rr); trace.append(rr); p0,l0=rr['parcels'],rr['land']
    return dict(seeded=rows,delay=[r1,r2],settling=trace,max_energy_residual_j=max(abs(x['result']['energy_residual_j']) for x in rows),max_reference_energy_error_j=max(x['reference_energy_error_j'] for x in rows),max_reference_t_error_k=max(x['reference_t_error_k'] for x in rows))

def cost():
    args=fixture(random.Random(113),128); times=[]
    for i in range(5):
        row={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns()
            for _ in range(5): r=step(*args,cached=cached)
            row[str(cached)]=time.perf_counter_ns()-start
            assert r==step(*args,cached=not cached)
        times.append(row)
    ratios=[r['True']/r['False'] for r in times]
    return dict(samples_ns=times,median_ratio=statistics.median(ratios),faster=sum(x<1 for x in ratios))
if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

import json,random,statistics,sys,time
from fractions import Fraction as F
from src.m0 import digest
from src.moisture_water_interface import step
from tools.experiment_m0r112_moisture import reference

N=10**12;S=10**9

def forcing(s,dt=S,rate=0,budget=0,donor=280.):
    return dict(support=s['support'],version=s['version'],start=s['tick'],end=s['tick']+dt,state_pin=digest(s),evap_rate=rate,energy_nj=budget,donor_k=donor)

def fixture(r):
    dry=100*N;v=r.randrange(dry//50);cloud=r.randrange(2*N);m=r.randrange(3*N);cap=2;n=r.randrange(7*N)
    s=dict(support=['synthetic','local','column','ns',100],version=0,tick=0,parcel=[v,cloud,dry,r.uniform(278,300),100000,250000.,4*S],surface=[m,2e7],tracer=[min(n,m*cap),max(0,n-m*cap)],cap=cap)
    return s,forcing(s,r.choice([S,S//2]),r.randrange(N),r.randrange(10**15))

def check(s,f):
    a=step(s,f,integer=False);assert a==step(s,f,integer=True)
    v,w,d,t,p,c,tau=s['parcel'];m,h=s['surface'];dt=f['end']-f['start'];rain=int(F(w*dt,tau));evap=min(int(F(f['evap_rate']*dt,S)),m,f['energy_nj']//2500)
    rh=F(4180)*F(t-273.15)*rain/N;eh=F(1850)*F(f['donor_k']-273.15)*evap/N
    mid=float(F(t)-rh/F(c));q=reference((v,w-rain,d,mid,p,c,f['end']));got=a['regional']['adjustment']['air']['condensed_ng'];assert abs(got-q)<=1
    expected_t=float(F(t)-rh/F(c)+F(2500000)*got/(N*F(c))+eh/F(c));expected_h=float(F(h)+rh-eh)
    n=a['state'];assert a['rain_ng']==rain and a['evap_ng']==evap and n['parcel'][:2]==[v-got+evap,w-rain+got] and n['surface'][0]==m+rain-evap
    assert abs(n['parcel'][3]-expected_t)<=1e-8 and abs(n['surface'][1]-expected_h)<=1e-7
    total=sum(s['tracer']);diss=min(total,(m+rain-evap)*s['cap']);assert n['tracer']==[diss,total-diss]
    assert a['external_latent_used_nj']==evap*2500 and a['water_residual_ng']==0 and abs(a['energy_residual_j'])<=1e-4
    return a

def explicit():
    s=dict(support=['synthetic','local','column','ns',100],version=0,tick=0,parcel=[0,10*N,100*N,300.,100000,250000.,S],surface=[3*N,2e7],tracer=[6*N,2*N],cap=2)
    return s,forcing(s,rate=3*N,budget=3*N*2500)

def science():
    r=random.Random(151);rows=[]
    def add(s,f):
        a=check(s,f);rows.append(dict(inputs=[s,f],result=a));return a
    for _ in range(200):add(*fixture(r))
    s,f=explicit();a=add(s,f);assert a['state']['surface'][0]-s['surface'][0]==7*N
    add(s,forcing(s,rate=3*N,budget=0))
    s=dict(s,parcel=[2*N,0,100*N,280.,100000,250000.,S],surface=[0,2e7],tracer=[0,8*N]);a=add(s,forcing(s,rate=N,budget=N*2500));assert a['rain_ng']==a['evap_ng']==0 and a['regional']['adjustment']['air']['condensed_ng']>0
    s=a['state'];a=add(s,forcing(s,rate=N,budget=N*2500));assert a['rain_ng']>0 and a['evap_ng']==0
    s,f=explicit();s=dict(s,parcel=[0,0,100*N,300.,100000,250000.,S]);f=forcing(s,rate=N,budget=N*2500,donor=273.15);whole=add(s,f)['state'];half=add(s,forcing(s,S//2,N,N*2500//2,273.15))['state'];half=add(half,forcing(half,S//2,N,N*2500//2,273.15))['state'];assert all(whole[k]==half[k] for k in ('parcel','surface','tracer','tick'))
    return dict(cases=len(rows),max_energy_residual_j=max(abs(x['result']['energy_residual_j']) for x in rows),rows=rows)

def cost():
    r=random.Random(152);args=[fixture(r) for _ in range(40)];ref=[step(*a,integer=False) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(10):assert [step(*a,integer=mode) for a in args]==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,calls_per_side=400,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

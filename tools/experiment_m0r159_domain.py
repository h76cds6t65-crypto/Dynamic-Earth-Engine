import copy,json,random,statistics,time,sys
from src.local_domain_candidate import Domain,Contract,packet,query,ALIASES,WATER
from src.m0 import digest
from src.moisture_water_interface import step as air_step
from src.soil_aquifer_interface import step as soil_step
from src.nutrient_biomass_candidate import step as bio_step
from tools.experiment_m0r156_biomass import fixture as bio_fixture,repin
from tools.experiment_m0r151_moisture_interface import forcing as air_forcing
from tools.experiment_m0r153_soil_aquifer import forcing as soil_forcing
from src.solute_candidate import LAND
D=Domain('m159','local','column','genesis',100)
C=Contract(D)
PATHS=tuple('water/'+k for k in WATER)+tuple(p for p,k in ALIASES)
def fixture(r=None):
    w=dict(vapor=0,cloud=10**10,surface=3*10**10,soil=4200,A=10000,B=10000,pumped=0)
    if r:w={k:r.randrange(0,10000) for k in w}
    b,f=bio_fixture(); b={k:b[k] for k in ('nutrient','carbon_pmol','other_ng','cohorts')}
    for el in ('N','P'):
        for k in LAND:
            n=sum(b['nutrient'][el][k]);d=min(n,w.get(k,0)*20);b['nutrient'][el][k]=[d,n-d]
    return dict(domain=D.identity,version=0,tick=0,water=w,air=[100*10**12,300.,100000,250000.,10**9],land=dict(heat=2e7,tracer=[0,0],cap=2),column=dict(config=[100,10**8,400000,0,0,[10**10,10**10],[0,0],[0,1,1],[10**15,10**15]],event=None,cumulative=0),biomass=b)
def check(s):
    pin=digest(s);p=packet(C,s);a=query(C,s,p,PATHS);assert a==query(C,s,p,PATHS,indexed=True)
    w=s['water'];v=p['views'];x=v['M151'];y=v['M153'];z=v['M156'];expected=[w[k] for k in WATER]+[x['parcel'][0],x['parcel'][1],x['surface'][0],y['stocks']['surface'],y['stocks']['soil'],y['stocks']['A'],y['stocks']['B'],y['stocks']['pumped'],z['water']['vapor'],z['water']['cloud'],z['water']['surface'],z['water']['soil']]
    assert [r[3] for r in a['rows']]==expected and a['water_total_ng']==x['parcel'][0]+x['parcel'][1]+sum(y['stocks'].values())
    # Independent hypothetical calls, never merge receipts or advance canonical state.
    aa=air_step(x,air_forcing(x));ss=soil_step(y,soil_forcing(y));_,f=bio_fixture();f.update(world=z['world'],support=z['support'],soil_capacity=4*10**9);f['growth']={k:dict(request=0,capacity=10) for k in z['cohorts']};repin(z,f);bb=bio_step(z,f)
    assert aa['water_residual_ng']==0 and ss['receipt']['residual_ng']==0 and all(n==0 for n in bb['residual'].values()) and digest(s)==pin
    return dict(pin=pin,water_total=a['water_total_ng'],views=p['pins'],native_receipts=[digest(q) for q in (aa,ss,bb)])
def science():
    r=random.Random(159);return [check(fixture())]+[check(fixture(r)) for _ in range(200)]
def cost():
    s=fixture();p=packet(C,s);ref=query(C,s,p,PATHS);pairs=[]
    for i in range(5):
        t={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns()
            for _ in range(200):assert query(C,s,p,PATHS,indexed=mode)==ref
            t[str(mode)]=time.perf_counter_ns()-start
        pairs.append(t)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=200,median_ratio=m,faster=n,adopt=m<=.95 and n>=4)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))

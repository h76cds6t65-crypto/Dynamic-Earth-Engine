import json,random,statistics,time,sys,copy
from src.m0 import digest
from src.local_domain_candidate import WATER,packet
from src.staged_water_candidate import step
from src.natural import NS
from src.moisture_condensation_candidate import T0
from src.solute_candidate import LAND
from tools.experiment_m0r159_domain import C,fixture as domain_fixture
from tools.experiment_m0r151_moisture_interface import check as air_reference
from tools.experiment_m0r153_soil_aquifer import check as soil_reference

def fixture(r=None):
    s=domain_fixture();s['air'][1]=T0;s['land']['heat']=0;s['column']['config'][7]=[0,1,1]
    for p in s['biomass']['nutrient'].values():
        for k in LAND:p[k]=[0,0]
    area,depth,p=s['column']['config'][:3];df=p//2
    s['column']['config'][3:5]=[0,10000];s['water'].update(vapor=0,cloud=1000000,surface=0,A=100,B=200,pumped=0)
    if r:
        df=r.randrange(p+1);s['water'].update(vapor=r.randrange(10**9),cloud=r.randrange(10**9),surface=r.randrange(10**9));s['column']['config'][3:5]=[r.randrange(100000),r.randrange(100000)]
    s['water']['soil']=area*depth*p//10**6-area*depth*df//10**6
    return s,df

def forcing(s,df,air=NS,soil=NS,rate=0,budget=0):
    return dict(domain=s['domain'],version=s['version'],start=s['tick'],air_end=s['tick']+air,end=s['tick']+air+soil,pin=digest(s),evap_rate=rate,energy_nj=budget,donor_k=T0,deficit=df)

def check(s,f):
    before=copy.deepcopy((s,f));a=step(C,s,f);assert (s,f)==before
    mid=a['intermediate'];out=a['state'];ar,br=[z['receipt'] for z in a['stages']]
    # Existing independent high-precision oracles, on the actual native stage inputs.
    assert ar==air_reference(packet(C,s)['views']['M151'],a['stages'][0]['forcing'])
    assert br==soil_reference(packet(C,mid)['views']['M153'],a['stages'][1]['forcing'])
    old=s['water'];rain=ar['rain_ng'];evap=ar['evap_ng'];cond=ar['regional']['adjustment']['air']['condensed_ng'];q=br['ponded']['accepted_ng']
    expected=dict(old);expected.update(vapor=old['vapor']-cond+evap,cloud=old['cloud']-rain+cond,surface=old['surface']+rain-evap)
    assert mid['water']==expected and evap<=old['surface']
    expected['surface']-=q;expected['soil']+=q
    assert out['water']==expected and min(expected.values())>=0 and sum(expected.values())==sum(old.values()) and a['water_residual_ng']==0
    assert out['column']['cumulative']==s['column']['cumulative']+q and out['biomass']==s['biomass'] and out['air']==mid['air'] and out['land']==mid['land']
    assert (mid['tick'],out['tick'],mid['version'],out['version'])==(f['air_end'],f['end'],s['version']+1,s['version']+2)
    assert [a[x+'_pin'] for x in ('start','mid','end')]==[digest(x) for x in (s,mid,out)]
    assert step(C,s,f,minimal=True)==a
    return a

def science():
    rows=[];r=random.Random(160)
    def add(s,f,label):
        a=check(s,f);rows.append(dict(label=label,inputs=copy.deepcopy([s,f]),result=a));return a
    for _ in range(200):
        s,df=fixture(r);add(s,forcing(s,df,r.choice([NS,NS//2]),r.choice([NS,NS//2]),r.randrange(10**9),r.randrange(10**12)),'seeded')
    s,df=fixture();a=add(s,forcing(s,df,rate=10**9,budget=10**13),'pulse-next-window');assert a['stages'][0]['receipt']['evap_ng']==0 and a['stages'][1]['receipt']['ponded']['accepted_ng']>0
    s,df=fixture();s['water']['cloud']=0;a=add(s,forcing(s,df),'dry');assert a['state']['water']==s['water']
    s,df=fixture();s['water']['soil']=s['column']['config'][0]*s['column']['config'][1]*s['column']['config'][2]//10**6;a=add(s,forcing(s,0),'saturated');assert a['state']['water']['soil']==s['water']['soil']
    s,df=fixture();s['water']['surface']=10**7;a=add(s,forcing(s,df,rate=10**7,budget=0),'zero-energy');assert a['stages'][0]['receipt']['evap_ng']==0
    s,df=fixture();s['water'].update(vapor=2*10**12,cloud=0,surface=0);a=add(s,forcing(s,df),'condensation');assert a['stages'][0]['receipt']['regional']['adjustment']['air']['condensed_ng']>0 and a['state']['water']['surface']==0
    s,df=fixture();s['water'].update(cloud=0,surface=10**8);a=add(s,forcing(s,df),'constant-whole');b=add(s,forcing(s,df,NS//2,NS//2),'constant-half1');d=add(b['state'],forcing(b['state'],df,NS//2,NS//2),'constant-half2');assert a['state']['water']==d['state']['water'] and a['state']['tick']==d['state']['tick'] and a['state']['column']==d['state']['column']
    s,df=fixture();s['column']['config'][4]=10**6;a=add(s,forcing(s,df),'rain-whole');b=add(s,forcing(s,df,NS//2,NS//2),'rain-half1');d=add(b['state'],forcing(b['state'],df,NS//2,NS//2),'rain-half2');assert d['state']['water']['cloud']-a['state']['water']['cloud']==250000 and a['state']['water']['soil']-d['state']['water']['soil']==250000
    return dict(cases=len(rows),rain_cases=sum(x['result']['stages'][0]['receipt']['rain_ng']>0 for x in rows),evap_cases=sum(x['result']['stages'][0]['receipt']['evap_ng']>0 for x in rows),infiltration_cases=sum(x['result']['stages'][1]['receipt']['ponded']['accepted_ng']>0 for x in rows),max_air_energy_residual_j=max(abs(x['result']['stages'][0]['receipt']['energy_residual_j']) for x in rows),rows=rows)

def cost():
    r=random.Random(161);args=[]
    for _ in range(30):
        s,df=fixture(r);args.append((s,forcing(s,df,rate=r.randrange(10**9),budget=r.randrange(10**12))))
    ref=[step(C,*a) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns()
            for _ in range(5):assert [step(C,*a,minimal=mode) for a in args]==ref
            p[str(mode)]=time.perf_counter_ns()-start
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=150,median_ratio=m,faster=n,adopt=m<=.95 and n>=4)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

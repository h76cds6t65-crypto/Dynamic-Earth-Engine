import copy,json,random,statistics,sys,time
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
from src.m0 import digest
from src.natural import NS
from src.local_domain_candidate import Domain,Contract,packet
from src.radiation_candidate import Column
from src.staged_energy_candidate import step
from src.moisture_condensation_candidate import T0
from tools.experiment_m0r160_water import fixture as water_fixture
from tools.experiment_m0r151_moisture_interface import check as air_reference
C=Contract(Domain('m161','local','column','genesis',10**6))
def fixture():
    s,_=water_fixture();s['domain']=C.domain.identity;s['column']['config'][0]=10**6;s['water'].update(surface=10**9,cloud=0,vapor=0);s['land']['heat']=10000.;return s

def forcing(s,incident=1000.,rate=10**9,limit=10**15,capacity=1e6):
    t=s['tick'];return dict(domain=s['domain'],pin=digest(s),version=s['version'],start=t,radiation_end=t+NS,end=t+2*NS,capacity=capacity,incident=incident,evap_rate=rate,latent_limit_nj=limit)

def check(s,f,o):
    old=copy.deepcopy((s,f));a=step(C,s,f,o);assert (s,f)==old and a==step(C,s,f,o.prepare())
    m=a['intermediate'];n=a['state'];r=a['radiation'];ar=a['moisture'];assert ar==air_reference(packet(C,m)['views']['M151'],a['moisture_forcing'])
    with localcontext() as ctx:
        ctx.prec=60;cap=D(f['capacity']);h=D(s['land']['heat']);t=D(T0)+h/cap;incident=D(f['incident']);trans=(-sum(map(D,o.depths),D(0))).exp();surf=incident*trans*(1-D(o.albedo));escape=incident*trans*trans*D(o.albedo);eq=D(288)+(surf-240)/2;end=eq+(t-eq)*(-2/cap).exp();expected=h+cap*(end-t)
        assert abs(m['land']['heat']-float(expected))<=1e-4 and abs(r['escaped_j_m2']-float(escape))<=1e-9
    available=F(m['land']['heat'])*10**9;budget=min(f['latent_limit_nj'],int(available));evap=min(s['water']['surface'],f['evap_rate'],budget//2500);assert a['moisture_forcing']['energy_nj']==budget and ar['evap_ng']==evap and a['latent_debit_nj']==evap*2500
    assert abs(n['land']['heat']-(ar['state']['surface'][1]-evap*2500/1e9))<=1e-7
    assert n['column']==s['column'] and n['biomass']==s['biomass'] and sum(n['water'].values())==sum(s['water'].values()) and a['water_residual_ng']==0
    assert [a[k+'_pin'] for k in ('start','mid','end')]==[digest(x) for x in (s,m,n)]
    return a,abs(m['land']['heat']-float(expected))

def science():
    r=random.Random(161);rows=[]
    def add(s,f,o,label):
        a,e=check(s,f,o);rows.append(dict(label=label,input=[s,f,dict(depths=o.depths,albedo=o.albedo)],result=a,thermal_reference_error_j=e));return a
    for _ in range(200):
        s=fixture();s['land']['heat']=r.uniform(1000,1e6);s['water'].update(surface=r.randrange(10**9),cloud=r.randrange(10**9),vapor=r.randrange(10**9));add(s,forcing(s,r.uniform(0,1400),r.randrange(10**9),r.randrange(10**13),r.uniform(1e6,1e7)),Column(tuple(r.uniform(0,1) for _ in range(r.randrange(5))),r.random()),'seeded')
    s=fixture();a=add(s,forcing(s,incident=0),Column((),0),'dark');assert a['radiation']['incident_j_m2']==0 and a['latent_debit_nj']>0
    s=fixture();s['land']['heat']=0.;a=add(s,forcing(s,incident=240+2*(T0-288)),Column((),0),'zero available');assert a['latent_debit_nj']==0
    s=fixture();s['land']['heat']=300.;a=add(s,forcing(s,incident=0),Column((),0),'finite donor');assert 0<a['moisture']['evap_ng']<s['water']['surface']
    s=fixture();s['water']['surface']=0;a=add(s,forcing(s),Column((),0),'dry');assert a['latent_debit_nj']==0
    s=fixture();a=add(s,forcing(s,limit=0),Column((),0),'zero cap');assert a['latent_debit_nj']==0
    return dict(cases=len(rows),nonzero_latent=sum(x['result']['latent_debit_nj']>0 for x in rows),max_thermal_error_j=max(x['thermal_reference_error_j'] for x in rows),max_energy_residual_j=max(abs(x['result']['energy_residual_j']) for x in rows),rows=rows)
def cost():
    s=fixture();f=forcing(s);o=Column((.02,)*64,.3);ref=step(C,s,f,o);pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns();opt=o.prepare() if mode else o
            for _ in range(100):assert step(C,s,f,opt)==ref
            p[str(mode)]=time.perf_counter_ns()-start
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios);return dict(pairs_ns=pairs,median_ratio=m,faster=n,adopt=m<=.95 and n>=4,calls_per_side=100)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

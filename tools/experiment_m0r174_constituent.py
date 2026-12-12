"""Independent Fraction oracle, actual native land references and M162 routing."""
import copy,json,random,statistics,sys,time
from fractions import Fraction as F
from src.m0 import digest,Rejected
from src.natural import NS
from src.local_domain_candidate import Domain,Contract,packet
from src.staged_runoff_candidate import Binding,step as native
from src.staged_water_candidate import step as land_step
from tools.experiment_m0r160_water import forcing as land_force
from src.staged_constituent_candidate import declaration,step
from src.estuary_interface_candidate import FIELDS
from tools.experiment_m0r162_runoff import fixture as old_fixture,forcing
from tools.experiment_m0r151_moisture_interface import check as air_reference
from tools.experiment_m0r153_soil_aquifer import check as soil_reference

B=Binding(Contract(Domain('m174-new','local','column','genesis',100)),2*NS,'SEA_OUTLET')

def fixture(r=None,mode='seeded'):
    s,df=old_fixture(r,B);s['land']['domain']=B.land.domain.identity;s['land']['water']['vapor']=0
    if r:
        s['river_known']={k:(r.randrange(100000) if s['river']['mouth'] else 0) for k in FIELDS[1:]};s['river_known']['salt_ng']=0
        available=land_step(B.land,s['land'],land_force(s['land'],df))['state']['water']['surface'];q=r.randrange(available+1)
        dt=r.choice([NS//2,NS,2*NS]);m=(s['river']['inlet']+q)*dt//B.tau_ns;x=r.randrange(s['river']['mouth']+m+1)
    else:
        s['river'].update(inlet=20,mouth=100);s['river_known']={k:123 for k in FIELDS[1:]};s['river_known']['salt_ng']=0;q=0;dt=NS;x=55
        if mode=='zero':x=0
        if mode=='full':x=110
        if mode=='dry':s['river'].update(inlet=0,mouth=0);s['river_known']=dict.fromkeys(FIELDS[1:],0);x=0
        if mode=='one':s['river'].update(inlet=0,mouth=1);x=1
        if mode=='dilution':q=100;x=80
        if mode=='zero_components':s['river_known']=dict.fromkeys(FIELDS[1:],0)
        if mode=='dry_incoming':s['river']['mouth']=0;s['river_known']=dict.fromkeys(FIELDS[1:],0);x=10
    f=forcing(B,s,df,q,x,dt);d=declaration(B,s);return B,s,f,d,digest(d)


def check(args):
    b,s,f,d,p=args;saved=copy.deepcopy((s,f,d));a=step(*args);z=a['state'];ref=a['water_reference'];lr=ref['land_receipt'];ar,br=lr['stages'];assert ar['receipt']==air_reference(packet(b.land,s['land'])['views']['M151'],ar['forcing']);assert br['receipt']==soil_reference(packet(b.land,lr['intermediate'])['views']['M153'],br['forcing'])
    w=dict(s['land']['water']);rain=ar['receipt']['rain_ng'];infiltration=br['receipt']['ponded']['accepted_ng'];assert ar['receipt']['evap_ng']==ar['receipt']['regional']['adjustment']['air']['condensed_ng']==0
    w['cloud']-=rain;w['surface']+=rain-infiltration-f['runoff_ng'];w['soil']+=infiltration;assert w==z['land']['water']
    inlet=s['river']['inlet']+f['runoff_ng'];m=int(F(inlet*(f['route_end']-f['runoff_end']),b.tau_ns));mouth=s['river']['mouth']+m;x=f['export_ng'];assert z['river']==dict(inlet=inlet-m,mouth=mouth-x)
    expected=copy.deepcopy(s['ocean']);transfer={k:int(F(v*x,mouth)) if mouth else 0 for k,v in s['river_known'].items()};errors={k:(F(v*x,mouth)-transfer[k] if mouth else F(0)) for k,v in s['river_known'].items()};assert all(0<=e<1 for e in errors.values())
    expected['upper']['water_ng']+=x
    for k,v in transfer.items():expected['upper'][k]+=v
    assert z['ocean']==expected and z['river_known']=={k:v-transfer[k] for k,v in s['river_known'].items()}
    assert a['terminal_receipt']['transfer']==dict(water_ng=x,**transfer) and not any(a['residual'].values())
    assert a['start_pin']==digest(s) and a['end_pin']==digest(z) and z['land']['version']==5 and z['land']['tick']==f['end']
    assert all(v[1]==q[0] and v[3]==q[2] for v,q in zip(a['stages'],a['stages'][1:])) and (s,f,d)==saved
    assert a==step(*args,prepared=True)
    return dict(input=[s,f,d],result=a,rounding={k:str(v) for k,v in errors.items()})


def reject(fn):
    try:fn()
    except Rejected:return 1
    raise AssertionError('unexpected acceptance')


def controls():
    b,s,f,d,p=fixture();tests=[lambda:step(b,s,f,d,'bad'),lambda:step(b,s,dict(f,pin='stale'),d,p)]
    for k,v in [('basis',{}),('clock','wrong'),('owner','inlet'),('inlet_basis','unknown'),('runoff_basis','unknown')]:
        z=dict(d,**{k:v});tests.append(lambda z=z:step(b,s,f,z,digest(z)))
    for k,v in [('heat_nj',None),('nitrate_pmol',True),('salt_ng',1)]:
        z=copy.deepcopy(s);z['river_known'][k]=v;tests.append(lambda z=z:declaration(b,z))
    z=copy.deepcopy(s);del z['river_known']['phosphate_pmol'];tests.append(lambda:declaration(b,z))
    z2=copy.deepcopy(s);z2['river']['mouth']=0;tests.append(lambda:declaration(b,z2))
    z3=copy.deepcopy(s);z3['land']['version']=1;tests.append(lambda:declaration(b,z3))
    tests.extend([lambda:step(b,s,dict(f,export_ng=111),d,p),lambda:step(b,s,dict(f,land=dict(f['land'],evap_rate=1)),d,p),lambda:native(b,s,f),lambda:declaration(b,step(b,s,f,d,p)['state'])])
    other=Binding(Contract(Domain('m174-other','local','column','genesis',100)),2*NS,'SEA_OUTLET')
    closed=Binding(b.land,2*NS,'CLOSED_LAKE')
    tests.extend([lambda:step(other,s,f,d,p),lambda:declaration(closed,s),lambda:step(b,s,dict(f,route_end=f['runoff_end']),d,p)])
    for kind in ('heat','nutrient','tracer','vapor'):
        zz=copy.deepcopy(s)
        if kind=='heat':zz['land']['land']['heat']=1.0
        if kind=='nutrient':zz['land']['biomass']['nutrient']['N']['surface']=[1,0]
        if kind=='tracer':zz['land']['land']['tracer']=[1,0]
        if kind=='vapor':zz['land']['water']['vapor']=1
        ff=copy.deepcopy(f);ff['pin']=digest(zz);ff['land']['pin']=digest(zz['land']);dd=declaration(b,zz);tests.append(lambda zz=zz,ff=ff,dd=dd:step(b,zz,ff,dd,digest(dd)))
    return sum(reject(fn) for fn in tests)


def science():
    rng=random.Random(174);rows=[check(fixture(rng)) for _ in range(100)]+[check(fixture(mode=m)) for m in ('normal','zero','full','dry','one','dilution','zero_components','dry_incoming')]
    return dict(cases=len(rows),runoff=sum(a['input'][1]['runoff_ng']>0 for a in rows),infiltration=sum(a['result']['water_reference']['land_receipt']['stages'][1]['receipt']['ponded']['accepted_ng']>0 for a in rows),export=sum(a['result']['terminal_receipt']['transfer']['water_ng']>0 for a in rows),heat=sum(a['result']['terminal_receipt']['transfer']['heat_nj']>0 for a in rows),species={k:sum(a['result']['terminal_receipt']['transfer'][k]>0 for a in rows) for k in FIELDS[3:]},rejected=controls(),records=rows)


def cost():
    args=[fixture(random.Random(i)) for i in range(10)];ref=[step(*a) for a in args];pairs=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [step(*a,prepared=mode) for a in args]==ref
            row[str(mode)]=time.perf_counter_ns()-t
        pairs.append(row)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(v<1 for v in ratios)
    return dict(pairs_ns=pairs,calls_per_side=50,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4,threshold=.95,scope='M162 fixed topology reuse only')
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

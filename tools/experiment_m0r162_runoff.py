import copy,json,random,statistics,time,sys
from fractions import Fraction
from src.m0 import digest
from src.natural import NS
from src.staged_runoff_candidate import Binding,step
from src.estuary_interface_candidate import FIELDS
from tools.experiment_m0r160_water import C,fixture as lf,forcing as lforce,check as lcheck
from src.staged_water_candidate import step as land_step

B=Binding(C,2*NS,'SEA_OUTLET'); CLOSED=Binding(C,2*NS,'CLOSED_LAKE')
def fixture(r=None,b=B):
    l,df=lf(r)
    if r is None:l['column']['config'][4]=0;l['water'].update(cloud=0,surface=100)
    s=dict(binding=b.identity,land=l,river=dict(inlet=0,mouth=0),river_known=dict.fromkeys(FIELDS[1:],0),ocean={k:{f:1000 for f in FIELDS} for k in ('upper','lower')})
    if r:
        s['river']={k:r.randrange(10000) for k in s['river']};s['ocean']={a:{k:r.randrange(1,100000) for k in FIELDS} for a in s['ocean']}
    return s,df

def forcing(b,s,df,q=0,x=0,dt=NS):
    l=lforce(s['land'],df);e=l['end'];return dict(pin=digest(s),binding=b.identity,land=l,runoff_end=e+NS,route_end=e+NS+dt,end=e+2*NS+dt,runoff_ng=q,export_ng=x)

def check(b,s,f):
    saved=copy.deepcopy((s,f));out=step(b,s,f);assert (s,f)==saved
    land=lcheck(s['land'],f['land']);assert out['land_receipt']==land
    expected=copy.deepcopy(land['state']);q=f['runoff_ng'];x=f['export_ng'];expected['water']['surface']-=q
    inlet=s['river']['inlet']+q;mouth=s['river']['mouth'];moved=int(Fraction(inlet*(f['route_end']-f['runoff_end']),b.tau_ns));expected['version']+=3;expected['tick']=f['end']
    ocean=copy.deepcopy(s['ocean']);ocean['upper']['water_ng']+=x
    assert out['state']==dict(binding=b.identity,land=expected,river=dict(inlet=inlet-moved,mouth=mouth+moved-x),river_known=s['river_known'],ocean=ocean)
    assert out['runoff_receipt']['outgoing_ng']['surface']==q and out['route_receipt']['outgoing_ng']['inlet']==moved
    assert not any(out['residual'].values());assert out['end_pin']==digest(out['state']);assert all(a[1]==z[0] and a[3]==z[2] for a,z in zip(out['stages'],out['stages'][1:]))
    if b.boundary=='SEA_OUTLET':assert out['terminal_receipt']['transfer']==dict(water_ng=x,**dict.fromkeys(FIELDS[1:],0))
    else:assert out['terminal_receipt'] is None
    assert out==step(b,s,f,prepared=True)
    return out

def science():
    r=random.Random(162);records=[]
    def add(b,s,f,label):
        a=check(b,s,f);records.append(dict(label=label,binding=b.identity,input=copy.deepcopy(s),forcing=copy.deepcopy(f),result=a));return a
    for i in range(200):
        b=CLOSED if i%5==0 else B;s,df=fixture(r,b);l=lforce(s['land'],df);available=land_step(C,s['land'],l)['state']['water']['surface'];q=r.randrange(available+1);dt=r.choice([NS//2,NS,2*NS]);m=int(Fraction((s['river']['inlet']+q)*dt,b.tau_ns));x=0 if b==CLOSED else r.randrange(s['river']['mouth']+m+1);add(b,s,forcing(b,s,df,q,x,dt),'seeded')
    s,df=fixture();a=add(B,s,forcing(B,s,df,100,50),'pulse');assert a['state']['river']=={'inlet':50,'mouth':0}
    s,df=fixture();s['land']['water']['surface']=0;add(B,s,forcing(B,s,df),'dry')
    s,df=fixture(b=CLOSED);add(CLOSED,s,forcing(CLOSED,s,df,100,0),'closed')
    s,df=fixture();add(B,s,forcing(B,s,df,100,100,2*NS),'full')
    s,df=fixture();s['land']['water']['surface']=1;add(B,s,forcing(B,s,df,1,0),'one quantum floor')
    s,df=fixture();l=s['land'];l['column']['config'][4]=1000000;l['water']['soil']=l['column']['config'][0]*l['column']['config'][1]*l['column']['config'][2]//10**6;add(B,s,forcing(B,s,0,100,50),'saturated')
    s,df=fixture();l=s['land'];l['water'].update(cloud=1000000,surface=1000000);l['column']['config'][4]=10000;land=land_step(C,l,lforce(l,df));q=land['state']['water']['surface'];assert land['stages'][1]['receipt']['ponded']['accepted_ng']>0;add(B,s,forcing(B,s,df,q,q//2),'infiltration then runoff')
    return dict(cases=len(records),infiltration=sum(z['result']['land_receipt']['stages'][1]['receipt']['ponded']['accepted_ng']>0 for z in records),nonzero_runoff=sum(z['forcing']['runoff_ng']>0 for z in records),nonzero_export=sum(z['forcing']['export_ng']>0 for z in records),closed=sum(z['result']['terminal_receipt'] is None for z in records),records=records)

def cost():
    args=[]
    for i in range(20):
        s,df=fixture();args.append((B,s,forcing(B,s,df,i,i//2)))
    reference=[step(*a) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [step(*a,prepared=mode) for a in args]==reference
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=100,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

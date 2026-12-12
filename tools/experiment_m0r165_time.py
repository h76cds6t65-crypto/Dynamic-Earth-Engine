import copy,json,sys,time,statistics
from decimal import Decimal
from src.m0 import digest,Rejected
from src.natural import NS
from src.temporal_refinement_candidate import reference,DIVISIONS
from src.staged_water_candidate import step
from tools.experiment_m0r160_water import C,fixture,forcing

def case(cloud,tau,n,surface=0,limited=False):
    s,df=fixture();s['water'].update(cloud=cloud,surface=surface);s['air'][-1]=tau;s['column']['config'][4]=10**6
    if limited:
        df=1;s['water']['soil']=s['column']['config'][0]*s['column']['config'][1]*(s['column']['config'][2]-df)//10**6
    old=copy.deepcopy(s);area,depth,porosity,_,k=s['column']['config'][:5];cap=area*depth*porosity//10**6
    args=(cloud,surface,s['water']['soil'],cap,area,k,tau,n);ref=reference(*args,integer=True);assert ref==reference(*args,integer=False)
    state=s; trace=[];dt=NS//n
    for i,(rain,q,c,surf,soil) in enumerate(ref['rows']):
        f=forcing(state,df,dt,dt);a=step(C,state,f);mid=a['intermediate'];out=a['state'];ar,br=(z['receipt'] for z in a['stages']);expected=dict(state['water']);expected.update(cloud=c,surface=surf,soil=soil)
        assert out['water']==expected and ar['rain_ng']==rain and br['ponded']['accepted_ng']==q
        assert mid['water']['surface']==state['water']['surface']+rain and ar['regional']['adjustment']['air']['condensed_ng']==0 and ar['evap_ng']==0
        assert out['tick']==2*(i+1)*dt and out['version']==2*(i+1) and a['water_residual_ng']==0 and sum(out['water'].values())==sum(old['water'].values())
        assert out['column']['cumulative']==soil-old['water']['soil'] and out['column']['event']==[old['water']['soil'],soil-old['water']['soil'],df]
        assert [a[k+'_pin'] for k in ('start','mid','end')]==[digest(x) for x in (state,mid,out)] and out['land']==old['land'] and out['air']==old['air'] and out['biomass']==old['biomass']
        trace.append(dict(intervals=[(z['start'],z['end'],z['before_version'],z['after_version']) for z in a['stages']],water=out['water'],rain=rain,uptake=q,pin=a['end_pin']))
        state=out
    assert s==old and state['tick']==2*NS
    return dict(input=args,n=n,reference=ref,trace=trace,final=state,rain_ng=cloud-state['water']['cloud'],infiltration_ng=state['column']['cumulative'])

def clock_audit():
    # Actual native calls; audit stage clocks, not a common-duration comparison.
    from tools import experiment_m0r161_energy as en, experiment_m0r162_runoff as ro, experiment_m0r163_aquifer_river as aq, experiment_m0r164_biomass as bio
    from src.radiation_candidate import Column
    s=en.fixture();f=en.forcing(s);a=en.step(en.C,s,f,Column((),0));assert a['state']['tick']==2*NS and a['intermediate']['tick']==NS
    try:en.step(en.C,s,dict(f,radiation_end=NS//2,end=NS),Column((),0))
    except Rejected:pass
    else:raise AssertionError('M161 supports unexpected split')
    rows=[dict(source='M161',stages=[(0,NS,0,1),(NS,2*NS,1,2)],scope='fixed one-second phases; alternate domain')]
    s,df=ro.fixture();f=ro.forcing(ro.B,s,df,100,50);r=ro.step(ro.B,s,f)
    rows.append(dict(source='M162',stages=r['stages'],scope='runoff/export prescribed amounts, not rates'))
    s,df=aq.fixture();f=aq.forcing(aq.OPEN,s,df,100,50,100,-50);a=aq.step(aq.OPEN,s,f)
    rows.append(dict(source='M163',stages=a['stages'],scope='contacts prescribed signed amounts, not rates'))
    s,df=bio.fixture();f=bio.forcing(aq.OPEN,s,df);f['growth']={k:dict(request=0,capacity=10) for k in f['growth']};b=bio.step(aq.OPEN,s,f)
    assert b['m160_land_np_reentry_blocked']
    rows.append(dict(source='M164',stages=b['stages'],scope='release/growth prescribed quantities; NP reentry blocked'))
    for r,n in zip(rows,(2,5,6,8)):
        z=r['stages'];assert len(z)==n and z[0][0]==0 and z[-1][1]==n*NS and all(x[1]-x[0]==NS and x[3]-x[2]==1 for x in z) and all(a[1]==b[0] and a[3]==b[2] for a,b in zip(z,z[1:]))
    return rows

def science():
    groups=[]
    for cloud in (10**6,10**7):
        for tau in (NS,2*NS,4*NS):
            rows=[case(cloud,tau,n) for n in DIVISIONS];errors=[abs(Decimal(r['reference']['native_error_ng'])) for r in rows];assert all(a>b for a,b in zip(errors,errors[1:]));groups.append(dict(cloud=cloud,tau=tau,rows=rows))
    controls=[case(0,NS,n,10**8) for n in DIVISIONS]+[case(1,NS,n) for n in DIVISIONS]+[case(10**6,NS,n,0,True) for n in DIVISIONS]
    assert groups[0]['rows'][0]['rain_ng']==1000000 and groups[0]['rows'][1]['rain_ng']==750000
    assert len({r['infiltration_ng'] for r in controls[:7]})==1
    s,df=fixture();s['biomass']['nutrient']['N']['soil']=[1,0];before=copy.deepcopy(s)
    try:step(C,s,forcing(s,df))
    except Rejected:pass
    else:raise AssertionError('NP reentry accepted')
    assert s==before
    return dict(groups=groups,controls=controls,cases=sum(len(g['rows']) for g in groups)+len(controls),native_pairs=sum(r['n'] for g in groups for r in g['rows'])+sum(r['n'] for r in controls),water_residual_ng=0,np_reentry_rejected=True,clock_audit=clock_audit())

def cost():
    args=[(10**6+i,0,2*10**9,4*10**9,100,10**6,NS,n) for i in range(8) for n in DIVISIONS];ref=[reference(*a) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [reference(*a,integer=mode) for a in args]==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);f=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=280,median_ratio=m,faster_pairs=f,adopted=m<=.95 and f>=4,scope='reference only')
if __name__=='__main__': print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

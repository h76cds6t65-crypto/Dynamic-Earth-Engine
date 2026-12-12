"""M183 bounded read-only audit of native rain/soil windows versus isolated carry."""
from copy import deepcopy
from fractions import Fraction as F
import json, random, sys, time, statistics
from src.m0 import digest, Rejected
from src.natural import NS, need
from src.local_domain_candidate import packet, WATER
from src.rain_remainder_candidate import genesis, command, step as carry_step, OWNER
from src.staged_water_candidate import step as native_step
from tools.experiment_m0r160_water import C, fixture, forcing, check as native_check


def reject(fn):
    try: fn()
    except Rejected: return 1
    raise AssertionError('expected rejection')


def verify_credit(before, receipt, after, *, shallow=True):
    """Audit only: q includes floor; extra is NOT an additional full q."""
    need(receipt['start_pin']==digest(before) and receipt['end_pin']==digest(after),'carry receipt pins')
    need(receipt['owner']==before['owner']==after['owner']==OWNER,'owner')
    n=before['native']; o=after['native']; r=receipt['native_floor_receipt']; tau=before['tau_ns']
    dt=o['tick']-n['tick']; need(0<dt<=NS and NS%dt==0 and o['version']==n['version']+1 and after['tau_ns']==tau,'clock')
    c=n['parcel'][1]; l=n['surface'][0]; floor=c*dt//tau
    x=F(c*dt+before['carry_num'],tau); q=x.numerator//x.denominator; rem=int((x-q)*tau); cancel=rem if q==c else 0
    expected=({**n,'parcel':list(n['parcel']),'surface':list(n['surface'])} if shallow else deepcopy(n));expected.update(tick=o['tick'],version=o['version']);expected['parcel'][1]-=floor;expected['surface'][0]+=floor
    need(r['state']==expected and r['rain_ng']==floor and r['evap_ng']==0 and r['water_residual_ng']==0,'native floor')
    expected['parcel'][1]-=q-floor;expected['surface'][0]+=q-floor
    need(o==expected and receipt['state']==after and receipt['baseline_rain_ng']==floor and receipt['rain_ng']==q and receipt['extra_ng']==q-floor and receipt['old_carry_num']==before['carry_num'] and receipt['carry_num']==after['carry_num']==rem-cancel and receipt['cancelled_num']==cancel and receipt['demand_num']==c*dt and receipt['denominator']==tau,'single transfer and remainder')
    need(c+l==o['parcel'][1]+o['surface'][0],'mass')
    return (floor,q,rem-cancel,cancel)


def case(cloud,tau,dts,surface=0,soil_dt=None):
    s,df=fixture();s['land']['cap']=0;s['water'].update(cloud=cloud,surface=surface);s['air'][-1]=tau;s['column']['config'][4]=10**6
    old=deepcopy(s);cs=genesis(packet(C,s)['views']['M151']);initial=deepcopy(cs);rows=[];rej=0;demand=F(0);canc=F(0);native_rain=0
    for i,dt in enumerate(dts):
        f=forcing(s,df,dt,soil_dt or dt);a=native_check(s,f);mid=a['intermediate'];out=a['state'];ar,br=[z['receipt'] for z in a['stages']]
        nw=s['water'];q=ar['rain_ng'];infil=br['ponded']['accepted_ng'];want=dict(nw);want.update(cloud=nw['cloud']-q,surface=nw['surface']+q)
        assert q==nw['cloud']*dt//tau and mid['water']==want
        want['surface']-=infil;want['soil']+=infil;assert out['water']==want and sum(want.values())==sum(old['water'].values()) and set(want)==set(WATER)
        cf=command(cs,dt);cr=carry_step(cs,cf);co=cr['state'];floor,accepted,rem,cancel=verify_credit(cs,cr,co);assert (floor,accepted,rem,cancel)==verify_credit(cs,cr,co,shallow=False)
        demand+=F(cs['native']['parcel'][1]*dt,tau);canc+=F(cancel,tau);assert demand==cloud-co['native']['parcel'][1]+F(rem,tau)+canc
        if i==0: assert ar==cr['native_floor_receipt'] and q==accepted
        else:
            # The isolated carry command cannot skip the intervening native soil window.
            assert s['tick']>cs['native']['tick'] and s['version']>cs['native']['version']
            nf=command(cs,dt);nf.update(start=s['tick'],end=s['tick']+dt,version=s['version'])
            rej+=reject(lambda:carry_step(cs,nf))
        if accepted:
            rej+=reject(lambda:verify_credit(cs,cr,cs)) # stale before rather than after
            double=deepcopy(co);double['native']['parcel'][1]-=accepted;double['native']['surface'][0]+=accepted
            forged=dict(cr,state=double,end_pin=digest(double));rej+=reject(lambda:verify_credit(cs,forged,double))
        if accepted>floor:
            altered=deepcopy(cr);altered['native_floor_receipt']['rain_ng']=accepted
            rej+=reject(lambda:verify_credit(cs,altered,co))
        native_rain+=q
        rows.append(dict(native_start=s['tick'],native_air_end=mid['tick'],native_end=out['tick'],native_version=s['version'],carry_start=cs['native']['tick'],carry_end=co['native']['tick'],carry_version=cs['native']['version'],native_rain=q,infiltration=infil,floor=floor,carry_rain=accepted,carry_num=rem,cancelled_num=cancel,native_water=out['water'],native_pin=a['end_pin'],carry_pin=cr['end_pin']))
        s=out;cs=co
    assert initial==genesis(packet(C,old)['views']['M151'])
    return dict(cloud=cloud,tau=tau,dts=dts,surface=surface,soil_dt=soil_dt,native_rain=native_rain,carry_rain=cloud-cs['native']['parcel'][1],native_tick=s['tick'],carry_tick=cs['native']['tick'],rejected=rej,rows=rows,water_residual_ng=0)


def science():
    cases=[case(c,NS,[NS//n]*n) for c in (1,10**6) for n in (1,2,64)]
    assert [a['native_rain'] for a in cases[:3]]==[1,0,0] and [a['carry_rain'] for a in cases[:3]]==[1,1,1]
    assert [a['native_rain'] for a in cases[3:5]]==[1000000,750000]
    cases += [case(0,NS,[NS//2]*2,100),case(1,NS,[NS//2,NS]),case(7,4*NS,[NS//8,NS//4,NS//2,NS],soil_dt=NS//4)]
    rng=random.Random(183)
    cases += [case(rng.randrange(10001),rng.choice([NS,2*NS,4*NS]),[NS//rng.choice([1,2,4,8]) for _ in range(rng.randrange(2,8))],rng.randrange(20)) for _ in range(30)]
    s,df=fixture();s['land']['cap']=0;cs=genesis(packet(C,s)['views']['M151']);f=command(cs,NS//2);a=carry_step(cs,f);extra=0
    for patch in (dict(owner='foreign'),dict(tau_ns=2*NS),dict(start=1),dict(version=1),dict(support=['other','local','column','ns',100]),dict(pin='0'*64)):
        extra+=reject(lambda:carry_step(cs,dict(f,**patch)))
    wrong=deepcopy(a);wrong['owner']='other';extra+=reject(lambda:verify_credit(cs,wrong,a['state']))
    return dict(cases=len(cases),windows=sum(len(x['rows']) for x in cases),rejected=sum(x['rejected'] for x in cases)+extra,extra_steps=sum(z['carry_rain']>z['floor'] for x in cases for z in x['rows']),clock_gap_controls=sum(len(x['rows'])-1 for x in cases),legacy_1ng=[x['native_rain'] for x in cases[:3]],legacy_large=[x['native_rain'] for x in cases[3:5]],carry_1ng=[x['carry_rain'] for x in cases[:3]],carry_large=[x['carry_rain'] for x in cases[3:5]],rows=cases,screen='BLOCKED_NATIVE_WINDOW_ROTATE_M184')

def cost():
    rng=random.Random(183);args=[]
    for i in range(30):
        s,df=fixture();s['land']['cap']=0;s['water']['cloud']=rng.randrange(0,10001);s['air'][-1]=rng.choice([NS,2*NS,4*NS]);cs=genesis(packet(C,s)['views']['M151'])
        for _ in range(4):
            a=carry_step(cs,command(cs,NS//rng.choice([1,2,4,8])));args.append((cs,a,a['state']));cs=a['state']
    baseline=deepcopy(args);expected=[verify_credit(*a,shallow=False) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            start=time.perf_counter_ns()
            for _ in range(10):assert [verify_credit(*a,shallow=mode) for a in args]==expected
            p[str(mode)]=time.perf_counter_ns()-start
        pairs.append(p)
    assert args==baseline
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=1200,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4,scope='audit-only temporary projection copying; not native physics')

if __name__=='__main__': print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))

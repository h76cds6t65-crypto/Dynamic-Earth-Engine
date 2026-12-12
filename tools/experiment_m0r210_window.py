"""M210: independent bounds at both integer neighbors of the proposed flow."""
from contextlib import closing
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
from random import Random
import sys
import tempfile

from src.event_window_candidate import estimate, window_pin
from src.local_domain_candidate import packet
from src.m0 import canonical, digest
from src.natural import NS
from src.physical_durable_candidate import World, command
from src.soil_aquifer_interface import step as native
from tools.experiment_m0r151_moisture_interface import check as air_check
from tools.experiment_m0r153_soil_aquifer import check as soil_check
from tools.experiment_m0r160_water import forcing, C, fixture
from tools.experiment_m0r163_aquifer_river import forcing as river_force
from tools.experiment_m0r166_physical_durable import case, make_plan, dump
from tools.experiment_m0r170_reentry import reject
from tools.experiment_m0r181_admission import science as previous
from tools.experiment_m0r199_affine import paired


def log_interval(x, terms):
    """x >= 1. Reduce x to [1,2), hence 0 <= z <= 1/3 even for log 2."""
    def series(y):
        z = (y-1)/(y+1)
        z2, power, total = z*z, z, F(0)
        for i in range(terms):
            total += 2*power/(2*i+1)
            power *= z2
        return total, total + 2*power/((2*terms+1)*(1-z2))
    assert isinstance(x,F) and x >= 1
    k = x.numerator.bit_length()-x.denominator.bit_length()
    k -= x < 2**k
    lo, hi = series(x / (2**k))
    if k:
        l2,h2 = series(F(2))
        lo,hi = lo+k*l2,hi+k*h2
    return lo,hi


def certify(s,end,result):
    """Reconstruct volume and suction separately. Do not trust candidate scalars."""
    area,depth,ppm,suction,k = s['config'][:5]
    stocks = s['stocks']
    initial,done,_ = s['event'] or [stocks['soil'],0,None]
    moisture = F(ppm,10**6)-F(initial,area*depth)
    if s['event'] is not None:
        moisture = F(s['event'][2],10**6)
    alpha = area*suction*moisture
    drive = F(area*k*(end-s['tick']),10**9)
    free = int(F(area*depth*ppm,10**6))-stocks['soil']
    limit = min(free,stocks['surface'])
    assert result['available_ng']==free and result['active_event']==s['event']
    assert F(*result['capillary_ng'])==alpha and F(*result['deficit_ppm'])==moisture*10**6
    assert result['interval_ns']==[s['tick'],end] and result['version']==s['version']
    q = result['estimated_ng']
    assert type(q) is int and 0 <= q <= limit and not result['authority']
    assert result['delta_ng']==dict(surface=-q,soil=q)

    def fits(x):
        if not x or not alpha:
            return x <= drive
        for n in (8,18,40,90):
            lo,hi = log_interval(1+x/(done+alpha),n)
            if x-alpha*lo <= drive:
                return True
            if x-alpha*hi > drive:
                return False
        raise AssertionError('undecided integer endpoint')
    assert fits(q) and (q == limit or not fits(q+1))


def check(s,end):
    before = deepcopy(s)
    pin = window_pin(s,end)
    result = estimate(s,end,pin)
    assert result == estimate(s,end,pin,bracket=True)
    certify(s,end,result)
    assert s==before
    return result


def columns():
    rng = Random(210)
    seed = packet(C,fixture()[0])['views']['M153']
    rows = []
    for i in range(240):
        s = deepcopy(seed)
        area, depth = rng.randint(1,10**6), rng.randint(1,10**9)
        phi = rng.randint(1,10**6)
        cap = area*depth*phi//10**6
        if i%4 == 0:
            # Native, realizable active event. Identity differs from current soil fraction.
            base, df = 0, phi
            soil = rng.randint(0,cap)
            s.update(event=[base,soil,df],cumulative=soil)
        else:
            soil = rng.randint(0,cap)
        k = rng.randint(1,10**6)
        suction = rng.randint(1,10**9)
        donor = rng.randint(1,10**15)
        dt = rng.choice([1,1000,NS,10**12,rng.randint(1,NS)])
        if i%20 == 1:
            k=0
        if i%20 == 2:
            suction=0
        if i%20 == 3:
            donor=0
        if i%20 == 5:
            soil=cap
        if i%20 == 6:
            donor=1
        s['config'][:5] = [area,depth,phi,suction,k]
        s['stocks'].update(surface=donor,soil=soil)
        rows.append((s,s['tick']+dt))
    return rows


def histories():
    # First rerun all M181 refusal, closure and recovery controls unmodified.
    old = previous()
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        for i,prior in enumerate(old['records']):
            c,genesis,df = case(i%4)
            if i>=4:
                original=genesis['state']['land']
                original['water']['surface']=100000000
                original['column']['config'][4]=1
            path=Path(d)/f'{i}.db'
            with closing(World(str(path),c,genesis)) as w:
                for cmd,ref in make_plan(i%4,w,genesis,df):
                    assert json.loads(w.execute(cmd))['native']==json.loads(canonical(ref))
                    w.checkpoint()
                final=w.verify()
                assert digest(final)==prior['terminal_pin']
                before,logical=path.read_bytes(),dump(w)
                land=deepcopy(final['state']['land'])
                f=forcing(land,df)
                a=packet(c.runoff.land,land)['views']['M151']
                af=dict(support=a['support'],version=a['version'],start=a['tick'],
                        end=f['air_end'],state_pin=digest(a),evap_rate=0,energy_nj=0,donor_k=f['donor_k'])
                air=air_check(a,af)['state']
                mid=deepcopy(land)
                mid.update(version=air['version'],tick=air['tick'],air=air['parcel'][2:])
                mid['water'].update(vapor=air['parcel'][0],cloud=air['parcel'][1],surface=air['surface'][0])
                mid['land'].update(heat=air['surface'][1],tracer=list(air['tracer']))
                assert sum(mid['water'].values())==sum(land['water'].values())
                s=packet(c.runoff.land,mid)['views']['M153']
                assert s['tick']==f['air_end'] and s['version']==land['version']+1
                estimate_row=check(s,f['end'])
                q=estimate_row['estimated_ng']
                assert not q or mid['land']['heat']==0
                assert 'soil window' in reject(lambda:estimate(s,f['end']+1,estimate_row['pin']))
                pre=packet(c.runoff.land,land)['views']['M153']
                assert 'soil window' in reject(lambda:estimate(pre,f['end'],estimate_row['pin']))
                # Deliberately wrong window as a negative control, never a second advance.
                wrong=check(pre,f['end'])['estimated_ng']
                bf=dict(support=s['support'],version=s['version'],start=s['tick'],end=f['end'],
                        pin=digest(s),deficit=df,recharge=0,pump=0)
                rational=reject(lambda:native(s,dict(bf,deficit=estimate_row['deficit_ppm'])))
                assert 'ponded domain' in rational
                if s['event'] is None:
                    outcome=reject(lambda:native(s,bf))
                    assert 'event deficit' in outcome
                else:
                    bf['deficit']=s['event'][2]
                    actual=native(s,bf)
                    assert actual==soil_check(s,bf) and actual['ponded']['accepted_ng']==q
                    outcome='MATCH_EXISTING_NATIVE_EVENT'
                terminal=command(w,final,2,'m210-window','water',river_force(c,final,df))
                assert 'terminal' in reject(lambda:w.execute(terminal))
                assert logical==dump(w) and w.verify()==final
            assert path.read_bytes()==before
            rows.append(dict(case=i,terminal_pin=prior['terminal_pin'],air_ns=[f['start'],f['air_end']],
                             soil=estimate_row,whole_window_control_ng=wrong,native=outcome,
                             rational_refusal=rational,terminal_refused=True,database_unchanged=True))
    return rows


def science():
    rows=histories()
    controls=[check(s,end) for s,end in columns()]
    assert [r['soil']['estimated_ng'] for r in rows]==[0,0,0,0,100,100]
    assert [r['whole_window_control_ng'] for r in rows]==[0,0,0,0,200,200]
    return dict(histories=rows, seeded=controls, seed=210, authority=False,
                decision='BOUNDED_FLOW_CHECK_ONLY_REENTRY_BLOCKED')


def cost():
    args=[(s,end,window_pin(s,end)) for s,end in columns()]
    return paired(lambda m:[estimate(*row,bracket=m=='bracket') for row in args],
                  'full','bracket')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('requires assertions')
    print(canonical(cost() if sys.argv[1:]==['cost'] else science()))

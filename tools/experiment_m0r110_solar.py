import json, math, random, statistics, sys, time
from src.solar_thermal_candidate import daily_mean, absorbed, thermal_step, DAY

F=1361.0  # synthetic fixed reference input, not a measured current solar value
LATS=(-90,-45,0,45,90)
DECS=(-90,-23.44,0,23.44,90)


def midpoint(phi, delta, flux=F, n=32768):
    p,d=map(math.radians,(phi,delta)); step=2*math.pi/n
    return flux*math.fsum(max(0,math.sin(p)*math.sin(d)+math.cos(p)*math.cos(d)*math.cos((i+.5)*step)) for i in range(n))/n


def global_mean(delta,n):
    return math.fsum(daily_mean(math.degrees(math.asin(-1+2*(i+.5)/n)),delta,F) for i in range(n))/n


def rk4(t,q,c,duration):
    # Independent numerical integration, using the differential equations for T and emitted energy.
    def rhs(v):
        r=240+2*(v-288)
        return (q-r)/c,r
    n=math.ceil(duration/60); dt=duration/n; emitted=0.
    for _ in range(n):
        a,e=rhs(t); b,f=rhs(t+a*dt/2); d,g=rhs(t+b*dt/2); h,j=rhs(t+d*dt)
        t+=dt*(a+2*b+2*d+h)/6; emitted+=dt*(e+2*f+2*g+j)/6
    return t,emitted


def science():
    solar=[]
    for p in LATS:
        for d in DECS:
            v=daily_mean(p,d,F); ref=midpoint(p,d); err=abs(v-ref)
            assert err<=.0001,(p,d,err)
            assert abs(v-daily_mean(-p,-d,F))<1e-10
            solar.append({'latitude_deg':p,'declination_deg':d,'mean_w_m2':v,'reference_w_m2':ref,'abs_error_w_m2':err})
    globe=[]
    for d in (0,23.44,90):
        vals=[global_mean(d,n) for n in (128,512,2048)]; errors=[abs(v-F/4) for v in vals]
        assert errors[-1]<.01 and (d==90 or errors[0]>errors[1]>errors[2]),(d,errors)
        globe.append({'declination_deg':d,'bands':[128,512,2048],'means_w_m2':vals,'errors_w_m2':errors})
    thermal=[]
    for p in LATS:
        for d,t,a in ((0,288,.3),(23.44,290,.2),(-23.44,270,.5),(90,300,.4)):
            q=absorbed(p,d,F,a); r=thermal_step(t,q,2e7,DAY); rt,re=rk4(t,q,2e7,DAY)
            r.update(latitude_deg=p,declination_deg=d,albedo=a,reference_end_k=rt,reference_outgoing_j_m2=re,
                     abs_temperature_error_k=abs(r['end_k']-rt),abs_outgoing_error_j_m2=abs(r['outgoing_j_m2']-re))
            assert r['abs_temperature_error_k']<=1e-8 and r['abs_outgoing_error_j_m2']<=.01 and abs(r['residual_j_m2'])<=1e-5,r
            first=thermal_step(t,q,2e7,DAY//2); second=thermal_step(first['end_k'],q,2e7,DAY//2)
            assert abs(second['end_k']-r['end_k'])<=1e-10
            assert abs(first['outgoing_j_m2']+second['outgoing_j_m2']-r['outgoing_j_m2'])<=1e-5
            thermal.append(r)
    rng=random.Random(110); seeded=[]
    for _ in range(100):
        p=rng.uniform(-90,90); d=rng.uniform(-90,90); a=rng.random(); t=rng.uniform(250,320); c=rng.uniform(1e7,1e8); dt=rng.randrange(1,DAY+1)
        r=thermal_step(t,absorbed(p,d,F,a),c,dt); assert abs(r['residual_j_m2'])<=1e-5,r
        seeded.append(r)
    return {'scope':'ideal spherical daily mean; constant daily-mean thermal forcing; open energy ledger; not a climate model','normal_flux_w_m2':F,'solar':solar,'global':globe,'thermal':thermal,'seeded':seeded}


def cost():
    rows=[(-89+178*i/255,23.44,F,.3) for i in range(256)]
    def run(cached):
        q=[absorbed(*row) for row in rows] if cached else None
        t=[288.]*len(rows); out=[]
        for _ in range(20):
            day=[thermal_step(v,q[i] if cached else absorbed(*rows[i]),2e7,DAY) for i,v in enumerate(t)]
            t=[r['end_k'] for r in day]; out.append(day)
        return out
    assert run(False)==run(True); pairs=[]
    for i in range(5):
        values={};results={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            key='cached' if cached else 'recompute'; now=time.perf_counter_ns();results[key]=run(cached);values[key]=time.perf_counter_ns()-now
        assert results['cached']==results['recompute'];pairs.append(values)
    ratios=[p['cached']/p['recompute'] for p in pairs]
    return {'scope':'256 cells x20 days; full thermal receipts and cache build, fixed input only; excludes oracle/loading','pairs_ns':pairs,'median_paired_ratio':statistics.median(ratios),'faster_pairs':sum(r<1 for r in ratios),'adopted':statistics.median(ratios)<=.9 and sum(r<1 for r in ratios)>=4,'solar_evaluations':[5120,256]}

if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
